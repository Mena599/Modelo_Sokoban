"""Tabla de traza para la interfaz, como la de clase:
Paso | Nodo actual | Lista abierta | Lista cerrada | Ruta final y costo.

Solo es presentación: se construye a partir del registro de la corrida de
visualización y no toca la corrida de medición ni sus métricas.

- Cada fila es una expansión. El nodo actual es el estado expandido, con su g, h y f.
- Lista abierta: la frontera después de agregar los sucesores del paso, sin
  entradas obsoletas (A* usa borrado perezoso: un estado reabierto con menor g
  deja una entrada vieja en el montículo, y un estado cerrado puede seguir ahí).
  Se muestran los primeros MAX_ABIERTA en el orden en que saldrían: por (f, h,
  llegada) en A*, por llegada en BFS (cola) y al revés en DFS (pila).
- Lista cerrada: los nodos expandidos en los pasos anteriores (total y los últimos).
- Descartados: los sucesores que el paso eliminó y la regla (esquina, estática
  o h = ∞, en ese orden fijo), más el acumulado. Si el estado inicial se descarta
  (h = ∞), no hay filas y final["inicial_descartado"] dice la regla.
- La última parte (final) trae el camino como flechas y el costo total.
- Si el registro se recorta, las filas son las mismas que los pasos animados
  (uno de cada k), pero la lista abierta y la cerrada siguen siendo exactas.
"""

from __future__ import annotations

import heapq
import math
from itertools import islice

from .busqueda import DESCARTAR, EXPANDIR, FRONTERA
from .codificacion import decodificar
from .modelo import Mapa

MAX_ABIERTA = 10   # nodos de la lista abierta que se muestran por fila
MAX_CERRADA = 5    # últimos nodos de la lista cerrada que se muestran por fila
MAX_DESCARTADOS = 5  # descartados que se muestran por fila

FLECHAS = {"arriba": "↑", "abajo": "↓", "izquierda": "←", "derecha": "→"}
FLECHAS_EMPUJE = {"arriba": "⇑", "abajo": "⇓", "izquierda": "⇐", "derecha": "⇒"}


def indices_elegidos(total: int, max_pasos: int) -> tuple[list[int], int]:
    """Índices de los pasos que se guardan (uno de cada k, más el último) y k."""
    k = max(1, math.ceil(total / max_pasos))
    elegidos = list(range(0, total, k))
    if total and elegidos[-1] != total - 1:
        elegidos.append(total - 1)
    return elegidos, k


def formato_nodo(mapa: Mapa, codigo: int) -> str:
    """Estado en formato compacto: M(fila,col) B{(fila,col),...}."""
    s = decodificar(codigo, mapa.F, mapa.n)
    f, c = mapa.celda(s.montacargas)
    cajas = ",".join(f"({a},{b})" for a, b in (mapa.celda(x) for x in s.cajas))
    return f"M({f},{c}) B{{{cajas}}}"


def _f(g: int, h) -> float:
    return g + (h if h is not None else 0)


def _nodo(mapa: Mapa, codigo: int, g: int, h) -> dict:
    return {"nodo": formato_nodo(mapa, codigo), "g": g, "h": h, "f": _f(g, h)}


def _primeros_abiertos(abierta: dict, algoritmo: str) -> list:
    """Los primeros MAX_ABIERTA en salir de la frontera: [(código, (g, h, llegada))]."""
    if algoritmo == "astar":
        return heapq.nsmallest(MAX_ABIERTA, abierta.items(),
                               key=lambda kv: (_f(kv[1][0], kv[1][1]), kv[1][1], kv[1][2]))
    if algoritmo == "dfs":
        return list(islice(reversed(abierta.items()), MAX_ABIERTA))
    return list(islice(abierta.items(), MAX_ABIERTA))


def construir_final(camino: list[dict], resultado: str) -> dict:
    """Última fila: camino como flechas (dobles = empuje) y costo, o 'Sin solución'."""
    movimientos = [
        {"direccion": p["direccion"], "empuje": p["empuje"],
         "flecha": (FLECHAS_EMPUJE if p["empuje"] else FLECHAS)[p["direccion"]]}
        for p in camino
    ]
    if movimientos:
        texto = " ".join(m["flecha"] for m in movimientos)
    else:
        texto = "Sin solución" if resultado == "sin_solucion" else "Sin solución (límite alcanzado)"
    return {
        "resultado": resultado,
        "costo": len(movimientos) if movimientos else None,
        "empujes": sum(m["empuje"] for m in movimientos),
        "movimientos": movimientos,
        "texto": texto,
    }


def construir_traza(registro: list, mapa: Mapa, algoritmo: str, camino: list[dict],
                    resultado: str, max_pasos: int) -> dict:
    """Filas de la tabla a partir del registro de eventos de buscar().

    camino es la solución como la da ejecucion.camino_a_lista. Las filas
    corresponden a los mismos pasos que compactar_registro guarda.
    """
    total = sum(1 for e in registro if e[0] == EXPANDIR)
    elegidos, k = indices_elegidos(total, max_pasos)
    quiero = set(elegidos)

    abierta: dict[int, tuple[int, float | None, int]] = {}  # código -> (g, h, llegada)
    cerrados: list[int] = []
    llegada = 0
    descartados_acum = 0
    inicial_descartado = None
    filas: list[dict] = []
    pendiente: dict | None = None  # fila esperando la lista abierta tras sus sucesores
    i = -1

    def completar(fila: dict) -> None:
        primeros = _primeros_abiertos(abierta, algoritmo)
        fila["lista_abierta"] = {
            "total": len(abierta),
            "nodos": [_nodo(mapa, c, g, h) for c, (g, h, _) in primeros],
            "mas": max(0, len(abierta) - len(primeros)),
        }
        d = fila.pop("_descartados")
        fila["descartados"] = {
            "total_paso": len(d),
            "nodos": [{"nodo": formato_nodo(mapa, c), "regla": r} for c, r in d[:MAX_DESCARTADOS]],
            "mas": max(0, len(d) - MAX_DESCARTADOS),
            "acumulado": descartados_acum,
        }
        filas.append(fila)

    for tipo, codigo, extra in registro:
        if tipo == FRONTERA:
            g, h = extra
            abierta.pop(codigo, None)  # A* reabre con menor g: la entrada vieja es obsoleta
            abierta[codigo] = (g, h, llegada)
            llegada += 1
        elif tipo == EXPANDIR:
            if pendiente is not None:
                completar(pendiente)
                pendiente = None
            i += 1
            g, h, _ = abierta.pop(codigo)
            if i in quiero:
                pendiente = {
                    "paso": i + 1,
                    **_nodo(mapa, codigo, g, h),
                    "lista_cerrada": {
                        "total": len(cerrados),
                        "ultimos": [formato_nodo(mapa, c) for c in cerrados[-MAX_CERRADA:]],
                    },
                    "recortado": k > 1,
                    "_descartados": [],
                }
            cerrados.append(codigo)
        elif tipo == DESCARTAR:
            # No cambia ninguna de las dos listas; se anota en el paso que lo descartó.
            descartados_acum += 1
            if i < 0:
                inicial_descartado = extra
            elif pendiente is not None:
                pendiente["_descartados"].append((codigo, extra))
    if pendiente is not None:
        completar(pendiente)

    final = construir_final(camino, resultado)
    final["inicial_descartado"] = inicial_descartado
    return {
        "filas": filas,
        "final": final,
        "k": k,
        "recortado": k > 1,
        "total_pasos": total,
        "max_abierta": MAX_ABIERTA,
        "max_cerrada": MAX_CERRADA,
    }
