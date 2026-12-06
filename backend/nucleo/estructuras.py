"""Fronteras de búsqueda (Fase 1, sección 8.2).

Las tres tienen la misma interfaz (agregar, sacar, len), así que el esqueleto
de búsqueda no necesita saber cuál usa.
"""

from __future__ import annotations

import heapq
from collections import deque
from typing import Any


class ColaFIFO:
    """Frontera de BFS: sale primero lo que entró primero."""

    __slots__ = ("_datos",)

    def __init__(self) -> None:
        self._datos: deque = deque()

    def agregar(self, item: Any, prioridad: Any = None) -> None:
        self._datos.append(item)

    def sacar(self) -> Any:
        return self._datos.popleft()

    def __len__(self) -> int:
        return len(self._datos)


class Pila:
    """Frontera de DFS: sale primero lo último que entró."""

    __slots__ = ("_datos",)

    def __init__(self) -> None:
        self._datos: list = []

    def agregar(self, item: Any, prioridad: Any = None) -> None:
        self._datos.append(item)

    def sacar(self) -> Any:
        return self._datos.pop()

    def __len__(self) -> int:
        return len(self._datos)


class ColaPrioridad:
    """Frontera de A*: montículo binario, sale la menor prioridad.

    Los empates se resuelven por orden de llegada (contador), así que el
    resultado no depende de comparar los elementos y es determinista.
    """

    __slots__ = ("_monticulo", "_contador")

    def __init__(self) -> None:
        self._monticulo: list = []
        self._contador = 0

    def agregar(self, item: Any, prioridad: Any = None) -> None:
        heapq.heappush(self._monticulo, (prioridad, self._contador, item))
        self._contador += 1

    def sacar(self) -> Any:
        return heapq.heappop(self._monticulo)[2]

    def __len__(self) -> int:
        return len(self._monticulo)
