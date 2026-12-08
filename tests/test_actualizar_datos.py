"""Tests de actualizar_datos.py, sin red: las descargas del INE se sustituyen por
los datos de data.json y se trabaja sobre copias de index.html y data.json.

Ejecutar desde la raíz del repositorio:
    python -m unittest discover -s tests -t . -v
"""
import contextlib
import copy
import datetime as dt
import io
import json
import math
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import actualizar_datos as ad

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(RAIZ, "data.json")
HTML = os.path.join(RAIZ, "index.html")

DEF = {"x": ("X", "S1"), "y": ("Y", "S2")}
MESES = [f"{2020 + i // 12}-{i % 12 + 1:02d}" for i in range(24)]


def crudas(**cambios):
    """Dos series completas de 24 meses; cambios={id: dict} sustituye alguna."""
    base = {k: {p: 100.0 + i for i, p in enumerate(MESES)} for k in DEF}
    base.update(cambios)
    return base


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return f.read()


def silencio():
    """Oculta los print del script durante los tests."""
    pila = contextlib.ExitStack()
    pila.enter_context(contextlib.redirect_stdout(io.StringIO()))
    pila.enter_context(contextlib.redirect_stderr(io.StringIO()))
    return pila


class TestSerie(unittest.TestCase):
    def test_usa_anyo_y_periodo_y_omite_nulos(self):
        respuesta = {"Data": [
            {"Anyo": 2026, "FK_Periodo": 3, "Valor": 101.23456, "Fecha": 0, "FK_TipoDato": 2},
            {"Anyo": 2026, "FK_Periodo": 1, "Valor": 100, "FK_TipoDato": 1},
            {"Anyo": 2026, "FK_Periodo": 2, "Valor": None},
        ]}
        with mock.patch.object(ad, "get_json", return_value=respuesta):
            self.assertEqual(ad.serie("IMM26", 3, "M"),
                             ([("2026-01", 100.0), ("2026-03", 101.235)], {"2026-03"}))
            self.assertEqual(ad.serie("IPV1", 3, "A"),
                             ([("2026", 100.0), ("2026", 101.235)], {"2026"}))

    def test_trimestres(self):
        respuesta = {"Data": [
            {"Anyo": 2025, "FK_Periodo": 22, "Valor": 99, "FK_TipoDato": 1},
            {"Anyo": 2026, "FK_Periodo": 19, "Valor": 100, "FK_TipoDato": 1},
        ]}
        with mock.patch.object(ad, "get_json", return_value=respuesta):
            self.assertEqual(ad.serie("IPV1549", 2, "T"),
                             ([("2025T4", 99.0), ("2026T1", 100.0)], set()))
        respuesta["Data"][0]["FK_Periodo"] = 3
        with mock.patch.object(ad, "get_json", return_value=respuesta):
            with self.assertRaisesRegex(ad.DatosInvalidos, "trimestral"):
                ad.serie("IPV1549", 2, "T")

    def test_respuesta_sin_datos(self):
        with mock.patch.object(ad, "get_json", return_value={"Data": None}):
            self.assertEqual(ad.serie("IMM26", 3, "M"), ([], set()))


class TestCombinar(unittest.TestCase):
    def test_series_completas(self):
        periodos, series = ad.combinar(DEF, crudas(), 24)
        self.assertEqual(periodos, MESES)
        self.assertEqual([s["id"] for s in series], ["x", "y"])
        self.assertEqual(series[0]["serie"], "S1")
        self.assertEqual(len(series[1]["valores"]), 24)

    def test_admite_algun_hueco_dentro_del_margen(self):
        con_hueco = {p: 100.0 for p in MESES if p != "2020-06"}
        periodos, series = ad.combinar(DEF, crudas(y=con_hueco), 24)
        self.assertNotIn("2020-06", periodos)
        self.assertEqual(len(series[0]["valores"]), 23)

    def test_serie_corta(self):
        corta = {p: 100.0 for p in MESES[-10:]}
        with self.assertRaisesRegex(ad.DatosInvalidos, "S2 .*10 periodos"):
            ad.combinar(DEF, crudas(y=corta), 24)

    def test_serie_retrasada(self):
        retrasada = {p: 100.0 for p in MESES[:-1]}
        with self.assertRaisesRegex(ad.DatosInvalidos, "no acaban en el mismo periodo"):
            ad.combinar(DEF, crudas(y=retrasada), 24)

    def test_serie_vacia(self):
        with self.assertRaisesRegex(ad.DatosInvalidos, "S2 .*0 periodos"):
            ad.combinar(DEF, crudas(y={}), 24)

    def test_valores_no_validos(self):
        for malo in (math.nan, math.inf, 0.0, -5.0):
            with self.subTest(valor=malo):
                serie = {p: 100.0 for p in MESES}
                serie["2020-04"] = malo
                with self.assertRaisesRegex(ad.DatosInvalidos, "no válidos en 2020-04"):
                    ad.combinar(DEF, crudas(y=serie), 24)

    def test_pocos_periodos_comunes(self):
        # Cada serie tiene 22 meses (el mínimo) y acaban igual, pero solo comparten 20.
        x = {p: 100.0 for p in MESES[:21] + MESES[23:]}
        y = {p: 100.0 for p in MESES[2:]}
        with self.assertRaisesRegex(ad.DatosInvalidos, "periodos comunes"):
            ad.combinar(DEF, {"x": x, "y": y}, 24)


