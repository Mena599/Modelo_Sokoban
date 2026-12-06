"""Pruebas del modelo (Fase 1, sección 2) y de la codificación (sección 8.2)."""

from collections import deque
from math import comb

import pytest

from backend.escenarios.cargador import cargar_texto
from backend.nucleo.codificacion import codificar, decodificar
from backend.nucleo.modelo import (
    DIRECCIONES,
    Estado,
    Mapa,
    crear_estado,
    es_meta,
    mover,
    sucesores,
    validar_estado,
)

ARRIBA, ABAJO, IZQUIERDA, DERECHA = range(4)

# Figura 1 del PDF: el montacargas sube y empuja la caja al destino. Costo óptimo 2.
FIGURA_1 = """
#####
# $.#
#@  #
#####
"""

DOS_CAJAS = """
######
#    #
# $$ #
#.  .#
#  @ #
######
"""


def alcanzables(mapa, inicial):
    """Todos los estados alcanzables desde el inicial, con sus transiciones."""
    vistos = {inicial}
    cola = deque([inicial])
    transiciones = []
    while cola:
        s = cola.popleft()
        for suc in sucesores(mapa, s):
            transiciones.append((s, suc))
            if suc.estado not in vistos:
                vistos.add(suc.estado)
                cola.append(suc.estado)
    return vistos, transiciones


def coord(mapa, estado):
    return mapa.celda(estado.montacargas), {mapa.celda(b) for b in estado.cajas}


# --- Mapa y estado inicial -------------------------------------------------------

def test_figura_1_se_carga():
    esc = cargar_texto(FIGURA_1)
    m = esc.mapa
    assert m.F == 6
    assert m.n == 1
    assert coord(m, esc.inicial) == ((2, 1), {(1, 2)})
    assert [m.celda(z) for z in m.destinos] == [(1, 3)]


def test_F_cuenta_solo_el_interior():
    # 5 x 5 con borde de pared: interior 3 x 3 (Tabla 2).
    esc = cargar_texto("#####\n#@$.#\n#   #\n#   #\n#####")
    assert esc.mapa.F == 9


def test_espacios_fuera_del_muro_no_son_libres():
    esc = cargar_texto("  #####\n  #@$.#\n  #####")
    assert esc.mapa.F == 3


def test_simbolos_combinados():
    esc = cargar_texto("#####\n#+$*#\n#$ .#\n#####")
    m = esc.mapa
    assert m.n == 3  # destinos: +, *, .
    p, cajas = coord(m, esc.inicial)
    assert p == (1, 1)
    assert cajas == {(1, 2), (1, 3), (2, 1)}
    assert {m.celda(z) for z in m.destinos} == {(1, 1), (1, 3), (2, 3)}


@pytest.mark.parametrize(
    "texto",
    [
        "#####\n#@$ #\n#####",          # caja sin destino
        "#####\n#@$$.#\n#####",         # 2 cajas, 1 destino
        "#####\n#$.#\n#####",           # sin montacargas
        "#####\n#@@$.#\n#####",         # dos montacargas
        "#####\n#@$.x#\n#####",         # símbolo desconocido
        "#####\n#@  #\n#####",          # sin cajas
    ],
)
def test_escenarios_invalidos(texto):
    with pytest.raises(ValueError):
        cargar_texto(texto)


def test_validar_estado_rechaza_restricciones_rotas():
    m = cargar_texto(DOS_CAJAS).mapa
    with pytest.raises(ValueError):
        validar_estado(m, Estado(0, (0, 5)))        # montacargas encima de caja
    with pytest.raises(ValueError):
        validar_estado(m, Estado(0, (5, 5)))        # cajas encimadas
    with pytest.raises(ValueError):
        validar_estado(m, Estado(0, (5,)))          # |B| ≠ n
    with pytest.raises(ValueError):
        validar_estado(m, Estado(0, (7, 5)))        # sin ordenar
    with pytest.raises(ValueError):
        validar_estado(m, Estado(m.F, (1, 2)))      # fuera de L
    with pytest.raises(ValueError):
        crear_estado(m, (0, 0), [(2, 2), (2, 3)])   # montacargas en pared


def test_mapa_rechaza_destinos_invalidos():
    with pytest.raises(ValueError):
        Mapa(3, 3, [(1, 1)], [(0, 0)])
    with pytest.raises(ValueError):
        Mapa(3, 3, [(1, 1)], [])


