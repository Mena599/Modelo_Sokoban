"""Poda de posiciones muertas (Fase 1, sección 3).

Dos reglas correctas (nunca descartan un estado con solución) e incompletas
(no detectan todos los estados muertos). Ambas se evalúan solo tras un
empuje, y solo sobre la caja que se movió: las demás no cambiaron.

    Regla 1, esquina:  x ∉ D ∧ (x+↑ ∈ M ∨ x+↓ ∈ M) ∧ (x+← ∈ M ∨ x+→ ∈ M)
    Regla 2, estática: x no tiene distancia de empuje finita a ningún destino

Toda esquina sin destino también es muerta estática; por eso el orden es fijo
(esquina, estática y al final h = ∞) y cada descarte se cuenta en una sola
regla. crear_podas arma la lista en ese orden.
"""

from __future__ import annotations

from .busqueda import Poda
from .distancias import celdas_muertas, distancias_empuje
from .modelo import SIN_CELDA, Mapa, Sucesor

ESQUINA = "esquina"
ESTATICA = "estatica"

ARRIBA, ABAJO, IZQUIERDA, DERECHA = range(4)


def esquinas(mapa: Mapa) -> frozenset[int]:
    """Celdas que cumplen la ecuación (5)."""
    resultado = set()
    for x in range(mapa.F):
        if x in mapa.conjunto_destinos:
            continue
        v = mapa.vecino[x]
        vertical = v[ARRIBA] == SIN_CELDA or v[ABAJO] == SIN_CELDA
        horizontal = v[IZQUIERDA] == SIN_CELDA or v[DERECHA] == SIN_CELDA
        if vertical and horizontal:
            resultado.add(x)
    return frozenset(resultado)


def _poda_por_celdas(nombre: str, muertas: frozenset[int]) -> Poda:
    def es_muerto(suc: Sucesor) -> bool:
        return suc.caja_hasta in muertas

    return (nombre, es_muerto)


def crear_poda_esquinas(mapa: Mapa) -> Poda:
    return _poda_por_celdas(ESQUINA, esquinas(mapa))


def crear_poda_estatica(mapa: Mapa, tabla_distE=None) -> Poda:
    """tabla_distE permite reutilizar la precomputación de hE (paso 7)."""
    if tabla_distE is None:
        tabla_distE = distancias_empuje(mapa)
    return _poda_por_celdas(ESTATICA, celdas_muertas(tabla_distE))


def crear_podas(mapa: Mapa, esquina: bool = False, estatica: bool = False, tabla_distE=None) -> list[Poda]:
    """Interruptores independientes, siempre en el orden fijo: esquina, estática."""
    podas = []
    if esquina:
        podas.append(crear_poda_esquinas(mapa))
    if estatica:
        podas.append(crear_poda_estatica(mapa, tabla_distE))
    return podas
