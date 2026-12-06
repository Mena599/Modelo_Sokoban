"""Pruebas de la tabla de traza (traza.py): solo presentación, sin tocar la medición."""

import pytest

from backend.escenarios.cargador import DATOS, cargar_archivo, cargar_texto
from backend.nucleo.busqueda import EXPANDIR, FRONTERA, SIN_SOLUCION
from backend.nucleo.codificacion import codificar
from backend.nucleo.ejecucion import (
    CONFIGURACIONES,
    REFERENCIA,
    corrida_medicion,
    corrida_visualizacion,
)
from backend.nucleo.metricas import resultado_a_dict
from backend.nucleo.modelo import sucesores
from backend.nucleo.traza import construir_traza, formato_nodo, indices_elegidos

MEDIO = DATOS / "medio" / "2_vuelta_al_bloque.txt"
DIFICIL = DATOS / "dificil" / "5_cuatro_cajas_en_espejo.txt"
TODAS = {**CONFIGURACIONES, **REFERENCIA}
CLAVES = list(TODAS)

# La caja está en una esquina que no es destino: no hay solución.
SIN_SALIDA = "#####\n#$ .#\n#@  #\n#####"


@pytest.fixture(scope="module")
def medio():
    return cargar_archivo(MEDIO)


def _vis(clave, esc, **kw):
    return corrida_visualizacion(TODAS[clave], esc.mapa, esc.inicial, **kw)


@pytest.mark.parametrize("clave", CLAVES)
def test_una_fila_por_expansion(medio, clave):
    vis = _vis(clave, medio)
    med = corrida_medicion(TODAS[clave], medio.mapa, medio.inicial)
    filas = vis.traza["filas"]
    assert not vis.traza["recortado"]
    assert len(filas) == med.expandidos == vis.total_pasos
    assert [f["paso"] for f in filas] == list(range(1, len(filas) + 1))


@pytest.mark.parametrize("clave", CLAVES)
def test_lista_cerrada_creciente(medio, clave):
    filas = _vis(clave, medio).traza["filas"]
    assert [f["lista_cerrada"]["total"] for f in filas] == list(range(len(filas)))
    for anterior, fila in zip(filas, filas[1:]):
        assert fila["lista_cerrada"]["ultimos"][-1] == anterior["nodo"]


@pytest.mark.parametrize("clave", CLAVES)
def test_lista_abierta_sin_obsoletos(medio, clave):
    """Sin recorte, los cerrados son los nodos de las filas anteriores: ninguno puede estar abierto."""
    filas = _vis(clave, medio).traza["filas"]
    cerrados = set()
    for fila in filas:
        cerrados.add(fila["nodo"])
        nodos = [n["nodo"] for n in fila["lista_abierta"]["nodos"]]
        assert len(nodos) == len(set(nodos)), "un estado aparece dos veces"
        assert not cerrados & set(nodos), "hay un estado cerrado en la lista abierta"
        ab = fila["lista_abierta"]
        assert ab["mas"] == ab["total"] - len(ab["nodos"])
        assert len(ab["nodos"]) <= 10


@pytest.mark.parametrize("clave", ["astar_hN", "astar_hM_esq", "astar_hE_esq_est"])
def test_lista_abierta_ordenada_por_f_en_astar(medio, clave):
    for fila in _vis(clave, medio).traza["filas"]:
        claves = [(n["f"], n["h"]) for n in fila["lista_abierta"]["nodos"]]
        assert claves == sorted(claves)
        assert fila["f"] == fila["g"] + fila["h"]


def test_lista_abierta_bfs_por_g(medio):
    for fila in _vis("bfs", medio).traza["filas"]:
        gs = [n["g"] for n in fila["lista_abierta"]["nodos"]]
        assert gs == sorted(gs)
        assert fila["h"] is None and fila["f"] == fila["g"]


def test_reapertura_de_astar_deja_una_sola_entrada(medio):
    """Registro armado a mano: el mismo estado entra dos veces; solo queda el de menor g."""
    m, s = medio.mapa, medio.inicial
    c0 = codificar(s, m.F)
    hijo = codificar(sucesores(m, s)[0].estado, m.F)
    registro = [
        (FRONTERA, c0, (0, 4)),
        (EXPANDIR, c0, 0),
        (FRONTERA, hijo, (5, 4)),
        (FRONTERA, hijo, (1, 4)),  # reabierto con menor g
    ]
    traza = construir_traza(registro, m, "astar", [], SIN_SOLUCION, max_pasos=2000)
    abierta = traza["filas"][0]["lista_abierta"]
    assert abierta["total"] == 1
    assert abierta["nodos"] == [{"nodo": formato_nodo(m, hijo), "g": 1, "h": 4, "f": 5}]


