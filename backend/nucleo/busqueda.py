"""Esqueleto común de búsqueda (Algoritmo 1 del PDF).

Todos los algoritmos comparten el mismo ciclo y solo cambian la frontera:
- "bfs":   cola FIFO (anchura). Óptimo con costo uniforme. Medido.
- "astar": cola de prioridad por f = g + h, desempate por menor h. Óptimo. Medido.
- "dfs":   pila (profundidad), con visitados. No óptimo. Referencia, no se mide.

Equivalencias con el A* del cuaderno de clase (resources/Greedy_first_Search):
  vecinos / lista_abierta (heapq)  ->  frontera
  visitados (set)                  ->  cerrados (y g para los descubiertos)
  g_costo (dict)                   ->  g
  tupla (f, g, nodo, ruta)         ->  prioridad (f, h); la ruta se reconstruye con padre

Repetidos: A* vuelve a meter un estado si lo encuentra con menor g (puede pasar
antes de cerrarlo). BFS y DFS ignoran todo estado ya descubierto, como
el conjunto de visitados de los cuadernos; en BFS da lo mismo, porque el primer
camino que encuentra a un estado ya es el más corto.

Convenciones (deben coincidir con la Tabla 4 del PDF):
- La prueba de meta se hace al sacar un estado de la frontera, igual en BFS y
  en A*. El estado meta no cuenta como expandido.
- Expandidos: estados sacados de la frontera cuyos sucesores se generaron.
- Generados: todos los sucesores creados, incluidos repetidos y descartados.
- Memoria: máximo de |frontera| + |expandidos|, medido tras cada expansión.
  La frontera puede tener entradas obsoletas de A* (borrado perezoso); cuentan.
- Las podas solo se evalúan tras un empuje, en el orden recibido, y después
  h = ∞. Cada estado descartado se cuenta una sola vez, en la primera regla
  que lo elimina.
- El conjunto de visitados y el de cerrados guardan enteros (codificacion.py).

Registro (solo en la corrida de visualización): tuplas (tipo, código, extra).
- (FRONTERA, código, (g, h)): un estado entra a la frontera; h es None sin heurística.
  Si A* lo reabre con menor g, aparece otra vez con el g nuevo.
- (EXPANDIR, código, tamaño de la frontera justo después de sacarlo).
- (DESCARTAR, código, nombre de la regla).
ejecucion.compactar_registro lo convierte en pasos para la interfaz y traza.py
en la tabla de traza (lista abierta y cerrada por paso).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from time import perf_counter
from typing import Callable, Sequence

from .codificacion import codificar
from .estructuras import ColaFIFO, ColaPrioridad, Pila
from .modelo import Estado, Mapa, Sucesor, es_meta, mover, sucesores

# Resultado de una corrida.
SOLUCION = "solucion"
SIN_SOLUCION = "sin_solucion"
LIMITE_TIEMPO = "limite_tiempo"
LIMITE_MEMORIA = "limite_memoria"

# Tipos de evento del registro (corrida de visualización).
EXPANDIR = "expandir"
FRONTERA = "frontera"
DESCARTAR = "descartar"

H_INFINITA = "h_inf"

# Una poda recibe el sucesor de un empuje y dice si el estado nuevo está muerto.
Poda = tuple[str, Callable[[Sucesor], bool]]
Heuristica = Callable[[Estado], float]

ALGORITMOS = ("bfs", "astar", "dfs")
CON_HEURISTICA = {"astar"}

CADA_CUANTO_RELOJ = 256  # expansiones entre revisiones del límite de tiempo


@dataclass
class Resultado:
    resultado: str
    camino: list[Sucesor] | None
    expandidos: int
    generados: int
    memoria_max: int
    descartados: dict[str, int] = field(default_factory=dict)
    tiempo_ms: float = 0.0              # solo el ciclo de búsqueda
    tiempo_preparacion_ms: float = 0.0  # heurística y podas (lo llena ejecucion.ejecutar)

    @property
    def tiempo_total_ms(self) -> float:
        """Tiempo de búsqueda que se reporta: preparación + ciclo."""
        return self.tiempo_preparacion_ms + self.tiempo_ms

    @property
    def costo(self) -> int | None:
        return None if self.camino is None else len(self.camino)

    @property
    def empujes(self) -> int | None:
        return None if self.camino is None else sum(s.empuje for s in self.camino)

    @property
    def penetrancia(self) -> float | None:
        """P = ℓ / N (Korf y Nilsson). None si no hay solución o no se generó nada."""
        if self.camino is None or self.generados == 0:
            return None
        return len(self.camino) / self.generados

    @property
    def ramificacion_promedio(self) -> float | None:
        """Sucesores generados por nodo expandido (N / expandidos). None si no se expandió nada."""
        if self.expandidos == 0:
            return None
        return self.generados / self.expandidos

    @property
    def ramificacion_efectiva(self) -> float | None:
        """b*: factor de ramificación de un árbol uniforme de profundidad d = costo con N = generados nodos."""
        if self.camino is None:
            return None
        return ramificacion_efectiva(self.generados, len(self.camino))


def ramificacion_efectiva(n: int, d: int, tolerancia: float = 1e-9) -> float | None:
    """Resuelve N + 1 = 1 + b + b² + … + b^d para b (Russell y Norvig), por bisección.

    Vale 1 cuando N = d (cada nodo generado está en la solución); cuanto más
    cerca de 1, más dirigida es la búsqueda. None si d = 0 o N = 0.
    """
    if d <= 0 or n <= 0:
        return None

    def suma(b: float) -> float:
        return float(d + 1) if b == 1 else (b ** (d + 1) - 1) / (b - 1)

    objetivo = n + 1
    bajo, alto = 0.0, max(1.0, float(n))  # suma(0) = 1 < N + 1 y suma(N) ≥ N + 1
    while alto - bajo > tolerancia:
        medio = (bajo + alto) / 2
        if suma(medio) < objetivo:
            bajo = medio
        else:
            alto = medio
    return (bajo + alto) / 2


def buscar(
    mapa: Mapa,
    inicial: Estado,
    heuristica: Heuristica | None = None,
    podas: Sequence[Poda] = (),
    limite_tiempo_s: float | None = 30.0,
    limite_estados: int | None = 300_000,
    registro: list | None = None,
    algoritmo: str | None = None,
) -> Resultado:
    """Búsqueda en el espacio de estados. Con registro=None no se guarda ningún evento.

    algoritmo=None elige "astar" si hay heurística y "bfs" si no.
    """
    if algoritmo is None:
        algoritmo = "astar" if heuristica is not None else "bfs"
    if algoritmo not in ALGORITMOS:
        raise ValueError(f"Algoritmo desconocido: {algoritmo}")
    if (algoritmo in CON_HEURISTICA) != (heuristica is not None):
        raise ValueError(f"{algoritmo} {'necesita' if algoritmo in CON_HEURISTICA else 'no usa'} heurística.")

    t0 = perf_counter()
    F = mapa.F
    con_h = heuristica is not None
    es_astar = algoritmo == "astar"
    es_dfs = algoritmo == "dfs"
    if algoritmo == "bfs":
        frontera = ColaFIFO()
    elif es_dfs:
        frontera = Pila()
    else:
        frontera = ColaPrioridad()

    def prioridad(gt: int, ht: float):
        return (gt + ht, ht)

    descartados = {nombre: 0 for nombre, _ in podas}
    if con_h:
        descartados[H_INFINITA] = 0
    muertos: set[int] = set()        # estados descartados, para no evaluarlos otra vez
    cerrados: set[int] = set()
    g: dict[int, int] = {}
    padre: dict[int, tuple[int, int]] = {}  # código -> (código del padre, dirección)
    expandidos = generados = 0
    memoria_max = 0

    def fin(resultado: str, meta: int | None = None) -> Resultado:
        camino = _reconstruir(mapa, inicial, padre, meta) if meta is not None else None
        return Resultado(resultado, camino, expandidos, generados, max(memoria_max, len(frontera) + len(cerrados)),
                         descartados, (perf_counter() - t0) * 1000)

    c0 = codificar(inicial, F)
    g[c0] = 0
    padre[c0] = (-1, -1)
    if con_h:
        h0 = heuristica(inicial)
        if h0 == math.inf:
            descartados[H_INFINITA] += 1
            if registro is not None:
                registro.append((DESCARTAR, c0, H_INFINITA))
            return fin(SIN_SOLUCION)
        frontera.agregar((c0, inicial), prioridad(0, h0))
    else:
        h0 = None
        frontera.agregar((c0, inicial))
    if registro is not None:
        registro.append((FRONTERA, c0, (0, h0)))

    while frontera:
        c, s = frontera.sacar()
        if c in cerrados:
            continue  # entrada obsoleta (solo pasa en A*, que reabre con menor g)
        if es_meta(mapa, s):
            return fin(SOLUCION, c)

        cerrados.add(c)
        expandidos += 1
        if registro is not None:
            registro.append((EXPANDIR, c, len(frontera)))  # tamaño de la frontera al sacarlo

        gt = g[c] + 1
        hijos = sucesores(mapa, s)
        if es_dfs:
            hijos.reverse()  # en la pila sale primero el último: así se explora arriba, abajo, izq., der.
        for suc in hijos:
            generados += 1
            t = suc.estado
            ct = codificar(t, F)
            if ct in cerrados or ct in muertos:
                continue  # ya expandido o ya descartado
            if es_astar:
                if gt >= g.get(ct, math.inf):
                    continue  # ya en la frontera con un camino igual o mejor
            elif ct in g:
                continue  # ya descubierto (visitados de los cuadernos)

            motivo = None
            if suc.empuje:
                for nombre, es_muerto in podas:
                    if es_muerto(suc):
                        motivo = nombre
                        break
            if motivo is None and con_h:
                ht = heuristica(t)
                if ht == math.inf:
                    motivo = H_INFINITA
            if motivo is not None:
                descartados[motivo] += 1
                muertos.add(ct)
                if registro is not None:
                    registro.append((DESCARTAR, ct, motivo))
                continue

            g[ct] = gt
            padre[ct] = (c, suc.direccion)
            if con_h:
                frontera.agregar((ct, t), prioridad(gt, ht))
            else:
                frontera.agregar((ct, t))
            if registro is not None:
                registro.append((FRONTERA, ct, (gt, ht if con_h else None)))

        memoria = len(frontera) + len(cerrados)
        if memoria > memoria_max:
            memoria_max = memoria
        if limite_estados is not None and memoria > limite_estados:
            return fin(LIMITE_MEMORIA)
        if (limite_tiempo_s is not None and expandidos % CADA_CUANTO_RELOJ == 0
                and perf_counter() - t0 > limite_tiempo_s):
            return fin(LIMITE_TIEMPO)

    return fin(SIN_SOLUCION)


def bfs(mapa: Mapa, inicial: Estado, **opciones) -> Resultado:
    """BFS: el esqueleto sin heurística (cola FIFO)."""
    return buscar(mapa, inicial, heuristica=None, algoritmo="bfs", **opciones)


def dfs(mapa: Mapa, inicial: Estado, **opciones) -> Resultado:
    """DFS con visitados: el esqueleto con una pila. Referencia, no óptimo."""
    return buscar(mapa, inicial, heuristica=None, algoritmo="dfs", **opciones)



def _reconstruir(mapa: Mapa, inicial: Estado, padre: dict[int, tuple[int, int]], meta: int) -> list[Sucesor]:
    direcciones = []
    c = meta
    while padre[c][0] != -1:
        c, d = padre[c]
        direcciones.append(d)
    direcciones.reverse()
    camino = []
    s = inicial
    for d in direcciones:
        suc = mover(mapa, s, d)
        camino.append(suc)
        s = suc.estado
    return camino
