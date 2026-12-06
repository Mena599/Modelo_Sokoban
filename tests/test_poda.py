"""Pruebas de la poda (Fase 1, sección 3) y de la distancia de empuje (sección 4.3)."""

import pytest

from backend.escenarios.cargador import cargar_texto
from backend.nucleo.busqueda import SOLUCION, buscar
from backend.nucleo.distancias import INFINITO, celdas_muertas, distancias_empuje
from backend.nucleo.heuristicas import crear_hM, manhattan
from backend.nucleo.modelo import Estado, mover
from backend.nucleo.poda import ARRIBA, ESQUINA, ESTATICA, IZQUIERDA, crear_podas, esquinas
from tests.espacio_completo import IDS, TODOS, espacio

# Figura 2 del PDF: X (1,1) es esquina sin destino; G en (1,3) es esquina con destino.
FIGURA_2 = "#####\n#  .#\n#  $#\n#@  #\n#####"

# Interior 5 × 5 abierto con un destino al centro: los bordes son muertos.
ABIERTO = "#######\n#     #\n#     #\n#  .  #\n#  $  #\n# @   #\n#######"

CONFIGS_PODA = [(False, False), (True, False), (False, True), (True, True)]


def celdas(mapa, indices):
    return {mapa.celda(i) for i in indices}


# --- Regla 1: esquinas --------------------------------------------------------------

def test_esquinas_figura_2():
    m = cargar_texto(FIGURA_2).mapa
    # (1,3) también es esquina geométrica, pero tiene destino.
    assert celdas(m, esquinas(m)) == {(1, 1), (3, 1), (3, 3)}


def test_esquinas_con_pared_interna():
    m = cargar_texto("######\n#   .#\n# #  #\n#  $@#\n######").mapa
    e = celdas(m, esquinas(m))
    assert (1, 1) in e and (3, 1) in e and (3, 4) in e
    assert (1, 4) not in e        # destino
    assert (1, 2) not in e        # pared abajo (2,2), pero ninguna a los lados
    assert (2, 1) not in e        # pared a la izquierda y a la derecha, ninguna arriba o abajo


def test_poda_esquina_descarta_el_empuje_a_la_esquina():
    m = cargar_texto(FIGURA_2).mapa
    (nombre, es_muerto), = crear_podas(m, esquina=True)
    assert nombre == ESQUINA
    # Caja en (1,2), montacargas en (1,3): empujar a la izquierda la deja en la esquina (1,1).
    s = Estado(m.indice[(1, 3)], (m.indice[(1, 2)],))
    suc = mover(m, s, IZQUIERDA)
    assert suc.empuje and m.celda(suc.caja_hasta) == (1, 1)
    assert es_muerto(suc)
    # Caja en (2,2), montacargas en (3,2): empujar hacia arriba la deja en (1,2), que no es esquina.
    s = Estado(m.indice[(3, 2)], (m.indice[(2, 2)],))
    suc = mover(m, s, ARRIBA)
    assert suc.empuje and m.celda(suc.caja_hasta) == (1, 2)
    assert not es_muerto(suc)


# --- Distancia de empuje y regla 2 -------------------------------------------------

def test_distE_en_mapa_abierto():
    m = cargar_texto(ABIERTO).mapa
    tabla = distancias_empuje(m)
    z = m.celda(m.destinos[0])
    for i in range(m.F):
        f, c = m.celda(i)
        en_borde = f in (1, 5) or c in (1, 5)
        if en_borde:
            assert tabla[i][0] == INFINITO, (f, c)
        else:
            assert tabla[i][0] == manhattan((f, c), z), (f, c)


def test_muerte_estatica_en_mapa_abierto():
    m = cargar_texto(ABIERTO).mapa
    muertas = celdas(m, celdas_muertas(distancias_empuje(m)))
    bordes = {(f, c) for f in range(1, 6) for c in range(1, 6) if f in (1, 5) or c in (1, 5)}
    assert muertas == bordes


