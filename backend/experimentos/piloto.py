"""Corrida piloto (paso 11): confirma los límites de 30 s y 300 000 estados y estima la carga.

Para cada uno de los 15 mapas:
- Cuenta los estados alcanzables desde el inicial (sin podas). Es el tope real de
  estados distintos que cualquier configuración puede tener en memoria, y se
  compara con la cota |S| ≤ C(F, n) · (F − n) del PDF.
- Corre cada configuración del piloto: una corrida de calentamiento (descartada)
  y REPETICIONES corridas de medición; se guarda la mediana del tiempo. También
  mide una corrida de visualización (límite de 10 s), que es lo que espera la interfaz.

Configuraciones: las 4 de la Tabla 3, las combinaciones de poda que el paso 12
usará para medir el efecto de cada poda, y DFS (referencia, solo para los límites).

Uso:
    python -m backend.experimentos.piloto            # escribe documents/resultados/piloto.csv
    python -m backend.experimentos.piloto --rapido   # solo nivel fácil, sin repeticiones
"""

from __future__ import annotations

import argparse
import csv
import math
import statistics
import sys
from collections import deque
from pathlib import Path

from backend.escenarios.cargador import cargar_archivo, listar_escenarios
from backend.nucleo.codificacion import codificar
from backend.nucleo.ejecucion import (
    CONFIGURACIONES,
    LIMITE_ESTADOS,
    LIMITE_TIEMPO_MEDICION_S,
    LIMITE_TIEMPO_VISUALIZACION_S,
    REFERENCIA,
    Configuracion,
    configuracion_personalizada,
    corrida_medicion,
    corrida_visualizacion,
)
from backend.nucleo.metricas import Cronometro
from backend.nucleo.modelo import Estado, Mapa, sucesores

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "documents" / "resultados" / "piloto.csv"
REPETICIONES = 3          # el piloto solo busca órdenes de magnitud; el paso 12 usa R = 5
REPETICIONES_PASO_12 = 5  # para estimar la carga: 1 calentamiento + 5


def configuraciones_piloto() -> list[Configuracion]:
    """Tabla 3 + cada algoritmo óptimo con las 4 combinaciones de poda + DFS."""
    configs: dict[str, Configuracion] = dict(CONFIGURACIONES)
    for algoritmo, heuristica in (("bfs", None), ("astar", "hN"), ("astar", "hM"), ("astar", "hE")):
        for esquina in (False, True):
            for estatica in (False, True):
                c = configuracion_personalizada(algoritmo, heuristica, esquina, estatica)
                configs.setdefault(c.clave, c)
    configs.update(REFERENCIA)
    return list(configs.values())


def cota_espacio(mapa: Mapa) -> int:
    """Cota de la Fase 1: C(F, n) · (F − n)."""
    return math.comb(mapa.F, mapa.n) * (mapa.F - mapa.n)


def estados_alcanzables(mapa: Mapa, inicial: Estado) -> int:
    """Estados distintos alcanzables desde el inicial, sin podas (BFS completo)."""
    vistos = {codificar(inicial, mapa.F)}
    cola = deque([inicial])
    while cola:
        s = cola.popleft()
        for suc in sucesores(mapa, s):
            c = codificar(suc.estado, mapa.F)
            if c not in vistos:
                vistos.add(c)
                cola.append(suc.estado)
    return len(vistos)


def correr(niveles=None, repeticiones: int = REPETICIONES, configs=None, salida: Path | None = SALIDA,
           mostrar=print) -> list[dict]:
    configs = configs or configuraciones_piloto()
    filas: list[dict] = []
    for nivel, rutas in listar_escenarios().items():
        if niveles and nivel not in niveles:
            continue
        for ruta in rutas:
            esc = cargar_archivo(ruta)
            m, s = esc.mapa, esc.inicial
            alcanzables = estados_alcanzables(m, s)
            cota = cota_espacio(m)
            mostrar(f"{nivel}/{ruta.stem}: F={m.F}, n={m.n}, alcanzables={alcanzables:,} (cota {cota:,})")
            for config in configs:
                corrida_medicion(config, m, s)  # calentamiento, se descarta
                tiempos, r = [], None
                for _ in range(max(1, repeticiones)):
                    r = corrida_medicion(config, m, s)
                    tiempos.append(r.tiempo_total_ms)
                with Cronometro() as cv:
                    vis = corrida_visualizacion(config, m, s)
                tiempo = statistics.median(tiempos)
                filas.append({
                    "nivel": nivel,
                    "escenario": ruta.stem,
                    "configuracion": config.clave,
                    "medida": config.medida,
                    "F": m.F,
                    "cajas": m.n,
                    "cota_espacio": cota,
                    "alcanzables": alcanzables,
                    "resultado": r.resultado,
                    "costo": r.costo,
                    "expandidos": r.expandidos,
                    "generados": r.generados,
                    "memoria_max": r.memoria_max,
                    "tiempo_mediana_ms": round(tiempo, 3),
                    "tiempo_max_ms": round(max(tiempos), 3),
                    "tiempo_visualizacion_ms": round(cv.ms, 3),
                    "resultado_visualizacion": vis.resultado,
                    "pct_limite_tiempo": round(100 * max(tiempos) / (LIMITE_TIEMPO_MEDICION_S * 1000), 4),
                    "pct_limite_tiempo_vis": round(100 * cv.ms / (LIMITE_TIEMPO_VISUALIZACION_S * 1000), 4),
                    "pct_limite_memoria": round(100 * r.memoria_max / LIMITE_ESTADOS, 4),
                })
    if salida is not None:
        salida.parent.mkdir(parents=True, exist_ok=True)
        with salida.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(filas[0]))
            w.writeheader()
            w.writerows(filas)
    return filas