@pytest.mark.parametrize("clave", CLAVES)
def test_costo_final_igual_a_bfs(medio, clave):
    bfs = corrida_medicion(CONFIGURACIONES["bfs"], medio.mapa, medio.inicial)
    final = _vis(clave, medio).traza["final"]
    if clave == "dfs":
        assert final["costo"] >= bfs.costo  # DFS no es óptimo
    else:
        assert final["costo"] == bfs.costo
    assert final["empujes"] == sum(m["empuje"] for m in final["movimientos"])
    assert len(final["texto"].split()) == final["costo"]


def test_flechas_dobles_son_empujes(medio):
    final = _vis("astar_hE_esq_est", medio).traza["final"]
    for m in final["movimientos"]:
        assert (m["flecha"] in "⇑⇓⇐⇒") == m["empuje"]


@pytest.mark.parametrize("clave", CLAVES)
def test_sin_solucion(clave):
    esc = cargar_texto(SIN_SALIDA)
    vis = _vis(clave, esc)
    final = vis.traza["final"]
    assert vis.resultado == SIN_SOLUCION
    assert final["texto"] == "Sin solución"
    assert final["costo"] is None and final["movimientos"] == []


def test_recorte_coincide_con_los_pasos():
    esc = cargar_archivo(DIFICIL)
    vis = _vis("bfs", esc)
    traza = vis.traza
    assert traza["recortado"] and traza["k"] == vis.k > 1
    assert [f["paso"] for f in traza["filas"]] == [p.expandidos for p in vis.pasos]
    assert all(f["recortado"] for f in traza["filas"])
    # Aunque se recorte, la lista cerrada sigue exacta.
    assert all(f["lista_cerrada"]["total"] == f["paso"] - 1 for f in traza["filas"])


def test_indices_elegidos():
    assert indices_elegidos(0, 10) == ([], 1)
    assert indices_elegidos(5, 10) == ([0, 1, 2, 3, 4], 1)
    assert indices_elegidos(7, 3) == ([0, 3, 6], 3)
    assert indices_elegidos(8, 3) == ([0, 3, 6, 7], 3)


@pytest.mark.parametrize("clave", list(CONFIGURACIONES))
def test_la_traza_no_cambia_la_medicion(medio, clave):
    config = CONFIGURACIONES[clave]
    sin_tiempo = lambda r: {k: v for k, v in resultado_a_dict(r).items() if not k.startswith("tiempo")}
    antes = sin_tiempo(corrida_medicion(config, medio.mapa, medio.inicial))
    vis = _vis(clave, medio)
    despues = sin_tiempo(corrida_medicion(config, medio.mapa, medio.inicial))
    assert antes == despues
    assert vis.total_pasos == antes["expandidos"]


@pytest.mark.parametrize("clave", list(CONFIGURACIONES))
def test_descartados_por_paso_cuadran_con_la_medicion(medio, clave):
    """Sin recorte, los descartados de cada fila suman los de la medición, regla por regla."""
    from collections import Counter
    med = corrida_medicion(CONFIGURACIONES[clave], medio.mapa, medio.inicial)
    filas = _vis(clave, medio).traza["filas"]
    assert sum(f["descartados"]["total_paso"] for f in filas) == sum(med.descartados.values())
    acumulado = 0
    por_regla = Counter()
    for f in filas:
        d = f["descartados"]
        acumulado += d["total_paso"]
        assert d["acumulado"] == acumulado
        assert d["mas"] == d["total_paso"] - len(d["nodos"])
        por_regla.update(n["regla"] for n in d["nodos"])
    for regla, n in por_regla.items():
        assert n <= med.descartados[regla]


def test_estado_inicial_descartado():
    """En el mapa de demostración, hE vale ∞ desde el inicio: no hay filas y el final lo dice."""
    from backend.escenarios.cargador import listar_demos
    esc = cargar_archivo(listar_demos()[0])
    traza = _vis("astar_hE_esq_est", esc).traza
    assert traza["filas"] == []
    assert traza["final"]["inicial_descartado"] == "h_inf"
    assert _vis("bfs", esc).traza["final"]["inicial_descartado"] is None
