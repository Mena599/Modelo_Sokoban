"""Pruebas del algoritmo de referencia DFS (Tabla 3: pila con visitados, no se mide).

DFS no es óptimo, así que su costo no se compara con el óptimo como igualdad:
se comprueba que la solución es válida, que nunca es mejor que la óptima y
que detecta cuando no hay solución.
"""

import pytest

from backend.escenarios.cargador import cargar_texto
from backend.nucleo.busqueda import ALGORITMOS, SIN_SOLUCION, SOLUCION, buscar, dfs
from backend.nucleo.codificacion import codificar
from backend.nucleo.ejecucion import REFERENCIA, corrida_medicion, corrida_visualizacion
from backend.nucleo.heuristicas import crear_hM
from backend.nucleo.modelo import es_meta, mover
from backend.nucleo.poda import crear_podas
from tests.espacio_completo import IDS, TODOS, espacio
from tests.test_busqueda import alcanzables

SIN_SALIDA = "#####\n#$ .#\n# @ #\n#####"


def camino_valido(mapa, inicial, camino):
    s = inicial
    for paso in camino:
        if mover(mapa, s, paso.direccion) != paso:
            return False
        s = paso.estado
    return es_meta(mapa, s)


@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
def test_dfs_encuentra_solucion_valida(ruta):
    esc, _, h_estrella = espacio(ruta)
    r = dfs(esc.mapa, esc.inicial)
    assert r.resultado == SOLUCION
    assert camino_valido(esc.mapa, esc.inicial, r.camino)
    assert r.costo >= h_estrella[esc.inicial]


@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
def test_dfs_con_podas_sigue_resolviendo(ruta):
    esc, _, _ = espacio(ruta)
    m = esc.mapa
    r = dfs(m, esc.inicial, podas=crear_podas(m, esquina=True, estatica=True))
    assert r.resultado == SOLUCION
    assert camino_valido(m, esc.inicial, r.camino)


def test_dfs_sin_solucion_explora_todo_el_espacio():
    esc = cargar_texto(SIN_SALIDA)
    r = dfs(esc.mapa, esc.inicial)
    assert r.resultado == SIN_SOLUCION
    assert r.expandidos == len(alcanzables(esc.mapa, esc.inicial))


def test_dfs_explora_primero_hacia_arriba():
    # Figura 1: desde el inicio solo hay dos acciones, arriba y derecha.
    # DFS expande primero el sucesor "arriba" (orden fijo de DIRECCIONES).
    esc = cargar_texto("#####\n# $.#\n#@  #\n#####")
    m = esc.mapa
    registro = []
    r = dfs(m, esc.inicial, registro=registro)
    expansiones = [e[1] for e in registro if e[0] == "expandir"]
    arriba = mover(m, esc.inicial, 0).estado
    assert expansiones[1] == codificar(arriba, m.F)
    assert r.costo == 2  # arriba y luego derecha: aquí DFS acierta


def test_dfs_no_es_optimo_en_algun_mapa():
    """Sirve para la presentación: DFS da soluciones más largas que BFS."""
    peores = []
    for ruta in TODOS:
        esc, _, h_estrella = espacio(ruta)
        if dfs(esc.mapa, esc.inicial).costo > h_estrella[esc.inicial]:
            peores.append(ruta.stem)
    assert peores, "DFS fue óptimo en todos los mapas"


def test_dfs_es_determinista():
    esc, _, _ = espacio(TODOS[-1])
    a, b = dfs(esc.mapa, esc.inicial), dfs(esc.mapa, esc.inicial)
    assert (a.costo, a.expandidos, a.generados) == (b.costo, b.expandidos, b.generados)
    assert a.camino == b.camino


def test_validacion_de_algoritmo_y_heuristica():
    esc = cargar_texto(SIN_SALIDA)
    m, s = esc.mapa, esc.inicial
    assert set(ALGORITMOS) == {"bfs", "astar", "dfs"}
    with pytest.raises(ValueError):
        buscar(m, s, algoritmo="voraz")
    with pytest.raises(ValueError):
        buscar(m, s, algoritmo="astar")          # sin heurística
    with pytest.raises(ValueError):
        buscar(m, s, heuristica=crear_hM(m), algoritmo="dfs")
    with pytest.raises(ValueError):
        buscar(m, s, heuristica=crear_hM(m), algoritmo="bfs")


def test_configuracion_de_referencia():
    assert list(REFERENCIA) == ["dfs"]
    esc, _, _ = espacio(TODOS[-1])
    config = REFERENCIA["dfs"]
    assert not config.medida
    med = corrida_medicion(config, esc.mapa, esc.inicial)
    vis = corrida_visualizacion(config, esc.mapa, esc.inicial)
    assert med.resultado == vis.resultado == SOLUCION
    assert vis.total_pasos == med.expandidos