def resumen(filas: list[dict]) -> str:
    """Texto con lo que el equipo necesita decidir: márgenes frente a los límites y carga."""
    lineas = []
    peor_t = max(filas, key=lambda f: f["tiempo_max_ms"])
    peor_v = max(filas, key=lambda f: f["tiempo_visualizacion_ms"])
    peor_m = max(filas, key=lambda f: f["memoria_max"])
    peor_a = max(filas, key=lambda f: f["alcanzables"])
    limites = [f for f in filas if f["resultado"].startswith("limite") or f["resultado_visualizacion"].startswith("limite")]
    lineas.append(f"Corridas: {len(filas)} ({len({(f['nivel'], f['escenario']) for f in filas})} mapas, "
                  f"{len({f['configuracion'] for f in filas})} configuraciones).")
    lineas.append(f"Límites alcanzados: {len(limites)}.")
    lineas.append(f"Peor tiempo de medición: {peor_t['tiempo_max_ms']:.1f} ms "
                  f"({peor_t['nivel']}/{peor_t['escenario']}, {peor_t['configuracion']}) = "
                  f"{peor_t['pct_limite_tiempo']:.3f} % de {LIMITE_TIEMPO_MEDICION_S:.0f} s.")
    lineas.append(f"Peor tiempo de visualización: {peor_v['tiempo_visualizacion_ms']:.1f} ms "
                  f"({peor_v['nivel']}/{peor_v['escenario']}, {peor_v['configuracion']}) = "
                  f"{peor_v['pct_limite_tiempo_vis']:.3f} % de {LIMITE_TIEMPO_VISUALIZACION_S:.0f} s.")
    lineas.append(f"Peor memoria: {peor_m['memoria_max']:,} estados "
                  f"({peor_m['nivel']}/{peor_m['escenario']}, {peor_m['configuracion']}) = "
                  f"{peor_m['pct_limite_memoria']:.2f} % de {LIMITE_ESTADOS:,}.")
    lineas.append(f"Mayor espacio alcanzable: {peor_a['alcanzables']:,} estados "
                  f"({peor_a['nivel']}/{peor_a['escenario']}); cota del PDF {peor_a['cota_espacio']:,}.")
    medidas = [f for f in filas if f["medida"]]
    por_corrida = sum(f["tiempo_mediana_ms"] for f in medidas)
    total_s = por_corrida * (1 + REPETICIONES_PASO_12) / 1000
    lineas.append(f"Carga estimada del paso 12 ({len({f['configuracion'] for f in medidas})} configuraciones medidas × 15 mapas, "
                  f"1 + {REPETICIONES_PASO_12} corridas): {total_s:.1f} s de búsqueda.")
    lineas.append("")
    lineas.append("Por nivel (configuraciones de la Tabla 3): máximo de expandidos, memoria y tiempo")
    for nivel in ("facil", "medio", "dificil"):
        for clave in CONFIGURACIONES:
            sel = [f for f in filas if f["nivel"] == nivel and f["configuracion"] == clave]
            if sel:
                lineas.append(f"  {nivel:8} {clave:18} exp ≤ {max(f['expandidos'] for f in sel):>6,}  "
                              f"mem ≤ {max(f['memoria_max'] for f in sel):>6,}  "
                              f"t ≤ {max(f['tiempo_max_ms'] for f in sel):>8.2f} ms")
    return "\n".join(lineas)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--rapido", action="store_true", help="solo nivel fácil y sin repeticiones")
    p.add_argument("--salida", type=Path, default=SALIDA)
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    filas = correr(niveles=("facil",) if a.rapido else None,
                   repeticiones=1 if a.rapido else REPETICIONES, salida=a.salida)
    print()
    print(resumen(filas))
    print(f"\nCSV: {a.salida}")


if __name__ == "__main__":
    main()
