"""Experimentos reproducibles (paso 12, sección 7 del PDF).

Cada configuración se corre en los 15 mapas así:
- Una corrida de calentamiento, que se descarta. Si alcanza un límite, no se
  repite y la fila queda como "límite alcanzado" (sin tiempos).
- R = 5 repeticiones de la corrida de medición. Los algoritmos son
  deterministas: se comprueba que nodos, costo y memoria no cambian entre
  repeticiones, y solo el tiempo varía. La dispersión de nodos, costo y memoria
  se calcula después entre los 5 escenarios de cada nivel (exportar.py).

Configuraciones: cada familia (BFS, A* + hN, A* + hM, A* + hE) con las 4
combinaciones de poda (ninguna, esquinas, estática, ambas). Son 16 e incluyen
las 4 de la Tabla 3, que se marcan con tabla3 = True. Así un solo archivo
alimenta la comparación principal y la del efecto de cada poda.

Uso:
    python -m backend.experimentos.correr          # corre todo y exporta las tablas
    python -m backend.experimentos.correr --solo-correr
"""

from __future__ import annotations

import argparse
import csv
import statistics
import sys
from pathlib import Path

from backend.escenarios.cargador import NIVELES, cargar_archivo, listar_escenarios
from backend.nucleo.busqueda import H_INFINITA, SOLUCION, SIN_SOLUCION
from backend.nucleo.ejecucion import (
    CONFIGURACIONES,
    LIMITE_ESTADOS,
    LIMITE_TIEMPO_MEDICION_S,
    Configuracion,
    configuracion_personalizada,
    corrida_medicion,
)
from backend.nucleo.poda import ESQUINA, ESTATICA

RAIZ = Path(__file__).resolve().parents[2]
RESULTADOS = RAIZ / "documents" / "resultados"
CORRIDAS = RESULTADOS / "corridas.csv"
R = 5

FAMILIAS = (("bfs", "bfs", None), ("hN", "astar", "hN"), ("hM", "astar", "hM"), ("hE", "astar", "hE"))
PODAS = ((False, False), (True, False), (False, True), (True, True))


def nombre_podas(esquina: bool, estatica: bool) -> str:
    return {(False, False): "ninguna", (True, False): "esquinas",
            (False, True): "estatica", (True, True): "ambas"}[(esquina, estatica)]


def configuraciones_experimento() -> list[tuple[str, Configuracion]]:
    """(familia, configuración) para las 16 combinaciones, en orden fijo."""
    return [(familia, configuracion_personalizada(alg, h, esq, est))
            for familia, alg, h in FAMILIAS for esq, est in PODAS]


def _firma(r) -> tuple:
    """Lo que no puede cambiar entre repeticiones de un algoritmo determinista."""
    return (r.resultado, r.costo, r.empujes, r.expandidos, r.generados, r.memoria_max, tuple(sorted(r.descartados.items())))


def correr_una(config: Configuracion, mapa, inicial, repeticiones: int = R,
               limite_tiempo_s: float = LIMITE_TIEMPO_MEDICION_S, limite_estados: int = LIMITE_ESTADOS) -> dict:
    """Calentamiento + repeticiones de una configuración en un mapa."""
    limites = {"limite_tiempo_s": limite_tiempo_s, "limite_estados": limite_estados}
    calentamiento = corrida_medicion(config, mapa, inicial, **limites)
    tiempos, preparacion = [], []
    r = calentamiento
    if calentamiento.resultado in (SOLUCION, SIN_SOLUCION):
        for _ in range(repeticiones):
            r = corrida_medicion(config, mapa, inicial, **limites)
            if _firma(r) != _firma(calentamiento):
                raise RuntimeError(f"{config.clave}: la corrida no es determinista.")
            tiempos.append(r.tiempo_total_ms)
            preparacion.append(r.tiempo_preparacion_ms)

    fila = {
        "resultado": r.resultado,
        "costo": r.costo,
        "empujes": r.empujes,
        "expandidos": r.expandidos,
        "generados": r.generados,
        "memoria_max": r.memoria_max,
        "penetrancia": r.penetrancia,
        "ramificacion_efectiva": r.ramificacion_efectiva,
        "ramificacion_promedio": r.ramificacion_promedio,
        "desc_esquina": r.descartados.get(ESQUINA, 0),
        "desc_estatica": r.descartados.get(ESTATICA, 0),
        "desc_h_inf": r.descartados.get(H_INFINITA, 0),
        "desc_total": sum(r.descartados.values()),
        "repeticiones": len(tiempos),
        "tiempo_promedio_ms": statistics.fmean(tiempos) if tiempos else None,
        "tiempo_desv_ms": statistics.stdev(tiempos) if len(tiempos) > 1 else (0.0 if tiempos else None),
        "tiempo_preparacion_ms": statistics.fmean(preparacion) if preparacion else None,
    }
    for i in range(repeticiones):
        fila[f"tiempo_{i + 1}_ms"] = tiempos[i] if i < len(tiempos) else None
    return fila


def correr(niveles=NIVELES, repeticiones: int = R, configs=None, mostrar=print, **limites) -> list[dict]:
    configs = configs or configuraciones_experimento()
    tabla3 = {(c.algoritmo, c.heuristica, c.esquina, c.estatica) for c in CONFIGURACIONES.values()}
    filas = []
    escenarios = listar_escenarios()
    for nivel in niveles:
        for ruta in escenarios[nivel]:
            esc = cargar_archivo(ruta)
            mostrar(f"{nivel}/{ruta.stem}")
            for familia, config in configs:
                fila = {
                    "nivel": nivel,
                    "escenario": ruta.stem,
                    "configuracion": config.clave,
                    "etiqueta": config.etiqueta,
                    "familia": familia,
                    "podas": nombre_podas(config.esquina, config.estatica),
                    "tabla3": (config.algoritmo, config.heuristica, config.esquina, config.estatica) in tabla3,
                    "cajas": esc.mapa.n,
                    "celdas_libres": esc.mapa.F,
                }
                fila.update(correr_una(config, esc.mapa, esc.inicial, repeticiones, **limites))
                filas.append(fila)
    return filas


def escribir_csv(filas: list[dict], ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        for fila in filas:
            w.writerow({k: ("" if v is None else v) for k, v in fila.items()})


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Experimentos del paso 12.")
    p.add_argument("--solo-correr", action="store_true", help="no exportar las tablas")
    p.add_argument("--salida", type=Path, default=RESULTADOS)
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    filas = correr()
    ruta = a.salida / CORRIDAS.name
    escribir_csv(filas, ruta)
    print(f"\n{len(filas)} filas -> {ruta}")
    if not a.solo_correr:
        from backend.experimentos import exportar
        exportar.exportar(ruta, a.salida)


if __name__ == "__main__":
    main()
