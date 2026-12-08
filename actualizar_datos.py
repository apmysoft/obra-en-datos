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

Para añadir un indicador basta con añadir su código de serie a MATERIALES o REGIONES.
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
# id: (nombre, código). Los PRINCIPALES se ven al cargar la web; el resto, con
# "Más materiales". El titular compara solo los ESTRUCTURALES.
MATERIALES = {
    "madera":    ("Madera",              "IMM26"),
    "acero":     ("Acero",               "IMM54"),
    "cemento":   ("Cemento",             "IMM30"),
    "ceramica":  ("Cerámica",            "IMM27"),
    "energia":   ("Energía",             "IMM29"),
    "aluminio":  ("Aluminio",            "IMM32"),
    "vidrio":    ("Vidrio",              "IMM19"),
    "cobre":     ("Cobre",               "IMM20"),
    "aridos":    ("Áridos y rocas",      "IMM23"),
    "plasticos": ("Productos plásticos", "IMM25"),
}
PRINCIPALES = {"madera", "acero", "cemento", "ceramica", "energia"}
ESTRUCTURALES = {"madera", "acero", "cemento", "ceramica"}
MESES_MATERIALES = 84  # últimos 7 años

# Avance con el Índice de Precios Industriales (IPRI), tabla 61525 (clases, mercado
# interior), que el INE publica unos 7 meses antes que los IMM. Solo para los
# materiales cuya clase sigue de cerca a su IMM (correlación de las variaciones
# mensuales de 2021 a 2026 de 0,92 o más; madera es la clase 16.23, no la 16.10).
# Vidrio, energía, aluminio y plásticos encajan peor y no llevan avance.
AVANCE = {
    "madera":   "IPR37869",  # 16.23 Estructuras y carpintería de madera para construcción
    "acero":    "IPR37810",  # 24.10 Productos básicos de hierro, acero y ferroaleaciones
    "cemento":  "IPR37821",  # 23.51 Cemento
    "ceramica": "IPR37824",  # 23.32 Ladrillos, tejas y tierras cocidas
    "cobre":    "IPR37801",  # 24.44 Cobre
    "aridos":   "IPR37932",  # 08.12 Gravas, arenas, arcilla y caolín
}
TABLA_AVANCE = 61525
MESES_AVANCE = 24  # basta con que cubra el último mes de los IMM y lo que viene después

# Índice de Precios de Vivienda (IPV), tabla 80270, trimestral, base 2025 = 100.
# id: (nombre, nombre en una frase, (general, nueva, segunda mano)).
# Ceuta y Melilla solo tienen índice general.
REGIONES = {
    "nacional":        ("España",               "España",                    ("IPV1209", "IPV1613", "IPV1618")),
    "andalucia":       ("Andalucía",            "Andalucía",                 ("IPV1623", "IPV1628", "IPV1633")),
    "aragon":          ("Aragón",               "Aragón",                    ("IPV1638", "IPV1643", "IPV1648")),
    "asturias":        ("Asturias",             "Asturias",                  ("IPV1653", "IPV1658", "IPV1663")),
    "baleares":        ("Illes Balears",        "Illes Balears",             ("IPV1668", "IPV1524", "IPV1529")),
    "canarias":        ("Canarias",             "Canarias",                  ("IPV1534", "IPV1539", "IPV1544")),
    "cantabria":       ("Cantabria",            "Cantabria",                 ("IPV1549", "IPV1554", "IPV1559")),
    "castilla_leon":   ("Castilla y León",      "Castilla y León",           ("IPV1564", "IPV1569", "IPV1574")),
    "castilla_mancha": ("Castilla-La Mancha",   "Castilla-La Mancha",        ("IPV1579", "IPV1584", "IPV1589")),
    "cataluna":        ("Cataluña",             "Cataluña",                  ("IPV1594", "IPV1382", "IPV1387")),
    "valencia":        ("Comunitat Valenciana", "la Comunitat Valenciana",   ("IPV1392", "IPV1397", "IPV1402")),
    "extremadura":     ("Extremadura",          "Extremadura",               ("IPV1407", "IPV1412", "IPV1417")),
    "galicia":         ("Galicia",              "Galicia",                   ("IPV1422", "IPV1427", "IPV1432")),
    "madrid":          ("Comunidad de Madrid",  "la Comunidad de Madrid",    ("IPV1437", "IPV1442", "IPV1447")),
    "murcia":          ("Región de Murcia",     "la Región de Murcia",       ("IPV1452", "IPV1457", "IPV1462")),
    "navarra":         ("Navarra",              "Navarra",                   ("IPV1467", "IPV1472", "IPV1477")),
    "pais_vasco":      ("País Vasco",           "el País Vasco",             ("IPV1482", "IPV1487", "IPV1492")),
    "rioja":           ("La Rioja",             "La Rioja",                  ("IPV1497", "IPV1502", "IPV1507")),
    "ceuta":           ("Ceuta",                "Ceuta",                     ("IPV1512",)),
    "melilla":         ("Melilla",              "Melilla",                   ("IPV1517",)),
}
TIPOS = (("general", ""), ("nueva", " · nueva"), ("usada", " · segunda mano"))
TRIMESTRES_VIVIENDA = 80  # 20 años
REGION_INICIAL = "cantabria"

# Mínimo de periodos (sobre los pedidos) que debe traer cada serie y el bloque común.
COBERTURA_MINIMA = 0.9

# FK_TipoDato de la API: 1 es definitivo; cualquier otro (provisional, avance) se marca.
DEFINITIVO = 1


