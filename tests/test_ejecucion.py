"""Pruebas de las configuraciones, las dos corridas y las métricas (paso 8)."""

import json

import pytest

from backend.escenarios.cargador import cargar_archivo, cargar_texto
from backend.nucleo.busqueda import EXPANDIR, FRONTERA, SOLUCION, buscar
from backend.nucleo.ejecucion import (
    CONFIGURACIONES,
    camino_a_lista,
    compactar_registro,
    configuracion_personalizada,
    corrida_medicion,
    corrida_visualizacion,
    ejecutar,
    preparar,
)
from backend.nucleo.metricas import Cronometro, promedio_y_desviacion, reduccion, resultado_a_dict
from backend.nucleo.modelo import es_meta
from backend.nucleo.poda import ESQUINA, ESTATICA
from tests.espacio_completo import IDS, TODOS, espacio

DIFICIL = TODOS[-1]  # dificil/5_cuatro_cajas_en_espejo, el de más expansiones
CLAVES = list(CONFIGURACIONES)


# --- Configuraciones -------------------------------------------------------------

def test_tabla_3():
    assert CLAVES == ["bfs", "astar_hN", "astar_hM_esq", "astar_hE_esq_est"]
    c = CONFIGURACIONES["astar_hE_esq_est"]
    assert (c.heuristica, c.esquina, c.estatica) == ("hE", True, True)
    assert CONFIGURACIONES["bfs"].heuristica is None


def test_preparar_respeta_interruptores_y_orden():
    m = cargar_archivo(DIFICIL).mapa
    h, podas = preparar(CONFIGURACIONES["bfs"], m)
    assert h is None and podas == []
    h, podas = preparar(CONFIGURACIONES["astar_hM_esq"], m)
    assert h.__name__ == "hM" and [n for n, _ in podas] == [ESQUINA]
    h, podas = preparar(CONFIGURACIONES["astar_hE_esq_est"], m)
    assert h.__name__ == "hE" and [n for n, _ in podas] == [ESQUINA, ESTATICA]


def test_configuracion_personalizada():
    c = configuracion_personalizada("astar", "hM", esquina=False, estatica=True)
    assert (c.clave, c.etiqueta, c.medida) == ("astar_hM_est", "A* + hM + estática", False)
    assert configuracion_personalizada("bfs", None, True, True).clave == "bfs_esq_est"
    # Si coincide con una de la Tabla 3, se marca como medida.
    assert configuracion_personalizada("astar", "hE", True, True).medida
    assert configuracion_personalizada("dfs", None, True, False).etiqueta == "DFS + esquinas"
    for malos in (("astar", "hX"), ("astar", None), ("bfs", "hM"), ("dfs", "hN"), ("voraz", "hM"), ("ida", None)):
        with pytest.raises(ValueError):
            configuracion_personalizada(*malos)


@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
def test_las_4_configuraciones_dan_el_optimo(ruta):
    esc, _, h_estrella = espacio(ruta)
    for clave in CLAVES:
        r = corrida_medicion(CONFIGURACIONES[clave], esc.mapa, esc.inicial)
        assert r.resultado == SOLUCION
        assert r.costo == h_estrella[esc.inicial], clave


# --- Corrida de medición ---------------------------------------------------------

@pytest.mark.parametrize("clave", CLAVES)
def test_tiempo_incluye_preparacion(clave):
    esc = cargar_archivo(DIFICIL)
    r = corrida_medicion(CONFIGURACIONES[clave], esc.mapa, esc.inicial)
    assert r.tiempo_preparacion_ms >= 0 and r.tiempo_ms >= 0
    assert r.tiempo_total_ms == pytest.approx(r.tiempo_preparacion_ms + r.tiempo_ms)


@pytest.mark.parametrize("clave", CLAVES)
def test_medicion_y_visualizacion_exploran_lo_mismo(clave):
    esc = cargar_archivo(DIFICIL)
    config = CONFIGURACIONES[clave]
    med = corrida_medicion(config, esc.mapa, esc.inicial)
    vis = corrida_visualizacion(config, esc.mapa, esc.inicial)
    assert vis.resultado == med.resultado
    assert vis.total_pasos == med.expandidos
    assert vis.pasos[-1].descartados == sum(med.descartados.values())
    assert len(vis.camino) == med.costo


def test_resultado_a_dict_es_json():
    esc = cargar_archivo(DIFICIL)
    d = resultado_a_dict(corrida_medicion(CONFIGURACIONES["astar_hE_esq_est"], esc.mapa, esc.inicial))
    json.dumps(d)
    assert set(d) == {"resultado", "costo", "empujes", "expandidos", "generados", "memoria_max",
                      "penetrancia", "ramificacion_efectiva", "ramificacion_promedio",
                      "descartados", "tiempo_busqueda_ms", "tiempo_preparacion_ms"}
    assert set(d["descartados"]) == {"esquina", "estatica", "h_inf"}