# --- Acciones --------------------------------------------------------------------

def test_figura_1_se_resuelve_en_dos_movimientos():
    esc = cargar_texto(FIGURA_1)
    m, s = esc.mapa, esc.inicial
    assert not es_meta(m, s)
    s1 = mover(m, s, ARRIBA)
    assert s1 is not None and not s1.empuje
    s2 = mover(m, s1.estado, DERECHA)
    assert s2 is not None and s2.empuje
    assert (m.celda(s2.caja_desde), m.celda(s2.caja_hasta)) == ((1, 2), (1, 3))
    assert es_meta(m, s2.estado)


def test_caminar_contra_pared_no_es_accion():
    esc = cargar_texto(FIGURA_1)
    m, s = esc.mapa, esc.inicial
    assert mover(m, s, IZQUIERDA) is None
    assert mover(m, s, ABAJO) is None
    assert [DIRECCIONES[x.direccion][0] for x in sucesores(m, s)] == ["arriba", "derecha"]


def test_no_empuja_contra_pared():
    esc = cargar_texto("#####\n#@$.#\n#####")
    m = esc.mapa
    s = mover(m, esc.inicial, DERECHA)
    assert s.empuje and es_meta(m, s.estado)
    # La caja ya está junto a la pared: otro empuje a la derecha no es válido.
    assert mover(m, s.estado, DERECHA) is None


def test_no_empuja_dos_cajas():
    esc = cargar_texto("######\n#@$$.#\n#   .#\n######")
    assert mover(esc.mapa, esc.inicial, DERECHA) is None


def test_no_jala():
    esc = cargar_texto("######\n# $@.#\n#    #\n######")
    m = esc.mapa
    s = mover(m, esc.inicial, DERECHA)  # se aleja de la caja
    assert s is not None and not s.empuje
    assert coord(m, s.estado)[1] == {(1, 2)}  # la caja no se movió


def test_meta_ignora_al_montacargas():
    m = cargar_texto(FIGURA_1).mapa
    z = m.destinos
    for p in range(m.F):
        if p not in z:
            assert es_meta(m, Estado(p, z))


def test_restricciones_tabla_1_en_todo_el_espacio():
    """Revisa cada transición alcanzable contra la Tabla 1."""
    for texto in (FIGURA_1, DOS_CAJAS):
        esc = cargar_texto(texto)
        m = esc.mapa
        estados, transiciones = alcanzables(m, esc.inicial)

        assert len(estados) <= comb(m.F, m.n) * (m.F - m.n)  # ecuación (4)
        for s in estados:
            validar_estado(m, s)

        for s, suc in transiciones:
            t = suc.estado
            validar_estado(m, t)
            _, df, dc = DIRECCIONES[suc.direccion]
            p, q = m.celda(s.montacargas), m.celda(t.montacargas)
            assert q == (p[0] + df, p[1] + dc)  # un paso en la dirección elegida
            quitadas = set(s.cajas) - set(t.cajas)
            puestas = set(t.cajas) - set(s.cajas)
            assert len(quitadas) <= 1  # una caja a la vez
            if suc.empuje:
                (bq,), (br,) = quitadas, puestas
                assert bq == t.montacargas  # la caja estaba en q
                cq, cr = m.celda(bq), m.celda(br)
                # sin jalar: r − q = q − p
                assert (cr[0] - cq[0], cr[1] - cq[1]) == (cq[0] - p[0], cq[1] - p[1])
            else:
                assert not quitadas and not puestas


# --- Codificación ----------------------------------------------------------------

def test_codificacion_es_biyectiva():
    for texto in (FIGURA_1, DOS_CAJAS):
        esc = cargar_texto(texto)
        m = esc.mapa
        estados, _ = alcanzables(m, esc.inicial)
        codigos = set()
        for s in estados:
            c = codificar(s, m.F)
            assert decodificar(c, m.F, m.n) == s
            codigos.add(c)
        assert len(codigos) == len(estados)


def test_codificacion_ejemplo():
    # F = 10: p = 3, cajas = (1, 7) -> 3·100 + 1·10 + 7 = 317
    assert codificar(Estado(3, (1, 7)), 10) == 317
    assert decodificar(317, 10, 2) == Estado(3, (1, 7))
