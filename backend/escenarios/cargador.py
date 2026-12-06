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


DATOS = Path(__file__).parent / "datos"
NIVELES = ("facil", "medio", "dificil")
DEMO = "demo"  # mapas para la presentación; no entran en los experimentos

# Catálogo de los 15 mapas de los experimentos: nombre de archivo -> origen.
# El número es el orden de dificultad dentro del nivel (nodos expandidos por BFS,
# de menos a más). Origen: "mano" o la semilla del generador (generador.py).
CATALOGO: dict[str, dict[str, str | int]] = {
    "facil": {
        "1_destinos_cercanos": 103,
        "2_dos_cajas_y_pilar": "mano",
        "3_destinos_apilados": 101,
        "4_dos_filas": 102,
        "5_una_caja_sala_abierta": "mano",
    },
    "medio": {
        "1_tres_cajas_juntas": 201,
        "2_vuelta_al_bloque": "mano",
        "3_destinos_en_esquinas": 203,
        "4_una_ya_en_destino": 202,
        "5_tres_destinos_separados": "mano",
    },
    "dificil": {
        "1_dos_ya_en_destino": 302,
        "2_inicio_sobre_destino": 303,
        "3_tres_cajas": "mano",
        "4_fila_de_destinos": 301,
        "5_cuatro_cajas_en_espejo": "mano",
    },
}


def nombre_generado(nivel: str, semilla: int) -> str:
    """Nombre del archivo que guarda el mapa generado con esa semilla."""
    for nombre, origen in CATALOGO[nivel].items():
        if origen == semilla:
            return nombre
    raise KeyError(f"La semilla {semilla} no está en el catálogo de {nivel}.")


def origen(nivel: str, nombre: str) -> str | int | None:
    """'mano', la semilla, o None (mapas de demostración)."""
    return CATALOGO.get(nivel, {}).get(nombre)


def listar_escenarios(directorio: Path = DATOS) -> dict[str, list[Path]]:
    """Archivos .txt de cada nivel de los experimentos, ordenados por nombre (= dificultad)."""
    return {nivel: sorted((directorio / nivel).glob("*.txt")) for nivel in NIVELES}


def listar_demos(directorio: Path = DATOS) -> list[Path]:
    """Mapas de demostración (por ejemplo, uno sin solución). No entran en los experimentos."""
    return sorted((directorio / DEMO).glob("*.txt"))


def a_texto(mapa: Mapa, estado: Estado) -> str:
    """Inverso de cargar_texto: dibuja el estado con los símbolos estándar."""
    p = mapa.celda(estado.montacargas)
    cajas = {mapa.celda(b) for b in estado.cajas}
    destinos = {mapa.celda(z) for z in mapa.destinos}
    renglones = []
    for f in range(mapa.filas):
        r = []
        for c in range(mapa.columnas):
            x = (f, c)
            if mapa.es_pared(x):
                r.append(PARED)
            elif x == p:
                r.append("+" if x in destinos else "@")
            elif x in cajas:
                r.append("*" if x in destinos else "$")
            elif x in destinos:
                r.append(".")
            else:
                r.append(" ")
        renglones.append("".join(r))
    return "\n".join(renglones) + "\n"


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
