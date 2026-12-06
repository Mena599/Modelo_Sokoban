"""Espacio alcanzable completo de un escenario, con h* exacto. Lo usan varias pruebas."""

from collections import deque
from functools import lru_cache

from backend.escenarios.cargador import cargar_archivo, listar_escenarios
from backend.nucleo.modelo import es_meta, sucesores

TODOS = [ruta for rutas in listar_escenarios().values() for ruta in rutas]
IDS = [f"{r.parent.name}/{r.stem}" for r in TODOS]


@lru_cache(maxsize=None)
def espacio(ruta):
    """(escenario, aristas s -> [sucesores], h* de cada estado con solución).

    Los estados sin solución no aparecen en h*.
    """
    esc = cargar_archivo(ruta)
    m = esc.mapa
    aristas = {esc.inicial: None}
    cola = deque([esc.inicial])
    while cola:
        s = cola.popleft()
        hijos = list(sucesores(m, s))
        aristas[s] = hijos
        for suc in hijos:
            if suc.estado not in aristas:
                aristas[suc.estado] = None
                cola.append(suc.estado)

    inversas = {s: [] for s in aristas}
    for s, hijos in aristas.items():
        for suc in hijos:
            inversas[suc.estado].append(s)
    h_estrella = {}
    cola = deque()
    for s in aristas:
        if es_meta(m, s):
            h_estrella[s] = 0
            cola.append(s)
    while cola:
        t = cola.popleft()
        for s in inversas[t]:
            if s not in h_estrella:
                h_estrella[s] = h_estrella[t] + 1
                cola.append(s)
    return esc, aristas, h_estrella
