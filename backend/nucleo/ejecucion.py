"""Configuraciones de la Tabla 3 y las dos corridas de cada ejecución (sección 6).

- Corrida de medición: sin registro. Produce las métricas. Su tiempo incluye la
  preparación por mapa (tabla distE, heurística y podas), para que la
  configuración que más precomputa no salga favorecida.
- Corrida de visualización: con registro, compactado en pasos para la interfaz.
  Sus tiempos no se reportan.

Como los algoritmos son deterministas, las dos corridas exploran exactamente
los mismos estados; una prueba lo verifica.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import NamedTuple

from .busqueda import ALGORITMOS, CON_HEURISTICA, DESCARTAR, EXPANDIR, FRONTERA, Resultado, buscar
from .codificacion import decodificar
from .distancias import distancias_empuje
from .heuristicas import HEURISTICAS, crear_hE
from .metricas import Cronometro
from .modelo import DIRECCIONES, Celda, Estado, Mapa, Sucesor
from .poda import crear_podas
from .traza import construir_traza, indices_elegidos

# Límites (sección 7 del PDF; provisionales hasta la corrida piloto).
LIMITE_TIEMPO_MEDICION_S = 30.0
LIMITE_TIEMPO_VISUALIZACION_S = 10.0
LIMITE_ESTADOS = 300_000
MAX_PASOS = 2_000  # pasos de animación que se envían a la interfaz


@dataclass(frozen=True)
class Configuracion:
    clave: str
    etiqueta: str
    algoritmo: str                # "bfs", "astar" o "dfs" (busqueda.ALGORITMOS)
    heuristica: str | None = None
    esquina: bool = False
    estatica: bool = False
    medida: bool = True           # False: referencia, no entra en los experimentos


NOMBRES = {"bfs": "BFS", "astar": "A*", "dfs": "DFS"}

# Tabla 3 del PDF: las configuraciones que se miden.
CONFIGURACIONES: dict[str, Configuracion] = {
    c.clave: c
    for c in (
        Configuracion("bfs", "BFS", "bfs"),
        Configuracion("astar_hN", "A* + hN", "astar", "hN"),
        Configuracion("astar_hM_esq", "A* + hM + esquinas", "astar", "hM", esquina=True),
        Configuracion("astar_hE_esq_est", "A* + hE + esquinas + estática", "astar", "hE", esquina=True, estatica=True),
    )
}

# Algoritmo de referencia para la interfaz (no se mide): DFS de la Tabla 3.
REFERENCIA: dict[str, Configuracion] = {
    c.clave: c
    for c in (
        Configuracion("dfs", "DFS", "dfs", medida=False),
    )
}


def configuracion_personalizada(algoritmo: str, heuristica: str | None = None,
                                esquina: bool = False, estatica: bool = False) -> Configuracion:
    """Cualquier combinación de algoritmo, heurística y podas (cada poda es un interruptor)."""
    if algoritmo not in ALGORITMOS:
        raise ValueError(f"Algoritmo desconocido: {algoritmo}")
    if heuristica is not None and heuristica not in HEURISTICAS:
        raise ValueError(f"Heurística desconocida: {heuristica}")
    if (algoritmo in CON_HEURISTICA) != (heuristica is not None):
        raise ValueError(f"{algoritmo} {'necesita' if algoritmo in CON_HEURISTICA else 'no usa'} heurística.")
    partes = [NOMBRES[algoritmo]] + ([heuristica] if heuristica else [])
    partes += (["esquinas"] if esquina else []) + (["estática"] if estatica else [])
    clave = "_".join([algoritmo] + ([heuristica] if heuristica else [])
                     + (["esq"] if esquina else []) + (["est"] if estatica else []))
    medida = any(c == (algoritmo, heuristica, esquina, estatica)
                 for c in ((x.algoritmo, x.heuristica, x.esquina, x.estatica) for x in CONFIGURACIONES.values()))
    return Configuracion(clave, " + ".join(partes), algoritmo, heuristica, esquina, estatica, medida)


def preparar(config: Configuracion, mapa: Mapa):
    """Precomputación por mapa: (heurística o None, lista de podas)."""
    tabla = None
    if config.estatica or config.heuristica == "hE":
        tabla = distancias_empuje(mapa)  # una sola vez, compartida por hE y la poda estática
    if config.heuristica is None:
        h = None
    elif config.heuristica == "hE":
        h = crear_hE(mapa, tabla)
    else:
        h = HEURISTICAS[config.heuristica](mapa)
    podas = crear_podas(mapa, esquina=config.esquina, estatica=config.estatica, tabla_distE=tabla)
    return h, podas


def ejecutar(config: Configuracion, mapa: Mapa, inicial: Estado,
             limite_tiempo_s: float | None = LIMITE_TIEMPO_MEDICION_S,
             limite_estados: int | None = LIMITE_ESTADOS,
             registro: list | None = None) -> Resultado:
    with Cronometro() as c:
        h, podas = preparar(config, mapa)
    r = buscar(mapa, inicial, heuristica=h, podas=podas, algoritmo=config.algoritmo,
               limite_tiempo_s=limite_tiempo_s, limite_estados=limite_estados, registro=registro)
    r.tiempo_preparacion_ms = c.ms
    return r


def corrida_medicion(config: Configuracion, mapa: Mapa, inicial: Estado, **limites) -> Resultado:
    return ejecutar(config, mapa, inicial, registro=None, **limites)


# --- Visualización ------------------------------------------------------------------

class Paso(NamedTuple):
    """Una expansión, lista para dibujarse."""
    expandidos: int              # revisados hasta este paso, incluido
    montacargas: Celda           # estado que se expande
    cajas: tuple[Celda, ...]
    frontera: int                # por revisar, después de agregar los sucesores
    nuevos: int                  # sucesores que entraron a la frontera en este paso
    descartados_paso: int        # sucesores descartados por poda o h = ∞ en este paso
    descartados: int             # descartados acumulados


@dataclass
class Visualizacion:
    resultado: str
    pasos: list[Paso]
    k: int                       # se guarda uno de cada k pasos
    total_pasos: int             # expansiones de la corrida
    camino: list[dict] = field(default_factory=list)
    traza: dict = field(default_factory=dict)   # tabla de traza (traza.py), solo presentación

    @property
    def recortado(self) -> bool:
        return self.k > 1


def compactar_registro(registro: list, mapa: Mapa, max_pasos: int = MAX_PASOS) -> tuple[list[Paso], int, int]:
    """Agrupa los eventos por expansión y guarda uno de cada k pasos (más el último).

    Devuelve (pasos, k, total de pasos). Los contadores son acumulados, así que
    siguen siendo exactos aunque se recorte.
    """
    F, n = mapa.F, mapa.n
    crudos = []  # [codigo, frontera_al_sacar, nuevos, descartados_paso, descartados_acum]
    descartados = 0
    for tipo, codigo, extra in registro:
        if tipo == EXPANDIR:
            crudos.append([codigo, extra, 0, 0, descartados])
        elif tipo == FRONTERA:
            if crudos:
                crudos[-1][2] += 1
        elif tipo == DESCARTAR:
            descartados += 1
            if crudos:
                crudos[-1][3] += 1
                crudos[-1][4] = descartados

    total = len(crudos)
    elegidos, k = indices_elegidos(total, max_pasos)

    pasos = []
    for i in elegidos:
        codigo, frontera, nuevos, desc_paso, desc_acum = crudos[i]
        s = decodificar(codigo, F, n)
        pasos.append(Paso(i + 1, mapa.celda(s.montacargas), tuple(mapa.celda(b) for b in s.cajas),
                          frontera + nuevos, nuevos, desc_paso, desc_acum))
    return pasos, k, total


def camino_a_lista(mapa: Mapa, camino: list[Sucesor] | None) -> list[dict]:
    """Solución paso a paso para la interfaz: dirección, si empuja y el estado resultante."""
    if not camino:
        return []
    return [
        {
            "direccion": DIRECCIONES[s.direccion][0],
            "empuje": s.empuje,
            "montacargas": mapa.celda(s.estado.montacargas),
            "cajas": [mapa.celda(b) for b in s.estado.cajas],
        }
        for s in camino
    ]


def corrida_visualizacion(config: Configuracion, mapa: Mapa, inicial: Estado,
                          limite_tiempo_s: float | None = LIMITE_TIEMPO_VISUALIZACION_S,
                          limite_estados: int | None = LIMITE_ESTADOS,
                          max_pasos: int = MAX_PASOS) -> Visualizacion:
    registro: list = []
    r = ejecutar(config, mapa, inicial, limite_tiempo_s, limite_estados, registro)
    pasos, k, total = compactar_registro(registro, mapa, max_pasos)
    camino = camino_a_lista(mapa, r.camino)
    traza = construir_traza(registro, mapa, config.algoritmo, camino, r.resultado, max_pasos)
    return Visualizacion(r.resultado, pasos, k, total, camino, traza)