def definicion_vivienda():
    """{id_serie: (nombre, código)} y {id_serie: (región, tipo)} a partir de REGIONES."""
    definicion, claves = {}, {}
    for r, (nombre, _frase, codigos) in REGIONES.items():
        for (tipo, sufijo), cod in zip(TIPOS, codigos):
            k = f"{r}_{tipo}"
            definicion[k] = (nombre + sufijo, cod)
            claves[k] = (r, tipo)
    return definicion, claves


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


def periodo(o, frecuencia):
    """Etiqueta del periodo de una observación: 'AAAA-MM', 'AAAAT1'…'AAAAT4' o 'AAAA'.
    Usa Anyo y FK_Periodo (no Fecha, que viene en ms UTC y puede caer en el periodo anterior).
    En la API, los trimestres son FK_Periodo 19 a 22."""
    anio, fk = o["Anyo"], int(o["FK_Periodo"])
    if frecuencia == "M":
        return f"{anio}-{fk:02d}"
    if frecuencia == "T":
        if not 19 <= fk <= 22:
            raise DatosInvalidos(f"periodo trimestral desconocido: FK_Periodo={fk}")
        return f"{anio}T{fk - 18}"
    return str(anio)


def serie(codigo, nult, frecuencia):
    """Devuelve ([(periodo, valor)] en orden cronológico, {periodos no definitivos})."""
    d = get_json(f"{API}/DATOS_SERIE/{codigo}?nult={nult}")
    puntos, provisionales = [], set()
    for o in d.get("Data") or []:
        if o.get("Valor") is None:
            continue
        per = periodo(o, frecuencia)
        puntos.append((per, round(float(o["Valor"]), 3)))
        if o.get("FK_TipoDato", DEFINITIVO) != DEFINITIVO:
            provisionales.add(per)
    puntos.sort()
    return puntos, provisionales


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


def bloque(definicion, nult, frecuencia):
    """Descarga y valida un grupo de series. Devuelve (periodos, series, provisionales)."""
    crudas, provisionales = {}, set()
    for k, (nombre, cod) in definicion.items():
        print(f"· {cod} {nombre}")
        puntos, prov = serie(cod, nult, frecuencia)
        crudas[k] = dict(puntos)
        provisionales |= prov
    comunes, series = combinar(definicion, crudas, nult)
    return comunes, series, sorted(provisionales & set(comunes))


def avance(meses, series):
    """Encadena el IPRI al último mes de los IMM: valor del IMM ese mes por la variación
    del IPRI desde entonces. Devuelve el bloque 'avance' de data.json, o None si el
    IPRI no va por delante. Lanza DatosInvalidos si algo no cuadra."""
    ultimo = meses[-1]
    valores = {s["id"]: s["valores"][-1] for s in series}
    crudas, provisionales = {}, set()
    for k, cod in AVANCE.items():
        print(f"· {cod} avance de {MATERIALES[k][0]}")
        puntos, prov = serie(cod, MESES_AVANCE, "M")
        crudas[k] = dict(puntos)
        provisionales |= prov
        if ultimo not in crudas[k]:
            raise DatosInvalidos(f"avance {cod}: no tiene el mes {ultimo} para enlazar con los IMM")
    nuevos = sorted(set.intersection(*(set(c) for c in crudas.values())))
    nuevos = [m for m in nuevos if m > ultimo]
    if not nuevos:
        return None
    salida = []
    for k, cod in AVANCE.items():
        base = crudas[k][ultimo]
        vals = [round(valores[k] * crudas[k][m] / base, 3) for m in nuevos]
        if base <= 0 or not all(math.isfinite(v) and v > 0 for v in vals):
            raise DatosInvalidos(f"avance {cod}: valores no válidos")
        salida.append({"id": k, "serie": cod, "valores": vals})
    return {"tabla": TABLA_AVANCE, "meses": nuevos, "series": salida,
            "provisionales": sorted(provisionales & set(nuevos))}


def comprobar_no_retrocede(nuevo, anterior):
    """El último periodo no puede ser anterior al de los datos ya publicados."""
    if not anterior:
        return
    for clave, campo in (("materiales", "meses"), ("vivienda", "periodos")):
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


def descargar():
    """Descarga y valida todas las series y devuelve el contenido de data.json."""
    meses, mat, prov_mat = bloque(MATERIALES, MESES_MATERIALES, "M")
    for s in mat:
        s["principal"] = s["id"] in PRINCIPALES
        s["estructural"] = s["id"] in ESTRUCTURALES
    # El avance es una estimación: si falla, se avisa pero no frena los datos oficiales.
    try:
        av = avance(meses, mat)
    except Exception as e:  # noqa: BLE001
        print(f"AVISO: sin avance con el IPRI: {e}", file=sys.stderr)
        av = None
    definicion, claves = definicion_vivienda()
    trimestres, viv, prov_viv = bloque(definicion, TRIMESTRES_VIVIENDA, "T")
    for s in viv:
        s["region"], s["tipo"] = claves[s["id"]]
    return {
        "actualizado": dt.date.today().isoformat(),
        "materiales": {"tabla": 8381, "meses": meses, "series": mat, "provisionales": prov_mat,
                       **({"avance": av} if av else {})},
        "vivienda": {
            "tabla": 80270,
            "periodos": trimestres,
            "region_inicial": REGION_INICIAL,
            "regiones": [{"id": r, "nombre": n, "frase": f} for r, (n, f, _c) in REGIONES.items()],
            "series": viv,
            "provisionales": prov_viv,
        },
    }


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
        data = descargar()
        anterior = leer_json(a.salida)
        comprobar_no_retrocede(data, anterior)
    except DatosInvalidos as e:
        print(f"ERROR: datos no válidos, no se escribe nada: {e}", file=sys.stderr)
        sys.exit(1)

    resumen = (f"materiales hasta {data['materiales']['meses'][-1]}, "
               f"vivienda hasta {data['vivienda']['periodos'][-1]}")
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
