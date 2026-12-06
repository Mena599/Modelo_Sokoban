"""Pruebas de los 15 escenarios y del generador (Fase 1, sección 7)."""

import pytest

from backend.escenarios.cargador import (
    DATOS,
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
        assert nombres == sorted(["mano_1", "mano_2"] + [f"generado_{s}" for s in semillas]), nivel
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
        guardado = (DATOS / nivel / f"generado_{semilla}.txt").read_text(encoding="utf-8")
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