def test_resultado_a_dict_sin_solucion():
    esc = cargar_texto("#####\n#$ .#\n# @ #\n#####")
    d = resultado_a_dict(corrida_medicion(CONFIGURACIONES["bfs"], esc.mapa, esc.inicial))
    json.dumps(d)
    assert d["resultado"] == "sin_solucion"
    assert d["costo"] is None and d["penetrancia"] is None


# --- Registro y visualización ----------------------------------------------------------

def test_registro_anota_la_frontera_al_expandir():
    esc = cargar_archivo(DIFICIL)
    registro = []
    buscar(esc.mapa, esc.inicial, registro=registro)
    primer = next(e for e in registro if e[0] == EXPANDIR)
    assert primer[2] == 0  # BFS: al sacar el inicial la frontera queda vacía


def test_compactar_sin_recorte():
    esc = cargar_archivo(DIFICIL)
    m = esc.mapa
    registro = []
    r = buscar(m, esc.inicial, registro=registro)
    pasos, k, total = compactar_registro(registro, m, max_pasos=10 ** 9)
    assert k == 1 and total == len(pasos) == r.expandidos
    assert [p.expandidos for p in pasos] == list(range(1, total + 1))
    # El primer paso dibuja el estado inicial.
    assert pasos[0].montacargas == m.celda(esc.inicial.montacargas)
    assert pasos[0].cajas == tuple(m.celda(b) for b in esc.inicial.cajas)
    # Cada estado que entra a la frontera (salvo el inicial) aparece en algún paso.
    entradas = sum(1 for e in registro if e[0] == FRONTERA)
    assert sum(p.nuevos for p in pasos) == entradas - 1
    # BFS no tiene entradas obsoletas: frontera = 1 (inicial) + nuevos acumulados − expandidos.
    nuevos = 0
    for p in pasos:
        nuevos += p.nuevos
        assert p.frontera == 1 + nuevos - p.expandidos


def test_compactar_con_recorte():
    esc = cargar_archivo(DIFICIL)
    m = esc.mapa
    registro = []
    r = buscar(m, esc.inicial, registro=registro)
    pasos, k, total = compactar_registro(registro, m, max_pasos=100)
    assert k > 1 and total == r.expandidos
    assert len(pasos) <= 101
    assert pasos[-1].expandidos == r.expandidos           # el último siempre está
    assert pasos[-1].descartados == sum(r.descartados.values())
    acumulados = [p.expandidos for p in pasos]
    assert acumulados == sorted(acumulados)
    assert all(b - a <= k for a, b in zip(acumulados, acumulados[1:]))


def test_visualizacion_avisa_recorte():
    esc = cargar_archivo(DIFICIL)
    vis = corrida_visualizacion(CONFIGURACIONES["bfs"], esc.mapa, esc.inicial, max_pasos=50)
    assert vis.recortado and vis.k > 1
    # Con el máximo por omisión (2 000), BFS en dificil/5_cuatro_cajas_en_espejo (9 402 expansiones) se recorta...
    vis = corrida_visualizacion(CONFIGURACIONES["bfs"], esc.mapa, esc.inicial)
    assert vis.recortado and vis.k == 5
    # ...y un mapa medio no.
    medio = cargar_archivo(next(r for r in TODOS if r.parent.name == "medio"))
    vis = corrida_visualizacion(CONFIGURACIONES["bfs"], medio.mapa, medio.inicial)
    assert not vis.recortado and vis.k == 1


def test_camino_a_lista_llega_a_la_meta():
    esc = cargar_archivo(DIFICIL)
    m = esc.mapa
    r = ejecutar(CONFIGURACIONES["astar_hE_esq_est"], m, esc.inicial)
    lista = camino_a_lista(m, r.camino)
    assert len(lista) == r.costo
    assert sum(p["empuje"] for p in lista) == r.empujes
    assert set(map(tuple, lista[-1]["cajas"])) == {m.celda(z) for z in m.destinos}
    assert es_meta(m, r.camino[-1].estado)
    json.dumps(lista)


# --- Estadísticas ------------------------------------------------------------------

def test_promedio_y_desviacion():
    assert promedio_y_desviacion([1, 2, 3]) == (2.0, 1.0)
    assert promedio_y_desviacion([5]) == (5.0, 0.0)
    with pytest.raises(ValueError):
        promedio_y_desviacion([])


def test_reduccion():
    assert reduccion(10, 100) == pytest.approx(0.9)
    assert reduccion(100, 100) == 0
    assert reduccion(5, 0) is None


def test_cronometro():
    with Cronometro() as c:
        sum(range(1000))
    assert c.ms >= 0
