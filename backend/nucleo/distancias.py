"""Distancia de empuje por mapa (Fase 1, secciones 3 y 4.3).

distE(x, z) es el mínimo de empujes para llevar una caja sola de x a z en un
grafo relajado: la caja pasa de x a x + d si x − d ∈ L (lugar para el
montacargas) y x + d ∈ L. No se consideran otras cajas ni si el montacargas
puede llegar a x − d.

Se calcula una vez por mapa con una búsqueda hacia atrás desde cada destino,
"jalando" la caja: desde y, la caja pudo venir de x = y − d si x ∈ L y
x − d ∈ L. Este mismo cálculo tiene dos usos:
- regla 2 (muerte estática): una celda sin distancia finita a ningún destino
  es muerta;
- hE (paso 7): asignación mínima con distE en lugar de Manhattan.
"""

from __future__ import annotations

import math
from collections import deque

from .modelo import DIRECCIONES, SIN_CELDA, Mapa

INFINITO = math.inf

# Dirección opuesta de cada índice de DIRECCIONES (arriba<->abajo, izquierda<->derecha).
OPUESTA = (1, 0, 3, 2)


def distancias_empuje(mapa: Mapa) -> tuple[tuple[float, ...], ...]:
    """tabla[i][k] = distE(celda i, destino k); INFINITO si no hay camino."""
    columnas = [_jalar_desde(mapa, z) for z in mapa.destinos]
    return tuple(tuple(col[i] for col in columnas) for i in range(mapa.F))


def _jalar_desde(mapa: Mapa, destino: int) -> list[float]:
    """BFS hacia atrás desde un destino: dist[x] = empujes para llevar una caja de x al destino."""
    dist = [INFINITO] * mapa.F
    dist[destino] = 0
    cola = deque([destino])
    vecino = mapa.vecino
    while cola:
        y = cola.popleft()
        for d in range(len(DIRECCIONES)):
            atras = OPUESTA[d]
            x = vecino[y][atras]                      # la caja venía de x = y − d
            if x == SIN_CELDA or dist[x] != INFINITO:
                continue
            if vecino[x][atras] == SIN_CELDA:          # el montacargas necesita x − d ∈ L
                continue
            dist[x] = dist[y] + 1
            cola.append(x)
    return dist


def celdas_muertas(tabla: tuple[tuple[float, ...], ...]) -> frozenset[int]:
    """Celdas desde las que una caja no llega a ningún destino (regla 2)."""
    return frozenset(i for i, fila in enumerate(tabla) if all(v == INFINITO for v in fila))
