"""Lectura de escenarios en el formato de texto estándar de Sokoban.

    #  pared            $  caja             .  destino
    @  montacargas      *  caja en destino  +  montacargas en destino
    espacio, - o _      celda libre

L son las celdas alcanzables desde el montacargas sin cruzar paredes. Así, los
espacios fuera del muro exterior no cuentan como celdas libres.
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import NamedTuple

from backend.nucleo.modelo import DIRECCIONES, Celda, Estado, Mapa, crear_estado

PARED = "#"
SUELO = {" ", "-", "_"}
CAJA = {"$", "*"}
DESTINO = {".", "*", "+"}
MONTACARGAS = {"@", "+"}
VALIDOS = {PARED} | SUELO | CAJA | DESTINO | MONTACARGAS


class Escenario(NamedTuple):
    nombre: str
    mapa: Mapa
    inicial: Estado


def cargar_texto(texto: str, nombre: str = "") -> Escenario:
    lineas = [l.rstrip("\n\r") for l in texto.splitlines()]
    lineas = [l for l in lineas if l.strip()]  # quita renglones vacíos
    if not lineas:
        raise ValueError("El escenario está vacío.")

    filas = len(lineas)
    columnas = max(len(l) for l in lineas)
    no_pared: set[Celda] = set()
    cajas: list[Celda] = []
    destinos: list[Celda] = []
    montacargas: list[Celda] = []

    for f, linea in enumerate(lineas):
        for c, ch in enumerate(linea):
            if ch not in VALIDOS:
                raise ValueError(f"Símbolo no válido {ch!r} en la fila {f}, columna {c}.")
            if ch == PARED:
                continue
            no_pared.add((f, c))
            if ch in CAJA:
                cajas.append((f, c))
            if ch in DESTINO:
                destinos.append((f, c))
            if ch in MONTACARGAS:
                montacargas.append((f, c))

    if len(montacargas) != 1:
        raise ValueError(f"Debe haber exactamente un montacargas; hay {len(montacargas)}.")
    if len(cajas) != len(destinos):
        raise ValueError(f"Hay {len(cajas)} cajas y {len(destinos)} destinos.")
    if not cajas:
        raise ValueError("El escenario no tiene cajas.")

    libres = _alcanzables(montacargas[0], no_pared)
    for b in cajas:
        if b not in libres:
            raise ValueError(f"La caja {b} está fuera del área del montacargas.")
    for z in destinos:
        if z not in libres:
            raise ValueError(f"El destino {z} está fuera del área del montacargas.")

    mapa = Mapa(filas, columnas, libres, destinos)
    return Escenario(nombre, mapa, crear_estado(mapa, montacargas[0], cajas))


def cargar_archivo(ruta: str | Path) -> Escenario:
    ruta = Path(ruta)
    return cargar_texto(ruta.read_text(encoding="utf-8"), ruta.stem)


def _alcanzables(inicio: Celda, no_pared: set[Celda]) -> set[Celda]:
    """Celdas a las que se llega desde inicio sin cruzar paredes (las cajas no bloquean)."""
    vistos = {inicio}
    cola = deque([inicio])
    while cola:
        f, c = cola.popleft()
        for _, df, dc in DIRECCIONES:
            v = (f + df, c + dc)
            if v in no_pared and v not in vistos:
                vistos.add(v)
                cola.append(v)
    return vistos
