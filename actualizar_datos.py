#!/usr/bin/env python3
"""
Observatorio de la construcción · actualización de datos desde la API del INE.

Descarga las series del observatorio y escribe data.json, que la web lee al cargar,
y la copia de respaldo embebida en index.html (<script id="datos">).
Sin dependencias: solo la biblioteca estándar de Python 3.9+.

Uso:
    python actualizar_datos.py                        # ./data.json y ./index.html
    python actualizar_datos.py -o web/data.json --html web/index.html
    python actualizar_datos.py --html ""              # sin tocar el HTML

Solo escribe si las series han cambiado: si el INE no ha publicado nada nuevo, no
toca los ficheros (y el workflow no hace commit). "actualizado" es la fecha en que
cambiaron los datos por última vez.

Antes de escribir comprueba que las series llegan completas y alineadas; si algo
falla, termina con error y no escribe nada.

Para añadir un indicador basta con añadir su código de serie a MATERIALES o VIVIENDA.
Los códigos se buscan con el MCP del INE (ine_select_*) o en
https://servicios.ine.es/wstempus/js/ES/SERIES_TABLA/<id_tabla>
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import time
import urllib.request

API = "https://servicios.ine.es/wstempus/js/ES"

# Índices de precios de materiales (IMM), tabla 8381, mensual, base dic-2011.
MATERIALES = {
    "madera":   ("Madera",   "IMM26"),
    "acero":    ("Acero",    "IMM54"),
    "cemento":  ("Cemento",  "IMM30"),
    "ceramica": ("Cerámica", "IMM27"),
    "energia":  ("Energía",  "IMM29"),
}
MESES_MATERIALES = 84  # últimos 7 años

# Índice de Precios de Vivienda (IPV), tabla 80271, medias anuales.
VIVIENDA = {
    "nacional":        ("España",                   "IPV1276"),
    "cantabria":       ("Cantabria",                "IPV1312"),
    "cantabria_nueva": ("Cantabria · nueva",        "IPV1313"),
    "cantabria_usada": ("Cantabria · segunda mano", "IPV1314"),
}
ANIOS_VIVIENDA = 20

# Mínimo de periodos (sobre los pedidos) que debe traer cada serie y el bloque común.
COBERTURA_MINIMA = 0.9


class DatosInvalidos(Exception):
    pass


def get_json(url, intentos=4):
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "observatorio-construccion/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # la API del INE a veces tarda o corta
            if i == intentos - 1:
                raise
            print(f"  reintento {i + 1} ({e})")
            time.sleep(3 * (i + 1))


def serie(codigo, nult, mensual):
    """Devuelve [(periodo, valor)] en orden cronológico.
    Usa Anyo y FK_Periodo (no Fecha, que viene en ms UTC y puede caer en el mes anterior)."""
    d = get_json(f"{API}/DATOS_SERIE/{codigo}?nult={nult}")
    puntos = []
    for o in d.get("Data") or []:
        if o.get("Valor") is None:
            continue
        per = f"{o['Anyo']}-{int(o['FK_Periodo']):02d}" if mensual else str(o["Anyo"])
        puntos.append((per, round(float(o["Valor"]), 3)))
    puntos.sort()
    return puntos


def combinar(definicion, crudas, nult):
    """Valida las series descargadas y las alinea en los periodos comunes.
    crudas: {id: {periodo: valor}}. Lanza DatosInvalidos si algo no cuadra."""
    minimo = math.ceil(nult * COBERTURA_MINIMA)
    errores = []
    for k, (nombre, cod) in definicion.items():
        s = crudas[k]
        if len(s) < minimo:
            errores.append(f"{cod} ({nombre}): {len(s)} periodos, se esperaban al menos {minimo}")
        malos = [p for p, v in s.items() if not (math.isfinite(v) and v > 0)]
        if malos:
            errores.append(f"{cod} ({nombre}): valores no válidos en {', '.join(malos[:5])}")
    ultimos = {definicion[k][1]: max(s) for k, s in crudas.items() if s}
    if len(set(ultimos.values())) > 1:
        detalle = ", ".join(f"{c} hasta {p}" for c, p in sorted(ultimos.items()))
        errores.append(f"las series no acaban en el mismo periodo: {detalle}")
    if errores:
        raise DatosInvalidos("; ".join(errores))

    # periodos comunes a todas las series, para que las líneas sean comparables
    comunes = sorted(set.intersection(*(set(s) for s in crudas.values())))
    if len(comunes) < minimo:
        raise DatosInvalidos(f"solo {len(comunes)} periodos comunes a todas las series, se esperaban al menos {minimo}")
    series = [
        {"id": k, "nombre": n, "serie": c, "valores": [crudas[k][p] for p in comunes]}
        for k, (n, c) in definicion.items()
    ]
    return comunes, series


def bloque(definicion, nult, mensual):
    crudas = {}
    for k, (nombre, cod) in definicion.items():
        print(f"· {cod} {nombre}")
        crudas[k] = dict(serie(cod, nult, mensual))
    return combinar(definicion, crudas, nult)


def comprobar_no_retrocede(nuevo, anterior):
    """El último periodo no puede ser anterior al de los datos ya publicados."""
    if not anterior:
        return
    for clave, campo in (("materiales", "meses"), ("vivienda", "anios")):
        try:
            antes = str(anterior[clave][campo][-1])
        except (KeyError, IndexError, TypeError):
            continue
        ahora = str(nuevo[clave][campo][-1])
        if ahora < antes:
            raise DatosInvalidos(f"{clave}: el último periodo retrocede de {antes} a {ahora}")


def sin_fecha(d):
    return {k: v for k, v in d.items() if k != "actualizado"}


def leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def serializar(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


SCRIPT_DATOS = re.compile(r'(<script type="application/json" id="datos">)(.*?)(</script>)', re.S)
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def fmes(periodo):
    """'2026-03' -> 'mar 2026', igual que fmes() en index.html."""
    anio, mes = periodo.split("-")
    return f"{MESES[int(mes) - 1]} {anio}"


def textos_fijos(data):
    """Texto de los elementos que la web rellena con JavaScript y que también se dejan
    escritos en el HTML, para buscadores y lectores de enlaces que no ejecutan JS."""
    fecha = "/".join(reversed(data["actualizado"].split("-")))
    return {
        "hasta": fmes(data["materiales"]["meses"][-1]),
        "actualizado": f"Revisado {fecha}",
        "rev": fecha,
    }


def poner_texto(html, id_, texto, ruta):
    patron = re.compile(r'(<(\w+)\b[^>]*\bid="' + re.escape(id_) + r'"[^>]*>)([^<]*)(</\2>)')
    if len(patron.findall(html)) != 1:
        raise DatosInvalidos(f'{ruta}: no hay exactamente un elemento sin hijos con id="{id_}"')
    return patron.sub(lambda m: m.group(1) + texto + m.group(4), html)


def incrustar_en_html(ruta, data):
    """Sustituye la copia de respaldo embebida en el HTML y los textos fijos con la
    fecha de los datos. Devuelve True si cambió."""
    with open(ruta, encoding="utf-8") as f:
        html = f.read()
    if len(SCRIPT_DATOS.findall(html)) != 1:
        raise DatosInvalidos(f'{ruta}: no hay exactamente un <script type="application/json" id="datos">')
    texto = serializar(data).replace("</", "<\\/")  # que el JSON no pueda cerrar el <script>
    nuevo = SCRIPT_DATOS.sub(lambda m: m.group(1) + texto + m.group(3), html)
    for id_, valor in textos_fijos(data).items():
        nuevo = poner_texto(nuevo, id_, valor, ruta)
    if nuevo == html:
        return False
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(nuevo)
    return True


def meses_de_antiguedad(periodo, hoy):
    """Meses entre el periodo 'AAAA-MM' y el mes de 'hoy'."""
    anio, mes = map(int, periodo.split("-"))
    return (hoy.year - anio) * 12 + hoy.month - mes


def comprobar_antiguedad(ruta, maximo, hoy=None):
    """Termina con error si el último dato de materiales tiene más de 'maximo' meses.
    Los IMM llegan con varios meses de retraso (en dic-2026 el último era mar-2026),
    así que el umbral es amplio: solo debe saltar si el INE deja de publicarlos."""
    data = leer_json(ruta)
    if not data:
        print(f"ERROR: no se puede leer {ruta}", file=sys.stderr)
        sys.exit(1)
    ultimo = data["materiales"]["meses"][-1]
    edad = meses_de_antiguedad(ultimo, hoy or dt.date.today())
    if edad > maximo:
        print(f"ERROR: el último dato de materiales es de {fmes(ultimo)}, hace {edad} meses "
              f"(máximo {maximo}). Revisa si el INE ha dejado de publicar los IMM o ha cambiado de base.",
              file=sys.stderr)
        sys.exit(1)
    print(f"Antigüedad correcta: materiales hasta {fmes(ultimo)} ({edad} meses).")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--salida", default="data.json")
    ap.add_argument("--html", default="index.html",
                    help="HTML con la copia de respaldo embebida; vacío para no tocarlo")
    ap.add_argument("--comprobar-antiguedad", type=int, metavar="MESES",
                    help="no descarga nada: falla si el último dato de materiales de --salida "
                         "tiene más de MESES meses")
    a = ap.parse_args()

    if a.comprobar_antiguedad is not None:
        comprobar_antiguedad(a.salida, a.comprobar_antiguedad)
        return

    try:
        meses, mat = bloque(MATERIALES, MESES_MATERIALES, mensual=True)
        anios, viv = bloque(VIVIENDA, ANIOS_VIVIENDA, mensual=False)
        data = {
            "actualizado": dt.date.today().isoformat(),
            "materiales": {"tabla": 8381, "meses": meses, "series": mat},
            "vivienda": {"tabla": 80271, "anios": [int(x) for x in anios], "series": viv},
        }
        anterior = leer_json(a.salida)
        comprobar_no_retrocede(data, anterior)
    except DatosInvalidos as e:
        print(f"ERROR: datos no válidos, no se escribe nada: {e}", file=sys.stderr)
        sys.exit(1)

    resumen = f"materiales hasta {meses[-1]}, vivienda hasta {anios[-1]}"
    if anterior and sin_fecha(anterior) == sin_fecha(data):
        data = anterior  # sin cambios: se conserva la fecha de la última actualización real
        print(f"Sin datos nuevos ({resumen}).")
    else:
        with open(a.salida, "w", encoding="utf-8") as f:
            f.write(serializar(data))
        print(f"OK → {a.salida}  ({resumen})")

    # La copia embebida se sincroniza siempre con data.json (también si iba desfasada).
    if a.html and os.path.exists(a.html):
        try:
            if incrustar_en_html(a.html, data):
                print(f"OK → {a.html} (copia de respaldo)")
        except DatosInvalidos as e:
            print(f"ERROR: {e}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
