"""Pruebas de los experimentos (paso 12): correr.py y exportar.py, con el nivel fácil."""

import codecs
import statistics
import xml.etree.ElementTree as ET

import pytest

from backend.escenarios.cargador import DATOS, cargar_archivo
from backend.experimentos import exportar
from backend.experimentos.correr import configuraciones_experimento, correr, correr_una, escribir_csv
from backend.nucleo.busqueda import LIMITE_MEMORIA
from backend.nucleo.ejecucion import CONFIGURACIONES


@pytest.fixture(scope="module")
def filas():
    return correr(niveles=("facil",), repeticiones=2, mostrar=lambda *_: None)


@pytest.fixture(scope="module")
def exportado(filas, tmp_path_factory):
    d = tmp_path_factory.mktemp("resultados")
    escribir_csv(filas, d / "corridas.csv")
    tablas = exportar.exportar(d / "corridas.csv", d, mostrar=lambda *_: None)
    return d, tablas


def test_configuraciones():
    configs = configuraciones_experimento()
    assert len(configs) == 16
    claves = {c.clave for _, c in configs}
    assert len(claves) == 16
    assert set(CONFIGURACIONES) <= claves  # las 4 de la Tabla 3 están incluidas


def test_filas(filas):
    assert len(filas) == 5 * 16
    assert sum(f["tabla3"] for f in filas) == 5 * 4
    for f in filas:
        assert f["resultado"] == "solucion"
        assert f["repeticiones"] == 2
        assert f["tiempo_promedio_ms"] == pytest.approx(statistics.fmean([f["tiempo_1_ms"], f["tiempo_2_ms"]]))
        assert f["desc_total"] == f["desc_esquina"] + f["desc_estatica"] + f["desc_h_inf"]


def test_todas_las_configuraciones_dan_el_optimo(filas):
    """Las 16 son óptimas: mismo costo que BFS en cada escenario."""
    for esc in {f["escenario"] for f in filas}:
        costos = {f["costo"] for f in filas if f["escenario"] == esc}
        assert len(costos) == 1, esc


def test_limite_en_el_calentamiento_no_se_repite():
    esc = cargar_archivo(DATOS / "medio" / "2_vuelta_al_bloque.txt")
    fila = correr_una(CONFIGURACIONES["bfs"], esc.mapa, esc.inicial, repeticiones=5, limite_estados=5)
    assert fila["resultado"] == LIMITE_MEMORIA
    assert fila["repeticiones"] == 0
    assert fila["tiempo_promedio_ms"] is None and fila["tiempo_1_ms"] is None


def test_exportar_archivos(exportado):
    d, _ = exportado
    for nombre in ("tabla_principal.csv", "reduccion_vs_bfs.csv", "efecto_podas.csv", "resumen.md"):
        assert (d / nombre).stat().st_size > 0
    ET.parse(d / "grafica_expandidos.svg")  # SVG bien formado
    ET.parse(d / "grafica_tiempo.svg")
    html = (d / "tablas.html").read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>")
    for titulo in ("Tabla 1", "Tabla 2", "Tabla 3", "Tabla 4", "Glosario"):
        assert titulo in html
    assert html.count("<svg") == 2 and 'id="titulo-expandidos"' in html and 'id="titulo-tiempo"' in html
    assert (d / "tabla_principal.csv").read_bytes().startswith(codecs.BOM_UTF8)  # BOM para Excel


def test_tabla_principal(filas, exportado):
    _, tablas = exportado
    principal = tablas["principal"]
    assert [f["configuracion"] for f in principal] == list(exportar.ORDEN_TABLA3)
    for t in principal:
        valores = [f["expandidos"] for f in filas if f["configuracion"] == t["configuracion"]]
        prom, desv = statistics.fmean(valores), statistics.stdev(valores)
        assert t["n"] == 5 and t["n_limite"] == 0
        assert t["expandidos_prom"] == pytest.approx(prom)
        assert t["expandidos_desv"] == pytest.approx(desv)
    bfs = principal[0]
    assert bfs["reduccion_expandidos_prom"] == 0


def test_efecto_podas(exportado):
    _, tablas = exportado
    podas = tablas["podas"]
    assert len(podas) == 16
    for t in podas:
        if t["podas"] == "ninguna":
            assert t["reduccion_expandidos_prom"] == 0
            assert t["desc_esquina_prom"] == t["desc_estatica_prom"] == 0


def test_las_filas_con_limite_no_entran_en_promedios(filas):
    con_limite = [dict(f) for f in filas]
    con_limite[0]["resultado"] = LIMITE_MEMORIA  # facil, primer escenario, primera config (bfs)
    principal = exportar.tabla_principal(con_limite)
    bfs = next(t for t in principal if t["configuracion"] == "bfs")
    assert bfs["n"] == 4 and bfs["n_limite"] == 1
