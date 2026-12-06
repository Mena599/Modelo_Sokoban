"""Pruebas de las fronteras (estructuras.py) y del esqueleto de búsqueda (busqueda.py)."""

from collections import deque

import pytest

from backend.escenarios.cargador import cargar_archivo, cargar_texto, listar_escenarios
from backend.nucleo.busqueda import (
    DESCARTAR,
    EXPANDIR,
    FRONTERA,
    LIMITE_MEMORIA,
    LIMITE_TIEMPO,
    SIN_SOLUCION,
    SOLUCION,
    bfs,
    buscar,
)
from backend.nucleo.codificacion import codificar
from backend.nucleo.estructuras import ColaFIFO, ColaPrioridad, Pila
from backend.nucleo.modelo import es_meta, mover, sucesores

FIGURA_1 = "#####\n# $.#\n#@  #\n#####"
SIN_SALIDA = "#####\n#$ .#\n# @ #\n#####"  # caja en esquina sin destino
TODOS = [ruta for rutas in listar_escenarios().values() for ruta in rutas]
IDS = [f"{r.parent.name}/{r.stem}" for r in TODOS]


def ceros(_estado):
    return 0


def alcanzables(mapa, inicial):
    vistos = {inicial}
    cola = deque([inicial])
    while cola:
        for suc in sucesores(mapa, cola.popleft()):
            if suc.estado not in vistos:
                vistos.add(suc.estado)
                cola.append(suc.estado)
    return vistos


def distancia_optima(mapa, inicial):
    """BFS independiente, sin codificación ni esqueleto, para comparar costos."""
    dist = {inicial: 0}
    cola = deque([inicial])
    while cola:
        s = cola.popleft()
        if es_meta(mapa, s):
            return dist[s]
        for suc in sucesores(mapa, s):
            if suc.estado not in dist:
                dist[suc.estado] = dist[s] + 1
                cola.append(suc.estado)
    return None


# --- Fronteras ------------------------------------------------------------------

def test_cola_fifo():
    c = ColaFIFO()
    for x in "abc":
        c.agregar(x)
    assert len(c) == 3
    assert [c.sacar() for _ in range(3)] == list("abc")


def test_pila():
    p = Pila()
    for x in "abc":
        p.agregar(x)
    assert [p.sacar() for _ in range(3)] == list("cba")


def test_cola_prioridad_orden_y_empates():
    c = ColaPrioridad()
    c.agregar("b", (2, 0))
    c.agregar("a1", (1, 5))
    c.agregar("x", (1, 3))
    c.agregar("a2", (1, 5))
    assert [c.sacar() for _ in range(4)] == ["x", "a1", "a2", "b"]
    assert len(c) == 0


def test_cola_prioridad_no_compara_elementos():
    c = ColaPrioridad()
    c.agregar({"no": "comparable"}, (1,))
    c.agregar({"tampoco": 1}, (1,))
    assert c.sacar() == {"no": "comparable"}


# --- BFS -------------------------------------------------------------------------

def test_bfs_figura_1():
    esc = cargar_texto(FIGURA_1)
    r = bfs(esc.mapa, esc.inicial)
    assert r.resultado == SOLUCION
    assert r.costo == 2 and r.empujes == 1
    assert [s.empuje for s in r.camino] == [False, True]
    assert r.expandidos >= 2 and r.generados >= r.expandidos
    assert r.penetrancia == pytest.approx(2 / r.generados)
    assert r.tiempo_ms >= 0


def test_bfs_meta_inicial():
    esc = cargar_texto("#####\n#@* #\n#####")
    r = bfs(esc.mapa, esc.inicial)
    assert r.resultado == SOLUCION
    assert r.camino == [] and r.costo == 0
    assert r.expandidos == 0 and r.generados == 0
    assert r.penetrancia is None


def test_bfs_sin_solucion_explora_todo():
    esc = cargar_texto(SIN_SALIDA)
    r = bfs(esc.mapa, esc.inicial)
    assert r.resultado == SIN_SOLUCION
    assert r.camino is None and r.costo is None and r.penetrancia is None
    assert r.expandidos == len(alcanzables(esc.mapa, esc.inicial))


@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
def test_bfs_es_optimo_y_el_camino_es_valido(ruta):
    esc = cargar_archivo(ruta)
    m = esc.mapa
    r = bfs(m, esc.inicial)
    assert r.resultado == SOLUCION
    assert r.costo == distancia_optima(m, esc.inicial)

    # El camino se puede reproducir paso a paso con la función de transición.
    s = esc.inicial
    for paso in r.camino:
        assert mover(m, s, paso.direccion) == paso
        s = paso.estado
    assert es_meta(m, s)
    assert r.empujes == sum(p.empuje for p in r.camino)

    # Memoria acotada por el espacio alcanzable (ecuación 4 en la práctica).
    assert r.memoria_max <= len(alcanzables(m, esc.inicial))


@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
def test_a_estrella_con_h_cero_da_el_mismo_costo(ruta):
    """Con h = 0, A* es costo uniforme: mismo costo óptimo que BFS."""
    esc = cargar_archivo(ruta)
    r_bfs = bfs(esc.mapa, esc.inicial)
    r_a = buscar(esc.mapa, esc.inicial, heuristica=ceros)
    assert r_a.resultado == SOLUCION
    assert r_a.costo == r_bfs.costo


def test_bfs_es_determinista():
    esc = cargar_archivo(TODOS[-1])
    a = bfs(esc.mapa, esc.inicial)
    b = bfs(esc.mapa, esc.inicial)
    assert (a.costo, a.expandidos, a.generados, a.memoria_max) == (b.costo, b.expandidos, b.generados, b.memoria_max)
    assert a.camino == b.camino


# --- Límites ---------------------------------------------------------------------

