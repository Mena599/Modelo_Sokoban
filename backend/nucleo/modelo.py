"""Modelo del problema (Fase 1, sección 2).

Un estado es s = (p, B): p es la celda del montacargas y B el conjunto de cajas.
Las celdas libres L se numeran 0 .. F-1 (en orden de fila y columna), así que un
estado se guarda como un índice y una tupla ordenada de índices. Todo lo que no
está en L es pared (M).

Acciones, para una dirección d con q = p + d y r = q + d:
    Caminar: q ∈ L y q ∉ B          ->  (q, B)
    Empujar: q ∈ B, r ∈ L y r ∉ B   ->  (q, (B \\ {q}) ∪ {r})
Costo 1 por acción.
"""

from __future__ import annotations

from typing import Iterable, NamedTuple

Celda = tuple[int, int]  # (fila, columna)

# Orden fijo de las direcciones: hace deterministas a los algoritmos.
DIRECCIONES: tuple[tuple[str, int, int], ...] = (
    ("arriba", -1, 0),
    ("abajo", 1, 0),
    ("izquierda", 0, -1),
    ("derecha", 0, 1),
)
SIN_CELDA = -1


class Estado(NamedTuple):
    montacargas: int        # índice de p en L
    cajas: tuple[int, ...]  # índices de B en L, ordenados


class Sucesor(NamedTuple):
    direccion: int   # índice en DIRECCIONES
    estado: Estado
    empuje: bool
    caja_desde: int  # q si es empuje, SIN_CELDA si es caminar
    caja_hasta: int  # r si es empuje, SIN_CELDA si es caminar


class Mapa:
    """Parte fija de un escenario: celdas libres L, paredes M y destinos D."""

    def __init__(self, filas: int, columnas: int, libres: Iterable[Celda], destinos: Iterable[Celda]):
        self.filas = filas
        self.columnas = columnas
        self.celdas: tuple[Celda, ...] = tuple(sorted(set(libres)))
        self.indice: dict[Celda, int] = {c: i for i, c in enumerate(self.celdas)}
        self.F = len(self.celdas)

        destinos = list(destinos)
        if len(set(destinos)) != len(destinos):
            raise ValueError("Hay destinos repetidos.")
        for z in destinos:
            if z not in self.indice:
                raise ValueError(f"El destino {z} no está en una celda libre.")
        if not destinos:
            raise ValueError("El mapa no tiene destinos.")
        self.destinos: tuple[int, ...] = tuple(sorted(self.indice[z] for z in destinos))
        self.conjunto_destinos = frozenset(self.destinos)
        self.n = len(self.destinos)

        # vecino[i][d]: índice de la celda vecina en la dirección d, o SIN_CELDA si es pared.
        self.vecino: tuple[tuple[int, ...], ...] = tuple(
            tuple(self.indice.get((f + df, c + dc), SIN_CELDA) for _, df, dc in DIRECCIONES)
            for f, c in self.celdas
        )

    def es_pared(self, celda: Celda) -> bool:
        return celda not in self.indice

    def celda(self, i: int) -> Celda:
        return self.celdas[i]


def crear_estado(mapa: Mapa, montacargas: Celda, cajas: Iterable[Celda]) -> Estado:
    """Construye un estado a partir de coordenadas y verifica las restricciones."""
    if montacargas not in mapa.indice:
        raise ValueError(f"El montacargas {montacargas} está en una pared.")
    indices = []
    for b in cajas:
        if b not in mapa.indice:
            raise ValueError(f"La caja {b} está en una pared.")
        indices.append(mapa.indice[b])
    estado = Estado(mapa.indice[montacargas], tuple(sorted(indices)))
    validar_estado(mapa, estado)
    return estado


def validar_estado(mapa: Mapa, estado: Estado) -> None:
    """Restricciones de la Tabla 1 sobre un estado: p ∈ L, B ⊆ L, |B| = n, p ∉ B."""
    p, cajas = estado
    if not 0 <= p < mapa.F:
        raise ValueError("El montacargas no está en una celda libre.")
    if any(not 0 <= b < mapa.F for b in cajas):
        raise ValueError("Hay una caja fuera de las celdas libres.")
    if len(set(cajas)) != len(cajas):
        raise ValueError("Hay dos cajas en la misma celda.")
    if len(cajas) != mapa.n:
        raise ValueError(f"Hay {len(cajas)} cajas y {mapa.n} destinos.")
    if list(cajas) != sorted(cajas):
        raise ValueError("Las cajas deben estar ordenadas.")
    if p in cajas:
        raise ValueError("El montacargas está encima de una caja.")


def es_meta(mapa: Mapa, estado: Estado) -> bool:
    """G: B = D. La posición del montacargas no importa."""
    return estado.cajas == mapa.destinos


def mover(mapa: Mapa, estado: Estado, direccion: int) -> Sucesor | None:
    """Aplica la función de transición T en una dirección. None si la acción no es válida."""
    p, cajas = estado
    q = mapa.vecino[p][direccion]
    if q == SIN_CELDA:
        return None
    if q not in cajas:
        return Sucesor(direccion, Estado(q, cajas), False, SIN_CELDA, SIN_CELDA)
    r = mapa.vecino[q][direccion]
    if r == SIN_CELDA or r in cajas:
        return None
    nuevas = tuple(sorted(r if b == q else b for b in cajas))
    return Sucesor(direccion, Estado(q, nuevas), True, q, r)


def sucesores(mapa: Mapa, estado: Estado) -> list[Sucesor]:
    """Todos los sucesores válidos, en el orden fijo de DIRECCIONES."""
    resultado = []
    for d in range(len(DIRECCIONES)):
        s = mover(mapa, estado, d)
        if s is not None:
            resultado.append(s)
    return resultado
