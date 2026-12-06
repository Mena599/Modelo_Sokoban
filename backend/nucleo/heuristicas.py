"""Heurísticas de A* (Fase 1, sección 4).

Cada heurística se construye una vez por mapa (crear_*), con las distancias
precalculadas, y devuelve una función Estado -> número. Solo dependen de las
cajas: caminar no cambia su valor.

Por eso todas guardan su valor por configuración de cajas (memo). La mayoría de
los estados generados son pasos de caminar que repiten las cajas del padre: en
dificil/4_fila_de_destinos hay 8 913 generados y solo 422 configuraciones distintas.
El memo no cambia ningún valor ni los nodos expandidos, solo el tiempo, y se
aplica igual a todas para que la comparación sea justa. Su tamaño no cuenta en
la métrica de memoria (frontera + expandidos). Cada crear_* da un memo nuevo,
así que no se comparte entre corridas.

    hN(s) = Σ_b min_z man(b, z)                      (ecuación 6)
    hM(s) = min_σ Σ_b man(b, σ(b)), σ biyectiva      (ecuación 7)
    hE(s) = min_σ Σ_b distE(b, σ(b))                  (ecuación 8)

Cadena: hN ≤ hM ≤ hE ≤ h*. Si ninguna asignación de hE es finita, hE = ∞ y
el esqueleto de búsqueda descarta el estado.
"""

from __future__ import annotations

from itertools import permutations
from typing import Callable

from .distancias import distancias_empuje
from .modelo import Estado, Mapa

Heuristica = Callable[[Estado], float]


def manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def tabla_manhattan(mapa: Mapa) -> tuple[tuple[int, ...], ...]:
    """tabla[i][k] = man(celda i, destino k) para toda celda libre i."""
    destinos = [mapa.celda(z) for z in mapa.destinos]
    return tuple(tuple(manhattan(mapa.celda(i), z) for z in destinos) for i in range(mapa.F))


def _con_memo(calcular: Callable[[tuple[int, ...]], float], nombre: str) -> Heuristica:
    """Envuelve h(cajas) en una función de estado que recuerda cada configuración de cajas."""
    memo: dict[tuple[int, ...], float] = {}

    def h(estado: Estado) -> float:
        cajas = estado.cajas
        valor = memo.get(cajas)
        if valor is None:
            valor = memo[cajas] = calcular(cajas)
        return valor

    h.__name__ = nombre
    h.memo = memo  # para pruebas y diagnóstico
    return h


def crear_hN(mapa: Mapa) -> Heuristica:
    """Línea base: cada caja a su destino más cercano, aunque dos compartan destino."""
    minima = tuple(min(fila) for fila in tabla_manhattan(mapa))
    return _con_memo(lambda cajas: sum(minima[b] for b in cajas), "hN")


def crear_hM(mapa: Mapa) -> Heuristica:
    """Asignación óptima caja-destino con distancia Manhattan, probando las n! biyecciones.

    En los experimentos n ≤ 4 (a lo más 24 asignaciones). Para más cajas convendría
    el método húngaro, O(n³); no se usa (sección 4.2 del PDF).
    """
    return _asignacion_minima(tabla_manhattan(mapa), mapa.n, "hM")


def crear_hE(mapa: Mapa, tabla_distE=None) -> Heuristica:
    """Asignación óptima con distancia de empuje, que respeta paredes.

    tabla_distE permite compartir la precomputación con la poda estática
    (distancias.distancias_empuje). Una caja sin camino a un destino tiene
    distancia ∞, y si toda asignación suma ∞, hE = ∞.
    """
    if tabla_distE is None:
        tabla_distE = distancias_empuje(mapa)
    return _asignacion_minima(tabla_distE, mapa.n, "hE")


def _asignacion_minima(tabla, n: int, nombre: str) -> Heuristica:
    """min_σ Σ_k tabla[b_k][σ(k)] sobre las permutaciones σ de los n destinos.

    Sirve también para hE (paso 7), con tabla = distancias de empuje.
    """
    asignaciones = tuple(permutations(range(n)))

    def calcular(cajas: tuple[int, ...]) -> float:
        filas = [tabla[b] for b in cajas]
        return min(sum(fila[k] for fila, k in zip(filas, sigma)) for sigma in asignaciones)

    return _con_memo(calcular, nombre)


# Nombre -> constructor. La API y los experimentos eligen la heurística por nombre.
HEURISTICAS: dict[str, Callable[[Mapa], Heuristica]] = {
    "hN": crear_hN,
    "hM": crear_hM,
    "hE": crear_hE,
}
