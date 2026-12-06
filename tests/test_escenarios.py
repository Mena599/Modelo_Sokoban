"""Pruebas de los 15 escenarios y del generador (Fase 1, sección 7)."""

import pytest

from backend.escenarios.cargador import (
    CATALOGO,
    DATOS,
    listar_demos,
    nombre_generado,
    a_texto,
    cargar_archivo,
    cargar_texto,
    listar_escenarios,
)
from backend.escenarios.generador import NIVELES, generar
from backend.nucleo.busqueda import SOLUCION, bfs

TODOS = [(nivel, ruta) for nivel, rutas in listar_escenarios().items() for ruta in rutas]
IDS = [f"{nivel}/{ruta.stem}" for nivel, ruta in TODOS]


def paredes_internas(texto: str) -> int:
    filas = texto.splitlines()
    return sum(ch == "#" for fila in filas[1:-1] for ch in fila[1:-1])


def test_hay_15_escenarios():
    por_nivel = listar_escenarios()
    for nivel, rutas in por_nivel.items():
        nombres = [r.stem for r in rutas]
        semillas = NIVELES[nivel].semillas
        assert nombres == sorted(CATALOGO[nivel]), nivel
        origenes = list(CATALOGO[nivel].values())
        assert sorted(o for o in origenes if o != "mano") == sorted(semillas), nivel
        assert origenes.count("mano") == 2, nivel
    assert sum(len(r) for r in por_nivel.values()) == 15


@pytest.mark.parametrize("nivel,ruta", TODOS, ids=IDS)
def test_escenario_cumple_su_nivel(nivel, ruta):
    """Tamaño, cajas, paredes internas, solución y mínimo de empujes (Tabla 5)."""
    p = NIVELES[nivel]
    texto = ruta.read_text(encoding="utf-8")
    esc = cargar_archivo(ruta)
    m = esc.mapa

    assert (m.filas, m.columnas) == (p.tamano, p.tamano)
    assert p.cajas[0] <= m.n <= p.cajas[1]
    assert p.paredes[0] <= paredes_internas(texto) <= p.paredes[1]

    r = bfs(m, esc.inicial)
    assert r.resultado == SOLUCION, "el escenario no tiene solución"
    assert r.empujes >= p.min_empujes


@pytest.mark.parametrize("nivel", list(NIVELES))
def test_generador_es_reproducible(nivel):
    """Con la misma semilla se obtiene exactamente el archivo guardado."""
    for semilla in NIVELES[nivel].semillas:
        g = generar(NIVELES[nivel], semilla)
        guardado = (DATOS / nivel / f"{nombre_generado(nivel, semilla)}.txt").read_text(encoding="utf-8")
        assert g.texto == guardado
        assert generar(NIVELES[nivel], semilla).texto == g.texto


def test_semillas_distintas_dan_mapas_distintos():
    for p in NIVELES.values():
        textos = {generar(p, s).texto for s in p.semillas}
        assert len(textos) == len(p.semillas)


@pytest.mark.parametrize("nivel,ruta", TODOS, ids=IDS)
def test_a_texto_es_inverso_de_cargar(nivel, ruta):
    texto = ruta.read_text(encoding="utf-8")
    esc = cargar_texto(texto)
    assert a_texto(esc.mapa, esc.inicial) == texto


def test_nombres_ordenados_por_dificultad():
    """El número del nombre sigue los nodos que expande BFS (1 = el más fácil del nivel)."""
    for nivel, rutas in listar_escenarios().items():
        assert [r.stem.split("_")[0] for r in rutas] == ["1", "2", "3", "4", "5"], nivel
        expandidos = [bfs(e.mapa, e.inicial).expandidos for e in map(cargar_archivo, rutas)]
        assert expandidos == sorted(expandidos), nivel


def test_demo_no_tiene_solucion_y_no_entra_en_experimentos():
    demos = listar_demos()
    assert demos, "falta el mapa de demostración"
    experimentos = {r for rutas in listar_escenarios().values() for r in rutas}
    for ruta in demos:
        assert ruta not in experimentos
        esc = cargar_archivo(ruta)
        assert bfs(esc.mapa, esc.inicial).resultado == "sin_solucion"