class TestAvance(unittest.TestCase):
    """Avance con el IPRI encadenado al último mes de los IMM."""

    MESES = ["2026-02", "2026-03"]

    def series(self):
        return [{"id": k, "valores": [100.0, 150.0]} for k in ad.AVANCE]

    def ipri(self, meses, valores, provisionales=()):
        return (list(zip(meses, valores)), set(provisionales))

    def test_encadena_con_el_ultimo_mes(self):
        r = self.ipri(["2026-03", "2026-04", "2026-05"], [200.0, 210.0, 220.0], ["2026-05"])
        with mock.patch.object(ad, "serie", return_value=r), silencio():
            av = ad.avance(self.MESES, self.series())
        self.assertEqual(av["meses"], ["2026-04", "2026-05"])
        self.assertEqual(av["provisionales"], ["2026-05"])
        self.assertEqual(av["series"][0]["valores"], [157.5, 165.0])  # 150 × 210/200 y × 220/200
        self.assertEqual(len(av["series"]), len(ad.AVANCE))

    def test_sin_meses_nuevos(self):
        r = self.ipri(["2026-02", "2026-03"], [200.0, 210.0])
        with mock.patch.object(ad, "serie", return_value=r), silencio():
            self.assertIsNone(ad.avance(self.MESES, self.series()))

    def test_sin_el_mes_de_enlace(self):
        r = self.ipri(["2026-04", "2026-05"], [200.0, 210.0])
        with mock.patch.object(ad, "serie", return_value=r), silencio():
            with self.assertRaisesRegex(ad.DatosInvalidos, "enlazar"):
                ad.avance(self.MESES, self.series())

    def test_si_falla_no_frena_los_datos_oficiales(self):
        with open(DATA, encoding="utf-8") as f:
            data = json.load(f)
        m, v = data["materiales"], data["vivienda"]
        respuestas = [(m["meses"], m["series"], []), (v["periodos"], v["series"], [])]
        with mock.patch.object(ad, "bloque", side_effect=respuestas), \
                mock.patch.object(ad, "avance", side_effect=ad.DatosInvalidos("roto")), silencio():
            nuevo = ad.descargar()
        self.assertNotIn("avance", nuevo["materiales"])
        self.assertEqual(nuevo["materiales"]["meses"], m["meses"])


class TestNoRetrocede(unittest.TestCase):
    def datos(self, mes, trimestre):
        return {"materiales": {"meses": [mes]}, "vivienda": {"periodos": [trimestre]}}

    def test_retrocede(self):
        with self.assertRaisesRegex(ad.DatosInvalidos, "materiales.*2026-03 a 2026-02"):
            ad.comprobar_no_retrocede(self.datos("2026-02", "2025T4"), self.datos("2026-03", "2025T4"))
        with self.assertRaisesRegex(ad.DatosInvalidos, "vivienda"):
            ad.comprobar_no_retrocede(self.datos("2026-03", "2025T3"), self.datos("2026-03", "2025T4"))

    def test_avanza_o_igual(self):
        ad.comprobar_no_retrocede(self.datos("2026-04", "2025T4"), self.datos("2026-03", "2025T4"))
        ad.comprobar_no_retrocede(self.datos("2026-03", "2025T4"), self.datos("2026-03", "2025T4"))

    def test_sin_datos_anteriores(self):
        ad.comprobar_no_retrocede(self.datos("2026-03", "2025T4"), None)
        ad.comprobar_no_retrocede(self.datos("2026-03", "2025T4"), {"otra": 1})


