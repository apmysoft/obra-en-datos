#!/usr/bin/env python3
"""
Observatorio de la construcción · actualización de datos desde la API del INE.

Descarga las series del observatorio y escribe data.json, que la web lee al cargar.
Sin dependencias: solo la biblioteca estándar de Python 3.9+.

Uso:
    python actualizar_datos.py              # escribe ./data.json
    python actualizar_datos.py -o web/data.json

Para añadir un indicador basta con añadir su código de serie a MATERIALES o VIVIENDA.
Los códigos se buscan con el MCP del INE (ine_select_*) o en
https://servicios.ine.es/wstempus/js/ES/SERIES_TABLA/<id_tabla>
"""
import argparse
import datetime as dt
import json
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
    for o in d["Data"]:
        if o.get("Valor") is None:
            continue
        per = f"{o['Anyo']}-{int(o['FK_Periodo']):02d}" if mensual else str(o["Anyo"])
        puntos.append((per, round(float(o["Valor"]), 3)))
    puntos.sort()
    return puntos


def bloque(definicion, nult, mensual):
    crudas = {}
    for k, (nombre, cod) in definicion.items():
        print(f"· {cod} {nombre}")
        crudas[k] = dict(serie(cod, nult, mensual))
    # periodos comunes a todas las series, para que las líneas sean comparables
    comunes = sorted(set.intersection(*(set(s) for s in crudas.values())))
    series = [
        {"id": k, "nombre": n, "serie": c, "valores": [crudas[k][p] for p in comunes]}
        for k, (n, c) in definicion.items()
    ]
    return comunes, series


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--salida", default="data.json")
    a = ap.parse_args()

    meses, mat = bloque(MATERIALES, MESES_MATERIALES, mensual=True)
    anios, viv = bloque(VIVIENDA, ANIOS_VIVIENDA, mensual=False)
    data = {
        "actualizado": dt.date.today().isoformat(),
        "materiales": {"tabla": 8381, "meses": meses, "series": mat},
        "vivienda": {"tabla": 80271, "anios": [int(x) for x in anios], "series": viv},
    }
    with open(a.salida, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"OK → {a.salida}  (materiales hasta {meses[-1]}, vivienda hasta {anios[-1]})")


if __name__ == "__main__":
    main()