def test_borde_con_destino_no_es_muerto():
    # Destino en el borde de arriba: la fila 1 sí lleva a él (empujando a lo largo de la pared).
    m = cargar_texto("#######\n#  .  #\n#     #\n#  $ @#\n#######").mapa
    muertas = celdas(m, celdas_muertas(distancias_empuje(m)))
    assert (1, 1) in muertas and (1, 5) in muertas    # esquinas
    assert (1, 2) not in muertas and (1, 4) not in muertas
    assert (3, 2) in muertas                            # fila de abajo, sin destino


@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
def test_distE_acota_por_abajo_a_los_empujes_reales(ruta):
    """distE ≥ Manhattan (respeta paredes) y destino a sí mismo = 0."""
    esc, _, _ = espacio(ruta)
    m = esc.mapa
    tabla = distancias_empuje(m)
    for i in range(m.F):
        for k, z in enumerate(m.destinos):
            assert tabla[i][k] >= manhattan(m.celda(i), m.celda(z))
    for k, z in enumerate(m.destinos):
        assert tabla[z][k] == 0


@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
def test_toda_esquina_es_muerta_estatica(ruta):
    esc, _, _ = espacio(ruta)
    m = esc.mapa
    assert esquinas(m) <= celdas_muertas(distancias_empuje(m))


# --- Correctitud: nunca se descarta un estado con solución ------------------------------

@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
def test_reglas_correctas_en_todo_el_espacio(ruta):
    """Ningún empuje que lleve a un estado con solución es descartado por ninguna regla."""
    esc, aristas, h_estrella = espacio(ruta)
    m = esc.mapa
    podas = crear_podas(m, esquina=True, estatica=True)
    for s, hijos in aristas.items():
        for suc in hijos:
            if suc.empuje and suc.estado in h_estrella:
                for nombre, es_muerto in podas:
                    assert not es_muerto(suc), f"{nombre} descarta un estado con solución"


# --- Integración con la búsqueda -----------------------------------------------------

@pytest.mark.parametrize("ruta", TODOS, ids=IDS)
@pytest.mark.parametrize("esquina,estatica", CONFIGS_PODA)
def test_con_poda_se_conserva_el_optimo(ruta, esquina, estatica):
    esc, _, h_estrella = espacio(ruta)
    m = esc.mapa
    optimo = h_estrella[esc.inicial]
    podas = crear_podas(m, esquina=esquina, estatica=estatica)
    for heuristica in (None, crear_hM(m)):
        r = buscar(m, esc.inicial, heuristica=heuristica, podas=podas)
        assert r.resultado == SOLUCION
        assert r.costo == optimo


def test_orden_fijo_y_conteo_por_regla():
    m = cargar_texto(ABIERTO).mapa
    assert [n for n, _ in crear_podas(m, esquina=True, estatica=True)] == [ESQUINA, ESTATICA]
    assert [n for n, _ in crear_podas(m, estatica=True)] == [ESTATICA]
    assert crear_podas(m) == []


def test_esquina_primero_se_lleva_los_descartes_de_esquinas():
    # La caja puede ir de (2,2) a (1,2), que está viva, y de ahí a la esquina (1,1).
    # También puede ir a (2,1), muerta estática pero no esquina.
    esc = cargar_texto("#####\n#  .#\n# $ #\n#@  #\n#####")
    m, s = esc.mapa, esc.inicial
    ambas = buscar(m, s, podas=crear_podas(m, esquina=True, estatica=True))
    solo_estatica = buscar(m, s, podas=crear_podas(m, estatica=True))
    assert ambas.descartados[ESQUINA] > 0 and ambas.descartados[ESTATICA] > 0
    # Los mismos estados se descartan; solo cambia en qué regla se cuentan.
    assert ambas.descartados[ESQUINA] + ambas.descartados[ESTATICA] == solo_estatica.descartados[ESTATICA]
    assert ambas.expandidos == solo_estatica.expandidos