def test_limite_de_memoria():
    esc = cargar_archivo(TODOS[-1])
    r = bfs(esc.mapa, esc.inicial, limite_estados=50)
    assert r.resultado == LIMITE_MEMORIA
    assert r.camino is None
    assert r.memoria_max > 50


def test_limite_de_tiempo():
    # Sin solución (la caja de arriba no puede dejar la fila 1), pero la otra caja
    # se mueve libre: BFS haría miles de expansiones si no se cortara.
    esc = cargar_texto("#######\n#  $  #\n#     #\n#  $  #\n#   @ #\n#.   .#\n#######")
    assert bfs(esc.mapa, esc.inicial).expandidos > 256
    r = bfs(esc.mapa, esc.inicial, limite_tiempo_s=0.0)
    assert r.resultado == LIMITE_TIEMPO
    assert r.camino is None


def test_sin_limites():
    esc = cargar_texto(SIN_SALIDA)
    r = bfs(esc.mapa, esc.inicial, limite_tiempo_s=None, limite_estados=None)
    assert r.resultado == SIN_SOLUCION


# --- Registro de eventos -------------------------------------------------------

def test_registro_no_cambia_las_metricas():
    esc = cargar_archivo(TODOS[-1])
    registro = []
    con = bfs(esc.mapa, esc.inicial, registro=registro)
    sin = bfs(esc.mapa, esc.inicial)
    assert (con.costo, con.expandidos, con.generados, con.memoria_max) == \
           (sin.costo, sin.expandidos, sin.generados, sin.memoria_max)

    tipos = [e[0] for e in registro]
    assert registro[0] == (FRONTERA, codificar(esc.inicial, esc.mapa.F), (0, None))
    assert tipos.count(EXPANDIR) == con.expandidos
    # Cada estado entra a la frontera una vez en BFS.
    codigos_frontera = [e[1] for e in registro if e[0] == FRONTERA]
    assert len(codigos_frontera) == len(set(codigos_frontera))


# --- Podas (gancho del esqueleto) -------------------------------------------------

def test_poda_descarta_y_cuenta():
    esc = cargar_texto(FIGURA_1)
    registro = []
    todo_empuje_muere = ("prueba", lambda suc: True)
    r = bfs(esc.mapa, esc.inicial, podas=[todo_empuje_muere], registro=registro)
    assert r.resultado == SIN_SOLUCION
    assert r.descartados["prueba"] >= 1
    descartes = [e for e in registro if e[0] == DESCARTAR]
    assert len(descartes) == r.descartados["prueba"]
    assert all(e[2] == "prueba" for e in descartes)


def test_poda_en_orden_cuenta_en_la_primera():
    esc = cargar_texto(FIGURA_1)
    r = bfs(esc.mapa, esc.inicial, podas=[("primera", lambda s: True), ("segunda", lambda s: True)])
    assert r.descartados["primera"] >= 1
    assert r.descartados["segunda"] == 0


def test_poda_solo_tras_empuje():
    esc = cargar_texto(FIGURA_1)
    vistos = []
    r = bfs(esc.mapa, esc.inicial, podas=[("espia", lambda s: vistos.append(s) or False)])
    assert r.resultado == SOLUCION and r.costo == 2
    assert vistos and all(s.empuje for s in vistos)


def test_h_infinita_descarta():
    esc = cargar_texto(FIGURA_1)
    r = buscar(esc.mapa, esc.inicial, heuristica=lambda s: float("inf"))
    assert r.resultado == SIN_SOLUCION
    assert r.descartados["h_inf"] == 1


# --- Ramificación ("qué tan rápido se ramifica la búsqueda") ----------------------

from backend.nucleo.busqueda import ramificacion_efectiva  # noqa: E402


@pytest.mark.parametrize("n, d, esperado", [
    (2, 2, 1.0),       # N = d: cada nodo generado está en la solución
    (14, 3, 2.0),      # 1 + 2 + 4 + 8 = 15 = N + 1
    (52, 5, 1.92),     # ejemplo de Russell y Norvig
    (7, 1, 7.0),       # profundidad 1: b* = N
])
def test_ramificacion_efectiva_valores_conocidos(n, d, esperado):
    assert ramificacion_efectiva(n, d) == pytest.approx(esperado, abs=0.005)


def test_ramificacion_efectiva_cumple_la_ecuacion():
    for n, d in [(15_301, 34), (744, 16), (40, 4)]:
        b = ramificacion_efectiva(n, d)
        assert sum(b ** i for i in range(d + 1)) == pytest.approx(n + 1, rel=1e-6)


def test_ramificacion_sin_datos():
    assert ramificacion_efectiva(0, 5) is None and ramificacion_efectiva(10, 0) is None
    sin = bfs(cargar_texto(SIN_SALIDA).mapa, cargar_texto(SIN_SALIDA).inicial)
    assert sin.ramificacion_efectiva is None
    assert sin.ramificacion_promedio == pytest.approx(sin.generados / sin.expandidos)
    meta = cargar_texto("#####\n#@* #\n#####")
    r = bfs(meta.mapa, meta.inicial)
    assert r.ramificacion_efectiva is None and r.ramificacion_promedio is None


@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
def test_la_propuesta_se_ramifica_menos_que_bfs(ruta):
    from backend.nucleo.ejecucion import CONFIGURACIONES, corrida_medicion
    esc = cargar_archivo(ruta)
    base = corrida_medicion(CONFIGURACIONES["bfs"], esc.mapa, esc.inicial)
    prop = corrida_medicion(CONFIGURACIONES["astar_hE_esq_est"], esc.mapa, esc.inicial)
    assert base.costo == prop.costo
    assert 0 < prop.ramificacion_efectiva <= base.ramificacion_efectiva
