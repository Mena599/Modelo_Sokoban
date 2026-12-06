"""Tablas y gráfica para la documentación, a partir de corridas.csv (paso 12).

Salidas en documents/resultados/:
- tabla_principal.csv: configuraciones de la Tabla 3 por nivel, promedio ± desviación
  estándar entre los 5 escenarios, y reducción de nodos expandidos frente a BFS.
- reduccion_vs_bfs.csv: la reducción por escenario (de donde sale el promedio).
- efecto_podas.csv: cada familia (BFS, hN, hM, hE) con y sin cada poda.
- grafica_expandidos.svg: nodos expandidos por nivel en escala logarítmica.
- grafica_tiempo.svg: tiempo de búsqueda por nivel en escala logarítmica.
- resumen.md: las mismas tablas en Markdown, para copiarlas al artículo.
- tablas.html: reporte legible (tablas con unidades, gráficas y glosario); ver reporte.py.

Los CSV se escriben en UTF-8 con BOM (utf-8-sig) para que Excel muestre bien los acentos.

Reglas: las filas con límite alcanzado no entran en promedios (se cuentan en n_limite).
La desviación es muestral (n − 1). La reducción es 1 − valor / base, calculada por
escenario y luego promediada. Nada se escribe a mano: todo sale de corridas.csv.

Uso: python -m backend.experimentos.exportar [ruta de corridas.csv]
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

from backend.nucleo.busqueda import SOLUCION, SIN_SOLUCION
from backend.nucleo.metricas import promedio_y_desviacion, reduccion

RAIZ = Path(__file__).resolve().parents[2]
RESULTADOS = RAIZ / "documents" / "resultados"

NIVELES = ("facil", "medio", "dificil")
NOMBRE_NIVEL = {"facil": "Fácil", "medio": "Medio", "dificil": "Difícil"}
ORDEN_TABLA3 = ("bfs", "astar_hN", "astar_hM_esq", "astar_hE_esq_est")
FAMILIAS = ("bfs", "hN", "hM", "hE")
NOMBRE_FAMILIA = {"bfs": "BFS", "hN": "A* + hN", "hM": "A* + hM", "hE": "A* + hE"}
PODAS = ("ninguna", "esquinas", "estatica", "ambas")
NOMBRE_PODAS = {"ninguna": "sin poda", "esquinas": "esquinas", "estatica": "estática", "ambas": "esquinas + estática"}

ENTEROS = ("cajas", "celdas_libres", "costo", "empujes", "expandidos", "generados", "memoria_max",
           "desc_esquina", "desc_estatica", "desc_h_inf", "desc_total", "repeticiones")
METRICAS = ("expandidos", "generados", "memoria_max", "costo", "empujes", "penetrancia",
            "ramificacion_efectiva", "ramificacion_promedio", "desc_total", "tiempo_promedio_ms")


# --- Lectura ----------------------------------------------------------------------

def leer_corridas(ruta: Path) -> list[dict]:
    filas = []
    with Path(ruta).open(encoding="utf-8-sig") as f:
        for crudo in csv.DictReader(f):
            fila = {}
            for k, v in crudo.items():
                if v == "":
                    fila[k] = None
                elif k in ("tabla3",):
                    fila[k] = v == "True"
                elif k in ENTEROS:
                    fila[k] = int(v)
                elif k.startswith(("tiempo", "ramificacion")) or k == "penetrancia":
                    fila[k] = float(v)
                else:
                    fila[k] = v
            filas.append(fila)
    return filas


def valida(f: dict) -> bool:
    """Terminó sin alcanzar un límite (con o sin solución)."""
    return f["resultado"] in (SOLUCION, SIN_SOLUCION)


def _estad(valores: list) -> tuple[float | None, float | None]:
    valores = [v for v in valores if v is not None]
    if not valores:
        return None, None
    return promedio_y_desviacion(valores)


# --- Tablas -----------------------------------------------------------------------

def _indice(filas):
    return {(f["nivel"], f["escenario"], f["configuracion"]): f for f in filas}


def tabla_reduccion(filas: list[dict]) -> list[dict]:
    """Por escenario: expandidos, generados y tiempo de cada config de la Tabla 3 frente a BFS."""
    idx = _indice(filas)
    salida = []
    for f in filas:
        if not f["tabla3"]:
            continue
        base = idx.get((f["nivel"], f["escenario"], "bfs"))
        ok = base is not None and valida(base) and valida(f)
        salida.append({
            "nivel": f["nivel"], "escenario": f["escenario"], "configuracion": f["configuracion"],
            "expandidos": f["expandidos"], "expandidos_bfs": base["expandidos"] if base else None,
            "reduccion_expandidos": reduccion(f["expandidos"], base["expandidos"]) if ok else None,
            "reduccion_generados": reduccion(f["generados"], base["generados"]) if ok else None,
            "reduccion_tiempo": reduccion(f["tiempo_promedio_ms"], base["tiempo_promedio_ms"]) if ok else None,
        })
    return salida


def tabla_principal(filas: list[dict]) -> list[dict]:
    red = {(r["nivel"], r["escenario"], r["configuracion"]): r for r in tabla_reduccion(filas)}
    salida = []
    for nivel in NIVELES:
        for clave in ORDEN_TABLA3:
            sel = [f for f in filas if f["nivel"] == nivel and f["configuracion"] == clave]
            if not sel:
                continue
            ok = [f for f in sel if valida(f)]
            fila = {"nivel": nivel, "configuracion": clave, "etiqueta": sel[0]["etiqueta"],
                    "n": len(ok), "n_limite": len(sel) - len(ok)}
            for m in METRICAS:
                fila[f"{m}_prom"], fila[f"{m}_desv"] = _estad([f[m] for f in ok])
            reds = [red[(nivel, f["escenario"], clave)]["reduccion_expandidos"] for f in ok]
            fila["reduccion_expandidos_prom"], fila["reduccion_expandidos_desv"] = _estad(reds)
            salida.append(fila)
    return salida


def tabla_podas(filas: list[dict]) -> list[dict]:
    """Efecto de cada poda: cada familia con las 4 combinaciones, frente a la misma familia sin poda."""
    por_clave = {(f["nivel"], f["escenario"], f["familia"], f["podas"]): f for f in filas}
    salida = []
    for nivel in NIVELES:
        for familia in FAMILIAS:
            for podas in PODAS:
                sel = [f for f in filas if f["nivel"] == nivel and f["familia"] == familia and f["podas"] == podas]
                if not sel:
                    continue
                ok = [f for f in sel if valida(f)]
                fila = {"nivel": nivel, "familia": familia, "podas": podas, "configuracion": sel[0]["configuracion"],
                        "n": len(ok), "n_limite": len(sel) - len(ok)}
                for m in ("expandidos", "generados", "memoria_max", "tiempo_promedio_ms"):
                    fila[f"{m}_prom"], fila[f"{m}_desv"] = _estad([f[m] for f in ok])
                for m in ("desc_esquina", "desc_estatica", "desc_h_inf", "desc_total"):
                    fila[f"{m}_prom"], _ = _estad([f[m] for f in ok])
                reds = []
                for f in ok:
                    base = por_clave.get((nivel, f["escenario"], familia, "ninguna"))
                    if base is not None and valida(base):
                        reds.append(reduccion(f["expandidos"], base["expandidos"]))
                fila["reduccion_expandidos_prom"], fila["reduccion_expandidos_desv"] = _estad(reds)
                salida.append(fila)
    return salida


def escribir_csv(filas: list[dict], ruta: Path) -> None:
    with ruta.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        for fila in filas:
            w.writerow({k: ("" if v is None else (round(v, 6) if isinstance(v, float) else v)) for k, v in fila.items()})


# --- Gráfica (SVG sin dependencias) ---------------------------------------------------

# Paleta categórica de referencia (slots 1-4, en orden fijo), validada como adyacente.
COLORES = {"bfs": "#257de0", "astar_hN": "#f47230", "astar_hM_esq": "#00b894", "astar_hE_esq_est": "#f2a600"}
TEXTO, TEXTO_2, REJILLA = "#191919", "#666666", "#e7e7e7"


def _miles(x: float, dec: int = 0) -> str:
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ")  # espacio fino como separador de miles


def _decada(d: int) -> str:
    """Etiqueta de 10^d: 0.01, 0.1, 1, 10, 1 000…"""
    return f"{10 ** d:g}" if d < 0 else _miles(10 ** d)


def grafica_barras_log(principal: list[dict], filas: list[dict], campo: str, titulo: str, eje: str,
                       unidad: str, formato) -> str:
    """Barras agrupadas por nivel (promedio entre escenarios) y un punto por escenario; eje Y logarítmico.

    campo: métrica de corridas.csv (su promedio está en principal como campo + "_prom").
    """
    ancho, alto = 680, 400
    izq, der, arriba, abajo = 64, 16, 72, 44
    pw, ph = ancho - izq - der, alto - arriba - abajo
    etiquetas = {f["configuracion"]: f["etiqueta"] for f in principal}
    datos = {(f["nivel"], f["configuracion"]): f[f"{campo}_prom"] for f in principal}
    puntos = {}
    for f in filas:
        if f["tabla3"] and valida(f) and f[campo] is not None:
            puntos.setdefault((f["nivel"], f["configuracion"]), []).append(f[campo])
    valores = [v for v in datos.values() if v] + [p for ps in puntos.values() for p in ps if p > 0]
    dec_min = min(0, math.floor(math.log10(min(valores))))
    dec_max = max(dec_min + 1, math.ceil(math.log10(max(valores))))
    piso = 10 ** dec_min
    y = lambda v: arriba + ph - ph * (math.log10(max(v, piso)) - dec_min) / (dec_max - dec_min)

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}" '
         f'font-family="Helvetica, Arial, sans-serif" role="img" aria-labelledby="titulo">',
         f'<title id="titulo">{titulo}</title>',
         f'<rect width="{ancho}" height="{alto}" fill="#ffffff"/>']
    # Rejilla y eje Y (potencias de 10)
    for d in range(dec_min, dec_max + 1):
        yy = y(10 ** d)
        s.append(f'<line x1="{izq}" x2="{izq + pw}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{REJILLA}" stroke-width="1"/>')
        s.append(f'<text x="{izq - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="11" fill="{TEXTO_2}">{_decada(d)}</text>')
    s.append(f'<text transform="translate(16 {arriba + ph / 2}) rotate(-90)" text-anchor="middle" font-size="12" '
             f'fill="{TEXTO_2}">{eje}</text>')

    # Leyenda en una fila, arriba
    lx = izq
    for clave in ORDEN_TABLA3:
        s.append(f'<rect x="{lx}" y="18" width="12" height="12" rx="2" fill="{COLORES[clave]}"/>')
        s.append(f'<text x="{lx + 17}" y="28.5" font-size="12" fill="{TEXTO}">{etiquetas.get(clave, clave)}</text>')
        lx += 17 + 6.3 * len(etiquetas.get(clave, clave)) + 20

    # Barras: 2 px de separación entre barras vecinas, extremos superiores redondeados (4 px)
    grupo = pw / len(NIVELES)
    barra = min(40, (grupo * 0.72 - 2 * (len(ORDEN_TABLA3) - 1)) / len(ORDEN_TABLA3))
    base = arriba + ph
    for i, nivel in enumerate(NIVELES):
        total = len(ORDEN_TABLA3) * barra + 2 * (len(ORDEN_TABLA3) - 1)
        x0 = izq + grupo * i + (grupo - total) / 2
        for j, clave in enumerate(ORDEN_TABLA3):
            v = datos.get((nivel, clave))
            if v is None:
                continue
            x = x0 + j * (barra + 2)
            top = y(v)
            r = min(4, (base - top) / 2, barra / 2)
            s.append(f'<path d="M{x:.1f},{base} V{top + r:.1f} Q{x:.1f},{top:.1f} {x + r:.1f},{top:.1f} '
                     f'H{x + barra - r:.1f} Q{x + barra:.1f},{top:.1f} {x + barra:.1f},{top + r:.1f} V{base} Z" '
                     f'fill="{COLORES[clave]}"><title>{NOMBRE_NIVEL[nivel]} · {etiquetas.get(clave, clave)}: '
                     f'{formato(v)} {unidad} (promedio)</title></path>')
            for p in puntos.get((nivel, clave), []):
                s.append(f'<circle cx="{x + barra / 2:.1f}" cy="{y(p):.1f}" r="3" fill="{TEXTO}" '
                         f'fill-opacity="0.55" stroke="#ffffff" stroke-width="1"/>')
            # La etiqueta va arriba de la barra y de los puntos, para no taparlos.
            cima = min([top] + [y(p) - 3 for p in puntos.get((nivel, clave), [])])
            s.append(f'<text x="{x + barra / 2:.1f}" y="{cima - 6:.1f}" text-anchor="middle" font-size="10" '
                     f'fill="{TEXTO}">{formato(v)}</text>')
        s.append(f'<text x="{izq + grupo * (i + 0.5):.1f}" y="{base + 20}" text-anchor="middle" font-size="12" '
                 f'font-weight="bold" fill="{TEXTO}">{NOMBRE_NIVEL[nivel]}</text>')
    s.append(f'<line x1="{izq}" x2="{izq + pw}" y1="{base}" y2="{base}" stroke="{TEXTO_2}" stroke-width="1"/>')
    s.append(f'<text x="{izq + pw}" y="{alto - 8}" text-anchor="end" font-size="10" fill="{TEXTO_2}">'
             f'Barra: promedio de 5 escenarios · punto: cada escenario</text>')
    s.append("</svg>")
    return "\n".join(s)


def grafica_expandidos(principal: list[dict], filas: list[dict]) -> str:
    return grafica_barras_log(principal, filas, "expandidos",
                              "Nodos expandidos promedio por nivel y configuración (escala logarítmica)",
                              "Nodos expandidos (escala log)", "expandidos", lambda v: _miles(v))


def grafica_tiempo(principal: list[dict], filas: list[dict]) -> str:
    """Tiempo de búsqueda: cada punto es el promedio de R = 5 repeticiones de un escenario."""
    return grafica_barras_log(principal, filas, "tiempo_promedio_ms",
                              "Tiempo de búsqueda promedio por nivel y configuración (escala logarítmica)",
                              "Tiempo de búsqueda en ms (escala log)", "ms",
                              lambda v: f"{v:.2f}" if v < 10 else f"{v:.1f}")


# --- Markdown ------------------------------------------------------------------------

def _pm(prom, desv, dec=1):
    if prom is None:
        return "—"
    return f"{_miles(prom, dec)} ± {_miles(desv, dec)}"


def _pct(x):
    return "—" if x is None else f"{100 * x:.1f} %"


def resumen_md(principal: list[dict], podas: list[dict]) -> str:
    l = ["# Resultados de los experimentos", "",
         "Generado por `python -m backend.experimentos.correr` a partir de `corridas.csv`. "
         "Promedio ± desviación estándar muestral entre los 5 escenarios de cada nivel. "
         "Tiempo: promedio de R = 5 repeticiones por escenario (tras un calentamiento descartado), "
         "luego promedio ± desviación entre escenarios.", ""]
    l += ["## Comparación principal (Tabla 3)", "",
          "| Nivel | Configuración | Expandidos | Generados | Memoria máx. | Costo | Empujes | Penetrancia | b* | Tiempo (ms) | Reducción de expandidos vs BFS |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for f in principal:
        lim = f" ({f['n_limite']} con límite)" if f["n_limite"] else ""
        l.append(f"| {NOMBRE_NIVEL[f['nivel']]} | {f['etiqueta']}{lim} | {_pm(f['expandidos_prom'], f['expandidos_desv'])} | "
                 f"{_pm(f['generados_prom'], f['generados_desv'])} | {_pm(f['memoria_max_prom'], f['memoria_max_desv'])} | "
                 f"{_pm(f['costo_prom'], f['costo_desv'])} | {_pm(f['empujes_prom'], f['empujes_desv'])} | "
                 f"{_pm(f['penetrancia_prom'], f['penetrancia_desv'], 4)} | "
                 f"{_pm(f['ramificacion_efectiva_prom'], f['ramificacion_efectiva_desv'], 3)} | "
                 f"{_pm(f['tiempo_promedio_ms_prom'], f['tiempo_promedio_ms_desv'], 3)} | "
                 f"{_pct(f['reduccion_expandidos_prom'])} ± {_pct(f['reduccion_expandidos_desv'])} |")
    l += ["", "## Efecto de cada poda", "",
          "Reducción de expandidos frente a la misma familia sin poda. Descartados: promedio por escenario, "
          "por regla, en el orden fijo esquina → estática → h = ∞.", "",
          "| Nivel | Familia | Podas | Expandidos | Reducción | Desc. esquina | Desc. estática | Desc. h = ∞ | Tiempo (ms) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for f in podas:
        l.append(f"| {NOMBRE_NIVEL[f['nivel']]} | {NOMBRE_FAMILIA[f['familia']]} | {NOMBRE_PODAS[f['podas']]} | "
                 f"{_pm(f['expandidos_prom'], f['expandidos_desv'])} | {_pct(f['reduccion_expandidos_prom'])} | "
                 f"{_miles(f['desc_esquina_prom'], 1)} | {_miles(f['desc_estatica_prom'], 1)} | "
                 f"{_miles(f['desc_h_inf_prom'], 1)} | {_pm(f['tiempo_promedio_ms_prom'], f['tiempo_promedio_ms_desv'], 3)} |")
    l += ["", "## Gráficas", "", "![Nodos expandidos por nivel](grafica_expandidos.svg)", "",
          "![Tiempo de búsqueda por nivel](grafica_tiempo.svg)", "",
          "El costo no se grafica: las 4 configuraciones son óptimas y dan el mismo costo en los 15 mapas "
          "(ver la columna Costo de la tabla principal).", ""]
    return "\n".join(l)


def exportar(corridas: Path, salida: Path = RESULTADOS, mostrar=print) -> dict:
    filas = leer_corridas(corridas)
    salida.mkdir(parents=True, exist_ok=True)
    principal = tabla_principal(filas)
    podas = tabla_podas(filas)
    archivos = {
        "tabla_principal.csv": principal,
        "reduccion_vs_bfs.csv": tabla_reduccion(filas),
        "efecto_podas.csv": podas,
    }
    for nombre, tabla in archivos.items():
        escribir_csv(tabla, salida / nombre)
    svg_exp, svg_tiempo = grafica_expandidos(principal, filas), grafica_tiempo(principal, filas)
    (salida / "grafica_expandidos.svg").write_text(svg_exp, encoding="utf-8")
    (salida / "grafica_tiempo.svg").write_text(svg_tiempo, encoding="utf-8")
    (salida / "resumen.md").write_text(resumen_md(principal, podas), encoding="utf-8")
    from backend.experimentos.reporte import reporte_html  # importa este módulo: se carga aquí
    (salida / "tablas.html").write_text(reporte_html(principal, podas, filas, svg_exp, svg_tiempo), encoding="utf-8")
    extras = ["grafica_expandidos.svg", "grafica_tiempo.svg", "resumen.md", "tablas.html"]
    mostrar(f"Exportado en {salida}: {', '.join(list(archivos) + extras)}")
    return {"principal": principal, "podas": podas}


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    corridas = Path(argv[0]) if argv else RESULTADOS / "corridas.csv"
    exportar(corridas, corridas.parent)


if __name__ == "__main__":
    main()
