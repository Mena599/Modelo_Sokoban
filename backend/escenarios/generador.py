"""Generador reproducible de escenarios por tirones inversos (Fase 1, sección 7).

Se parte de la meta (cada caja en su destino) y se aplican hasta K tirones al
azar: el montacargas, parado junto a una caja, da un paso hacia atrás y la
arrastra. Un tirón es un empuje al revés, así que el escenario resultante tiene
solución por construcción.

K es un máximo (decisión del equipo): si ya no hay ningún tirón posible, se
detiene. En un interior de 3 × 3 cada tirón acerca la caja al centro, y desde
ahí no se puede jalar, así que aplicar exactamente K = 4 es imposible.

Se descarta el intento, y se prueba otro con el mismo generador aleatorio, si:
- las celdas libres del interior quedan desconectadas,
- la solución óptima de BFS tiene menos empujes que el mínimo del nivel.

Uso: python -m backend.escenarios.generador   (reescribe los 9 mapas generados)

El nombre de archivo de cada semilla está en cargador.CATALOGO.
"""

from __future__ import annotations

import random
from collections import deque
from typing import NamedTuple

from backend.nucleo.busqueda import SOLUCION, bfs
from backend.nucleo.modelo import DIRECCIONES, Celda

from .cargador import DATOS, Escenario, a_texto, cargar_texto, nombre_generado


class Nivel(NamedTuple):
    nombre: str
    tamano: int                 # tablero tamano × tamano, con borde de pared
    cajas: tuple[int, int]      # rango cerrado
    paredes: tuple[int, int]    # paredes internas, rango cerrado
    tirones: int                # K
    min_empujes: int
    semillas: tuple[int, ...]


# Tabla 5 del PDF y mínimo de empujes de la sección 7.
NIVELES: dict[str, Nivel] = {
    "facil": Nivel("facil", 5, (1, 2), (0, 1), 4, 2, (101, 102, 103)),
    "medio": Nivel("medio", 6, (2, 3), (2, 4), 8, 4, (201, 202, 203)),
    "dificil": Nivel("dificil", 7, (3, 4), (4, 8), 12, 6, (301, 302, 303)),
}

MAX_INTENTOS = 1000


class Generado(NamedTuple):
    texto: str
    escenario: Escenario
    intentos: int
    empujes: int      # de la solución óptima de BFS
    movimientos: int  # costo de la solución óptima de BFS


def generar(nivel: Nivel, semilla: int) -> Generado:
    rng = random.Random(semilla)
    for intento in range(1, MAX_INTENTOS + 1):
        texto = _intento(nivel, rng)
        if texto is None:
            continue
        esc = cargar_texto(texto, nombre_generado(nivel.nombre, semilla))
        r = bfs(esc.mapa, esc.inicial, limite_tiempo_s=None, limite_estados=None)
        assert r.resultado == SOLUCION, "un escenario generado por tirones siempre tiene solución"
        if r.empujes >= nivel.min_empujes:
            return Generado(texto, esc, intento, r.empujes, r.costo)
    raise RuntimeError(f"No se generó un escenario válido para {nivel.nombre} con semilla {semilla}.")


def _intento(nivel: Nivel, rng: random.Random) -> str | None:
    t = nivel.tamano
    interior = [(f, c) for f in range(1, t - 1) for c in range(1, t - 1)]
    n = rng.randint(*nivel.cajas)
    w = rng.randint(*nivel.paredes)

    paredes = set(rng.sample(interior, w))
    libres = [x for x in interior if x not in paredes]
    if len(libres) < n + 2 or not _conectado(set(libres)):
        return None
    conjunto_libres = set(libres)

    destinos = rng.sample(libres, n)
    cajas = set(destinos)
    montacargas = rng.choice([x for x in libres if x not in cajas])

    for _ in range(nivel.tirones):
        opciones = _tirones_posibles(conjunto_libres, cajas, montacargas)
        if not opciones:
            break  # K es un máximo: en tableros chicos las cajas se atoran antes
        caja, (df, dc) = rng.choice(opciones)
        nueva = (caja[0] + df, caja[1] + dc)
        cajas.remove(caja)
        cajas.add(nueva)
        montacargas = (nueva[0] + df, nueva[1] + dc)

    return _dibujar(t, paredes, cajas, set(destinos), montacargas)


def _tirones_posibles(libres: set[Celda], cajas: set[Celda], montacargas: Celda) -> list[tuple[Celda, tuple[int, int]]]:
    """Tirones (caja, dirección): el montacargas llega a caja + d y retrocede a caja + 2d."""
    alcanzables = _alcanzables(montacargas, libres - cajas)
    opciones = []
    for caja in sorted(cajas):
        for _, df, dc in DIRECCIONES:
            junto = (caja[0] + df, caja[1] + dc)
            atras = (caja[0] + 2 * df, caja[1] + 2 * dc)
            if junto in alcanzables and atras in libres and atras not in cajas:
                opciones.append((caja, (df, dc)))
    return opciones


def _alcanzables(inicio: Celda, libres: set[Celda]) -> set[Celda]:
    vistos = {inicio}
    cola = deque([inicio])
    while cola:
        f, c = cola.popleft()
        for _, df, dc in DIRECCIONES:
            v = (f + df, c + dc)
            if v in libres and v not in vistos:
                vistos.add(v)
                cola.append(v)
    return vistos


def _conectado(libres: set[Celda]) -> bool:
    return len(_alcanzables(next(iter(sorted(libres))), libres)) == len(libres)


def _dibujar(t: int, paredes: set[Celda], cajas: set[Celda], destinos: set[Celda], montacargas: Celda) -> str:
    renglones = []
    for f in range(t):
        r = []
        for c in range(t):
            x = (f, c)
            if f in (0, t - 1) or c in (0, t - 1) or x in paredes:
                r.append("#")
            elif x == montacargas:
                r.append("+" if x in destinos else "@")
            elif x in cajas:
                r.append("*" if x in destinos else "$")
            elif x in destinos:
                r.append(".")
            else:
                r.append(" ")
        renglones.append("".join(r))
    return "\n".join(renglones) + "\n"


def escribir_todos() -> None:
    for nivel in NIVELES.values():
        for semilla in nivel.semillas:
            g = generar(nivel, semilla)
            ruta = DATOS / nivel.nombre / f"{nombre_generado(nivel.nombre, semilla)}.txt"
            ruta.write_text(g.texto, encoding="utf-8", newline="\n")
            print(f"{ruta.relative_to(DATOS)}: {g.escenario.mapa.n} cajas, "
                  f"{g.movimientos} movimientos, {g.empujes} empujes, {g.intentos} intentos")
            print(g.texto)


if __name__ == "__main__":
    escribir_todos()