class TestAntiguedad(unittest.TestCase):
    def test_meses_de_antiguedad(self):
        self.assertEqual(ad.meses_de_antiguedad("2026-03", dt.date(2026, 12, 7)), 9)
        self.assertEqual(ad.meses_de_antiguedad("2025-12", dt.date(2026, 1, 31)), 1)
        self.assertEqual(ad.meses_de_antiguedad("2026-03", dt.date(2026, 3, 1)), 0)

    def test_umbral(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = os.path.join(tmp, "data.json")
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump({"materiales": {"meses": ["2026-01", "2026-03"]}}, f)
            with silencio():
                ad.comprobar_antiguedad(ruta, 12, dt.date(2027, 3, 31))  # 12 meses: vale
                with self.assertRaises(SystemExit) as e:
                    ad.comprobar_antiguedad(ruta, 12, dt.date(2027, 4, 1))  # 13 meses
            self.assertEqual(e.exception.code, 1)

    def test_fichero_ausente(self):
        with silencio(), self.assertRaises(SystemExit) as e:
            ad.comprobar_antiguedad("/no/existe/data.json", 12)
        self.assertEqual(e.exception.code, 1)


class TestHtml(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.html = os.path.join(self.tmp, "index.html")
        shutil.copy(HTML, self.html)
        with open(DATA, encoding="utf-8") as f:
            self.data = json.load(f)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def embebido(self):
        return json.loads(ad.SCRIPT_DATOS.search(leer(self.html)).group(2).replace("<\\/", "</"))

    def test_fmes_y_textos_fijos(self):
        self.assertEqual(ad.fmes("2026-03"), "mar 2026")
        self.assertEqual(ad.fmes("2025-12"), "dic 2025")
        d = {"actualizado": "2026-12-05", "materiales": {"meses": ["2026-03"]}}
        self.assertEqual(ad.textos_fijos(d),
                         {"hasta": "mar 2026", "actualizado": "Revisado 05/12/2026", "rev": "05/12/2026"})

    def test_el_html_del_repositorio_esta_sincronizado(self):
        # El workflow lo mantiene así; si falla, falta ejecutar el script.
        self.assertFalse(ad.incrustar_en_html(self.html, self.data))

    def test_sustituye_datos_y_textos(self):
        nuevo = copy.deepcopy(self.data)
        nuevo["actualizado"] = "2027-01-15"
        nuevo["materiales"]["meses"][-1] = "2026-09"
        self.assertTrue(ad.incrustar_en_html(self.html, nuevo))
        html = leer(self.html)
        self.assertEqual(self.embebido(), nuevo)
        self.assertIn('<b id="hasta">sep 2026</b>', html)
        self.assertIn('<span id="actualizado">Revisado 15/01/2027</span>', html)
        self.assertIn('<span id="rev" class="num">15/01/2027</span>', html)
        self.assertFalse(ad.incrustar_en_html(self.html, nuevo), "la segunda pasada no cambia nada")

    def test_el_json_no_puede_cerrar_el_script(self):
        nuevo = copy.deepcopy(self.data)
        nuevo["vivienda"]["series"][0]["nombre"] = "</script><b>x"
        ad.incrustar_en_html(self.html, nuevo)
        self.assertEqual(len(ad.SCRIPT_DATOS.findall(leer(self.html))), 1)
        self.assertEqual(self.embebido(), nuevo)

    def test_falta_un_elemento(self):
        with open(self.html, "w", encoding="utf-8") as f:
            f.write(leer(HTML).replace('id="rev"', 'id="otro"'))
        with self.assertRaisesRegex(ad.DatosInvalidos, 'id="rev"'):
            ad.incrustar_en_html(self.html, self.data)

    def test_falta_el_bloque_de_datos(self):
        with open(self.html, "w", encoding="utf-8") as f:
            f.write(leer(HTML).replace('id="datos"', 'id="otros"'))
        with self.assertRaisesRegex(ad.DatosInvalidos, 'id="datos"'):
            ad.incrustar_en_html(self.html, self.data)


class TestMain(unittest.TestCase):
    """main() de principio a fin, con bloque() devolviendo los datos de data.json."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.json = os.path.join(self.tmp, "data.json")
        self.html = os.path.join(self.tmp, "index.html")
        shutil.copy(DATA, self.json)
        shutil.copy(HTML, self.html)
        with open(DATA, encoding="utf-8") as f:
            self.data = json.load(f)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def ejecutar(self, data):
        m, v = data["materiales"], data["vivienda"]
        respuestas = [(m["meses"], m["series"], m["provisionales"]),
                      (v["periodos"], v["series"], v["provisionales"])]
        argv = ["actualizar_datos.py", "-o", self.json, "--html", self.html]
        with mock.patch.object(ad, "bloque", side_effect=respuestas), \
                mock.patch.object(ad, "avance", return_value=m.get("avance")), \
                mock.patch.object(sys, "argv", argv), silencio():
            ad.main()

    def test_sin_datos_nuevos_no_reescribe(self):
        antes_json, antes_html = leer(self.json), leer(self.html)
        self.ejecutar(self.data)
        self.assertEqual(leer(self.json), antes_json)
        self.assertEqual(leer(self.html), antes_html)

    def test_con_datos_nuevos_escribe_con_fecha_de_hoy(self):
        nuevo = copy.deepcopy(self.data)
        nuevo["materiales"]["series"][0]["valores"][-1] += 1
        self.ejecutar(nuevo)
        escrito = json.loads(leer(self.json))
        self.assertEqual(escrito["actualizado"], dt.date.today().isoformat())
        self.assertEqual(escrito["materiales"], nuevo["materiales"])
        hoy = dt.date.today().strftime("%d/%m/%Y")
        self.assertIn(f'<span id="actualizado">Revisado {hoy}</span>', leer(self.html))

    def test_datos_que_retroceden_no_se_escriben(self):
        viejo = copy.deepcopy(self.data)
        viejo["materiales"]["meses"] = viejo["materiales"]["meses"][:-1]
        for s in viejo["materiales"]["series"]:
            s["valores"] = s["valores"][:-1]
        antes = leer(self.json)
        with self.assertRaises(SystemExit) as e:
            self.ejecutar(viejo)
        self.assertEqual(e.exception.code, 1)
        self.assertEqual(leer(self.json), antes)


if __name__ == "__main__":
    unittest.main()
