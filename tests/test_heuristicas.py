"""Pruebas de las heurísticas (Fase 1, sección 4).

Para cada mapa se construye el espacio alcanzable completo y se calcula h*(s)
exacto para cada estado, con un BFS hacia atrás desde las metas. Así se
comprueba en todos los estados, no solo en el inicial:
- admisibilidad: h(s) ≤ h*(s);
- consistencia: h(s) ≤ 1 + h(s') en cada transición;
- la cadena hN ≤ hM ≤ hE ≤ h*;
- que A* con cada heurística da el mismo costo óptimo que BFS.
"""

import math

import pytest

from backend.escenarios.cargador import cargar_archivo, cargar_texto
from backend.nucleo.busqueda import H_INFINITA, SIN_SOLUCION, SOLUCION, bfs, buscar
from backend.nucleo.distancias import celdas_muertas, distancias_empuje
from backend.nucleo.heuristicas import HEURISTICAS, crear_hE, crear_hM, crear_hN, manhattan
from backend.nucleo.modelo import Estado
from backend.nucleo.poda import crear_podas
from tests.espacio_completo import IDS, TODOS, espacio


# --- Valores a mano ------------------------------------------------------------

def test_manhattan():
    assert manhattan((1, 1), (4, 3)) == 5
    assert manhattan((2, 2), (2, 2)) == 0


def test_hN_y_hM_cuando_dos_cajas_comparten_destino_cercano():
    # Destinos en (1,1) y (1,5); cajas en (2,1) y (3,1). Ambas tienen más cerca (1,1).
    esc = cargar_texto("#######\n#.   .#\n#$    #\n#$  @ #\n#######")
    m, s = esc.mapa, esc.inicial
    assert crear_hN(m)(s) == 1 + 2          # las dos "usan" (1,1)
    assert crear_hM(m)(s) == min(1 + 6, 2 + 5)  # cada una con su propio destino


def test_heuristicas_valen_cero_en_la_meta():
    esc = cargar_texto("#####\n#@* #\n#####")
    for crear in HEURISTICAS.values():
        assert crear(esc.mapa)(esc.inicial) == 0


def test_heuristicas_ignoran_al_montacargas():
    esc = cargar_archivo(TODOS[-1])
    m, s = esc.mapa, esc.inicial
    otro = Estado(next(p for p in range(m.F) if p not in s.cajas and p != s.montacargas), s.cajas)
    for crear in HEURISTICAS.values():
        h = crear(m)
        assert h(s) == h(otro)


@pytest.mark.parametrize("nombre", list(HEURISTICAS))
def test_memo_no_cambia_valores_ni_se_comparte(nombre):
    esc, aristas, _ = espacio(TODOS[-1])
    crear = HEURISTICAS[nombre]
    h = crear(esc.mapa)
    estados = list(aristas)
    valores = [h(s) for s in estados]
    # Con memo lleno, en otro orden y con instancias nuevas sin memo previo: mismos valores.
    assert [h(s) for s in reversed(estados)] == valores[::-1]
    assert [crear(esc.mapa)(s) for s in estados] == valores
    assert len(h.memo) == len({s.cajas for s in estados})
    assert crear(esc.mapa).memo == {}


# --- Propiedades en todo el espacio alcanzable --------------------------------------

@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
@pytest.mark.parametrize("nombre", list(HEURISTICAS))
def test_admisible_en_todos_los_estados(ruta, nombre):
    esc, aristas, h_estrella = espacio(ruta)
    h = HEURISTICAS[nombre](esc.mapa)
    for s, hs in h_estrella.items():
        assert h(s) <= hs, f"{nombre} sobrestima en {s}: {h(s)} > {hs}"


@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
@pytest.mark.parametrize("nombre", list(HEURISTICAS))
def test_consistente_en_todas_las_transiciones(ruta, nombre):
    esc, aristas, _ = espacio(ruta)
    h = HEURISTICAS[nombre](esc.mapa)
    valor = {s: h(s) for s in aristas}
    for s, hijos in aristas.items():
        for suc in hijos:
            assert valor[s] <= 1 + valor[suc.estado]


@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
def test_cadena_hN_hM_hE(ruta):
    esc, aristas, h_estrella = espacio(ruta)
    hN, hM, hE = crear_hN(esc.mapa), crear_hM(esc.mapa), crear_hE(esc.mapa)
    for s in aristas:
        assert hN(s) <= hM(s) <= hE(s)
        if s in h_estrella:
            assert hE(s) <= h_estrella[s]


# --- hE -----------------------------------------------------------------------------

def test_hE_respeta_paredes():
    # La pared (1,3)-(2,3) obliga a rodear: Manhattan dice 2, distE dice 4
    # (abajo, derecha, derecha, arriba).
    esc = cargar_texto("#######\n#  #  #\n# $#. #\n#     #\n#  @  #\n#######")
    m, s = esc.mapa, esc.inicial
    assert crear_hM(m)(s) == 2
    assert crear_hE(m)(s) == 4
    assert bfs(m, s).empujes == 4


def test_hE_infinita_sin_asignacion_finita():
    # Las dos cajas están en la fila de arriba: cada una llega a (1,1), ninguna al
    # destino del centro. Ninguna celda es muerta, pero no hay asignación finita.
    esc = cargar_texto("#######\n#.$$  #\n#     #\n#  .  #\n#    @#\n#######")
    m, s = esc.mapa, esc.inicial
    tabla = distancias_empuje(m)
    assert not (set(s.cajas) & celdas_muertas(tabla))
    assert crear_hE(m, tabla)(s) == math.inf
    assert crear_hM(m)(s) < math.inf

    assert bfs(m, s).resultado == SIN_SOLUCION
    r = buscar(m, s, heuristica=crear_hE(m, tabla), podas=crear_podas(m, True, True, tabla))
    assert r.resultado == SIN_SOLUCION
    assert r.descartados[H_INFINITA] == 1 and r.expandidos == 0


def test_hE_con_tabla_compartida():
    esc, aristas, _ = espacio(TODOS[-1])
    m = esc.mapa
    tabla = distancias_empuje(m)
    propia, compartida = crear_hE(m), crear_hE(m, tabla)
    assert all(propia(s) == compartida(s) for s in aristas)


# --- A* ---------------------------------------------------------------------------

@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
@pytest.mark.parametrize("nombre", list(HEURISTICAS))
def test_a_estrella_es_optimo(ruta, nombre):
    esc, _, h_estrella = espacio(ruta)
    r = buscar(esc.mapa, esc.inicial, heuristica=HEURISTICAS[nombre](esc.mapa))
    assert r.resultado == SOLUCION
    assert r.costo == h_estrella[esc.inicial] == bfs(esc.mapa, esc.inicial).costo


def test_a_estrella_sin_solucion():
    esc = cargar_texto("#####\n#$ .#\n# @ #\n#####")
    for crear in HEURISTICAS.values():
        r = buscar(esc.mapa, esc.inicial, heuristica=crear(esc.mapa))
        assert r.resultado != SOLUCION


def test_a_estrella_registro_no_cambia_metricas():
    esc = cargar_archivo(TODOS[-1])
    h = crear_hM(esc.mapa)
    sin = buscar(esc.mapa, esc.inicial, heuristica=h)
    con = buscar(esc.mapa, esc.inicial, heuristica=h, registro=[])
    assert (sin.costo, sin.expandidos, sin.generados, sin.memoria_max) == \
           (con.costo, con.expandidos, con.generados, con.memoria_max)
