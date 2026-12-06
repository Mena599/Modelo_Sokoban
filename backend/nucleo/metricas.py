"""Métricas (Fase 1, sección 6): cronómetro, estadísticas y conversión a JSON.

El tiempo de búsqueda se mide aquí, en Python. El tiempo de animación lo mide
el navegador y nunca se suma a este.
"""

from __future__ import annotations

import statistics
from time import perf_counter
from typing import Iterable

from .busqueda import Resultado


class Cronometro:
    """Reloj monotónico en milisegundos: with Cronometro() as c: ...; c.ms"""

    def __enter__(self) -> "Cronometro":
        self._inicio = perf_counter()
        self.ms = 0.0
        return self

    def __exit__(self, *exc) -> None:
        self.ms = (perf_counter() - self._inicio) * 1000


def promedio_y_desviacion(valores: Iterable[float]) -> tuple[float, float]:
    """Promedio y desviación estándar muestral (n − 1). Con un solo valor la desviación es 0."""
    datos = list(valores)
    if not datos:
        raise ValueError("No hay valores.")
    if len(datos) == 1:
        return float(datos[0]), 0.0
    return statistics.fmean(datos), statistics.stdev(datos)


def reduccion(valor: float, base: float) -> float | None:
    """Fracción ahorrada frente a la base: 1 − valor / base (0.9 = 90 % menos). None si base = 0."""
    if base == 0:
        return None
    return 1 - valor / base


def resultado_a_dict(r: Resultado) -> dict:
    """Métricas de una corrida de medición, listas para JSON (sin el camino)."""
    return {
        "resultado": r.resultado,
        "costo": r.costo,
        "empujes": r.empujes,
        "expandidos": r.expandidos,
        "generados": r.generados,
        "memoria_max": r.memoria_max,
        "penetrancia": r.penetrancia,
        "ramificacion_efectiva": r.ramificacion_efectiva,
        "ramificacion_promedio": r.ramificacion_promedio,
        "descartados": dict(r.descartados),
        "tiempo_busqueda_ms": r.tiempo_total_ms,
        "tiempo_preparacion_ms": r.tiempo_preparacion_ms,
    }
