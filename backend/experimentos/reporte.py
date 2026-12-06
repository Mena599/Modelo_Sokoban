"""Reporte legible de los experimentos: documents/resultados/tablas.html.

Las mismas cifras que los CSV, pero listas para mostrarse: encabezados en español con
unidades, promedio ± desviación redondeados, separador de miles, el mejor valor de cada
nivel resaltado, notas al pie y las dos gráficas. Se abre con doble clic en el navegador,
se imprime a PDF (Ctrl + P) y sus tablas se pueden copiar a Word, Google Docs o Excel.

No tiene dependencias ni pide nada a internet. Lo genera exportar.exportar(); nada se
escribe a mano.
"""

from __future__ import annotations

from html import escape

from backend.escenarios.cargador import origen
from backend.experimentos.exportar import (
    COLORES, FAMILIAS, NIVELES, NOMBRE_FAMILIA, NOMBRE_NIVEL, NOMBRE_PODAS, ORDEN_TABLA3, PODAS,
    _miles, valida,
)

ETIQUETA_CORTA = {"bfs": "BFS", "astar_hN": "A* + hN", "astar_hM_esq": "A* + hM + esq.",
                  "astar_hE_esq_est": "A* + hE + esq. + est."}
COLOR_FAMILIA = {"bfs": COLORES["bfs"], "hN": COLORES["astar_hN"], "hM": COLORES["astar_hM_esq"],
                 "hE": COLORES["astar_hE_esq_est"]}


# --- Formato -----------------------------------------------------------------------

def _num(x, dec=0) -> str:
    return "—" if x is None else _miles(x, dec)


def _pm(prom, desv, dec=0) -> str:
    """Promedio en grande y ± desviación en pequeño, en la misma celda."""
    if prom is None:
        return "—"
    return f'{_miles(prom, dec)} <span class="desv">± {_miles(desv, dec)}</span>'


def _pct(x, dec=0) -> str:
    return "—" if x is None else f"{100 * x:.{dec}f} %"


def _red(x) -> str:
    """Reducción frente a la base: '−75 %', o 'igual' si no cambia."""
    if x is None:
        return "—"
    if abs(x) < 0.0005:
        return '<span class="igual">igual</span>'
    signo = "−" if x > 0 else "+"
    return f'<span class="{"baja" if x > 0 else "sube"}">{signo}{abs(100 * x):.0f} %</span>'


def _muestra(color: str) -> str:
    return f'<span class="muestra" style="background:{color}"></span>'


def _escenario(nombre: str) -> str:
    """'1_destinos_cercanos' -> '1 · Destinos cercanos'."""
    num, _, resto = nombre.partition("_")
    return f"{num} · {resto.replace('_', ' ').capitalize()}" if num.isdigit() else nombre.replace("_", " ")


def _origen(nivel: str, nombre: str) -> str:
    o = origen(nivel, nombre)
    return "a mano" if o in (None, "mano") else f"semilla {o}"


def _mejor(filas, campo):
    vals = [f[campo] for f in filas if f.get(campo) is not None]
    return min(vals) if vals else None


def _celda(valor_html: str, es_mejor: bool, clase: str = "n") -> str:
    return f'<td class="{clase}{" mejor" if es_mejor else ""}">{valor_html}</td>'


# --- Tablas ------------------------------------------------------------------------

def _tabla_esfuerzo(principal) -> str:
    cab = ("<tr><th>Configuración</th><th>Nodos expandidos</th><th>Nodos generados</th>"
           "<th>Memoria máxima<br><small>estados</small></th><th>Tiempo de búsqueda<br><small>ms</small></th>"
           "<th>Expandidos frente a BFS</th></tr>")
    cuerpo = []
    for nivel in NIVELES:
        sel = [f for f in principal if f["nivel"] == nivel]
        if not sel:
            continue
        cuerpo.append(f'<tr class="grupo"><th colspan="6">Nivel {NOMBRE_NIVEL[nivel].lower()}</th></tr>')
        mejores = {c: _mejor(sel, f"{c}_prom") for c in ("expandidos", "generados", "memoria_max", "tiempo_promedio_ms")}
        for f in sel:
            ok = lambda c: f[f"{c}_prom"] is not None and f[f"{c}_prom"] == mejores[c]
            red = f["reduccion_expandidos_prom"]
            red_txt = "base" if f["configuracion"] == "bfs" else _red(red)
            lim = f' <small class="aviso">({f["n_limite"]} con límite)</small>' if f["n_limite"] else ""
            cuerpo.append(
                "<tr>"
                f'<td class="cfg">{_muestra(COLORES[f["configuracion"]])}{escape(f["etiqueta"])}{lim}</td>'
                + _celda(_pm(f["expandidos_prom"], f["expandidos_desv"], 1 if nivel == "facil" else 0), ok("expandidos"))
                + _celda(_pm(f["generados_prom"], f["generados_desv"], 1 if nivel == "facil" else 0), ok("generados"))
                + _celda(_pm(f["memoria_max_prom"], f["memoria_max_desv"], 1 if nivel == "facil" else 0), ok("memoria_max"))
                + _celda(_pm(f["tiempo_promedio_ms_prom"], f["tiempo_promedio_ms_desv"], 3 if nivel == "facil" else 2),
                         ok("tiempo_promedio_ms"))
                + f'<td class="n">{red_txt}</td></tr>')
    return f"<table><thead>{cab}</thead><tbody>{''.join(cuerpo)}</tbody></table>"


def _tabla_calidad(principal) -> str:
    cab = ("<tr><th>Configuración</th><th>Costo<br><small>movimientos</small></th><th>Empujes</th>"
           "<th>Penetrancia<br><small>P = ℓ / N</small></th><th>Ramificación efectiva b*<br><small>hijos por nodo</small></th>"
           "<th>Ramificación promedio<br><small>generados / expandidos</small></th><th>Estados descartados</th></tr>")
    cuerpo = []
    for nivel in NIVELES:
        sel = [f for f in principal if f["nivel"] == nivel]
        if not sel:
            continue
        cuerpo.append(f'<tr class="grupo"><th colspan="7">Nivel {NOMBRE_NIVEL[nivel].lower()}</th></tr>')
        mejor_b = _mejor(sel, "ramificacion_efectiva_prom")
        mejor_p = max((f["penetrancia_prom"] for f in sel if f["penetrancia_prom"] is not None), default=None)
        for f in sel:
            cuerpo.append(
                "<tr>"
                f'<td class="cfg">{_muestra(COLORES[f["configuracion"]])}{escape(f["etiqueta"])}</td>'
                f'<td class="n">{_pm(f["costo_prom"], f["costo_desv"], 1)}</td>'
                f'<td class="n">{_pm(f["empujes_prom"], f["empujes_desv"], 1)}</td>'
                + _celda(_pm(f["penetrancia_prom"], f["penetrancia_desv"], 3),
                         f["penetrancia_prom"] is not None and f["penetrancia_prom"] == mejor_p)
                + _celda(_pm(f["ramificacion_efectiva_prom"], f["ramificacion_efectiva_desv"], 3),
                         f["ramificacion_efectiva_prom"] is not None and f["ramificacion_efectiva_prom"] == mejor_b)
                + f'<td class="n">{_pm(f["ramificacion_promedio_prom"], f["ramificacion_promedio_desv"], 2)}</td>'
                f'<td class="n">{_pm(f["desc_total_prom"], f["desc_total_desv"], 1)}</td></tr>')
    return f"<table><thead>{cab}</thead><tbody>{''.join(cuerpo)}</tbody></table>"


def _tabla_podas(podas) -> str:
    cab = ("<tr><th>Algoritmo</th>"
           + "".join(f"<th>{NOMBRE_PODAS[p].capitalize()}</th>" for p in PODAS) + "</tr>")
    cuerpo = []
    idx = {(f["nivel"], f["familia"], f["podas"]): f for f in podas}
    for nivel in NIVELES:
        if not any(f["nivel"] == nivel for f in podas):
            continue
        cuerpo.append(f'<tr class="grupo"><th colspan="{1 + len(PODAS)}">Nivel {NOMBRE_NIVEL[nivel].lower()}</th></tr>')
        for fam in FAMILIAS:
            fila = [idx.get((nivel, fam, p)) for p in PODAS]
            if not any(fila):
                continue
            vals = [f["expandidos_prom"] for f in fila if f and f["expandidos_prom"] is not None]
            minimo = min(vals) if vals else None
            celdas = []
            for p, f in zip(PODAS, fila):
                if f is None or f["expandidos_prom"] is None:
                    celdas.append('<td class="n">—</td>')
                    continue
                dec = 1 if nivel == "facil" else 0
                red = "" if p == "ninguna" else f'<br><small>{_red(f["reduccion_expandidos_prom"])}</small>'
                reduce = (f["reduccion_expandidos_prom"] or 0) > 0.0005
                celdas.append(_celda(f'{_miles(f["expandidos_prom"], dec)}{red}',
                                     reduce and f["expandidos_prom"] == minimo and p != "ninguna"))
            cuerpo.append(f'<tr><td class="cfg">{_muestra(COLOR_FAMILIA[fam])}{NOMBRE_FAMILIA[fam]}</td>{"".join(celdas)}</tr>')
    return f"<table class='podas'><thead>{cab}</thead><tbody>{''.join(cuerpo)}</tbody></table>"


def _tabla_escenarios(filas) -> str:
    cab = ("<tr><th>Escenario</th><th class='izq'>Origen</th><th>Cajas</th><th>Costo<br><small>movimientos</small></th>"
           + "".join(f"<th>{_muestra(COLORES[c])}{ETIQUETA_CORTA[c]}</th>" for c in ORDEN_TABLA3)
           + "<th>Reducción<br><small>hE frente a BFS</small></th></tr>")
    idx = {(f["nivel"], f["escenario"], f["configuracion"]): f for f in filas if f["tabla3"]}
    cuerpo = []
    for nivel in NIVELES:
        nombres = sorted({e for (n, e, _) in idx if n == nivel})
        if not nombres:
            continue
        cuerpo.append(f'<tr class="grupo"><th colspan="{5 + len(ORDEN_TABLA3)}">Nivel {NOMBRE_NIVEL[nivel].lower()}'
                      f' · nodos expandidos por configuración</th></tr>')
        for nombre in nombres:
            por_cfg = {c: idx.get((nivel, nombre, c)) for c in ORDEN_TABLA3}
            ref = next(f for f in por_cfg.values() if f)
            vals = [f["expandidos"] for f in por_cfg.values() if f and valida(f)]
            minimo = min(vals) if vals else None
            celdas = []
            for c in ORDEN_TABLA3:
                f = por_cfg[c]
                if f is None:
                    celdas.append('<td class="n">—</td>')
                elif not valida(f):
                    celdas.append('<td class="n aviso">límite</td>')
                else:
                    celdas.append(_celda(_miles(f["expandidos"]), f["expandidos"] == minimo and c != "bfs"))
            bfs, he = por_cfg["bfs"], por_cfg["astar_hE_esq_est"]
            red = (1 - he["expandidos"] / bfs["expandidos"]) if (bfs and he and valida(bfs) and valida(he)
                                                                  and bfs["expandidos"]) else None
            cuerpo.append(f'<tr><td class="esc">{escape(_escenario(nombre))}</td>'
                          f'<td>{_origen(nivel, nombre)}</td><td class="n">{_num(ref.get("cajas"))}</td>'
                          f'<td class="n">{_num(ref["costo"])}</td>{"".join(celdas)}<td class="n">{_red(red)}</td></tr>')
    return f"<table><thead>{cab}</thead><tbody>{''.join(cuerpo)}</tbody></table>"


# --- Página ------------------------------------------------------------------------

ESTILO = """
:root { --tinta:#1d2430; --tinta-2:#5b6573; --linea:#d5dae1; --fondo-grupo:#eef1f4; --mejor:#fff3c4; --acento:#f2b600; }
* { box-sizing: border-box; }
body { margin: 0; background: #f6f7f9; color: var(--tinta); font: 14px/1.45 "Segoe UI", Helvetica, Arial, sans-serif; }
main { max-width: 1040px; margin: 0 auto; padding: 32px 28px 48px; background: #fff; }
header { border-bottom: 4px solid var(--acento); padding-bottom: 12px; margin-bottom: 8px; }
h1 { font-size: 24px; margin: 0 0 4px; }
h2 { font-size: 18px; margin: 36px 0 4px; }
.sub, .nota { color: var(--tinta-2); }
.nota { font-size: 12.5px; margin: 6px 0 0; }
.indice { font-size: 13px; color: var(--tinta-2); }
.indice a { color: inherit; }
table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; }
th, td { padding: 6px 9px; border-bottom: 1px solid var(--linea); vertical-align: top; }
thead th { text-align: right; font-weight: 600; background: #2f3a48; color: #fff; border-bottom: none; }
thead th:first-child, thead th.izq { text-align: left; }
thead th small { font-weight: 400; color: #c9d1db; }
tr.grupo th { text-align: left; background: var(--fondo-grupo); font-size: 12px; text-transform: uppercase;
              letter-spacing: .04em; color: var(--tinta-2); padding-top: 8px; }
td.n { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
td.cfg, td.esc { white-space: nowrap; }
table.podas th:not(:first-child), table.podas td.n { width: 19%; }
td.mejor { background: var(--mejor); font-weight: 600; }
.desv { color: var(--tinta-2); font-size: 11.5px; font-weight: 400; }
.muestra { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 7px; vertical-align: 0; }
.baja { color: #1d6b3a; font-weight: 600; }
.sube { color: #a33a1c; font-weight: 600; }
.igual, .aviso { color: var(--tinta-2); }
.leyenda { display: inline-block; padding: 1px 6px; background: var(--mejor); font-weight: 600; }
figure { margin: 14px 0 0; }
figure svg { max-width: 100%; height: auto; border: 1px solid var(--linea); }
figcaption { font-size: 12.5px; color: var(--tinta-2); margin-top: 4px; }
dl { display: grid; grid-template-columns: 210px 1fr; gap: 6px 16px; font-size: 13px; }
dt { font-weight: 600; }
dd { margin: 0; color: var(--tinta-2); }
@media print {
  body { background: #fff; font-size: 11px; }
  main { padding: 0; max-width: none; }
  .indice { display: none; }
  h2 { break-after: avoid; }
  table, figure, dl { break-inside: avoid; }
  thead th { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  td.mejor, tr.grupo th, .muestra { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
}
@page { size: A4; margin: 14mm; }
"""


def _svg_en_linea(svg: str, sufijo: str) -> str:
    """Las dos gráficas usan id="titulo"; dentro de una misma página el id debe ser único."""
    return svg.replace('id="titulo"', f'id="titulo-{sufijo}"').replace('aria-labelledby="titulo"',
                                                                         f'aria-labelledby="titulo-{sufijo}"')


def reporte_html(principal: list[dict], podas: list[dict], filas: list[dict],
                 svg_expandidos: str, svg_tiempo: str) -> str:
    n_esc = len({(f["nivel"], f["escenario"]) for f in filas})
    reps = max((f["repeticiones"] or 0 for f in filas), default=0)
    n_cfg = len({f["configuracion"] for f in filas})
    secciones = [
        ("t1", "Tabla 1. Esfuerzo de búsqueda",
         "Cuánto trabajo hace cada algoritmo para encontrar la solución. Menos es mejor.",
         _tabla_esfuerzo(principal),
         "Promedio <span class='desv'>± desviación estándar</span> entre los 5 escenarios del nivel. "
         "La reducción se calcula en cada escenario (1 − configuración / BFS) y luego se promedia. "
         "En el nivel fácil los tiempos están por debajo de 0.1 ms, en el ruido del reloj: ahí conviene comparar por nodos."),
        ("t2", "Tabla 2. Calidad de la solución y ramificación",
         "Si la solución es óptima y qué tan rápido se ramifica la búsqueda.",
         _tabla_calidad(principal),
         "El costo y los empujes son iguales en las cuatro configuraciones: todas encuentran la solución óptima. "
         "Penetrancia: más alta es mejor (1 = solo se generan nodos de la solución). "
         "Ramificación b*: más baja es mejor."),
        ("t3", "Tabla 3. Efecto de cada poda",
         "Nodos expandidos (promedio por nivel) de cada algoritmo con distintas reglas de poda activadas.",
         _tabla_podas(podas),
         "Debajo de cada número: reducción frente al mismo algoritmo sin poda. Con hE ninguna poda reduce nodos, "
         "porque hE vale ∞ justo en las celdas muertas y esos estados ya se descartan; "
         "las podas solo cambian en qué regla se cuenta el descarte."),
        ("t4", "Tabla 4. Detalle por escenario",
         "Nodos expandidos en cada uno de los 15 mapas. De aquí salen los promedios de la Tabla 1.",
         _tabla_escenarios(filas),
         "Los escenarios están numerados del más fácil al más difícil según los nodos que expande BFS. "
         "Origen: «a mano» o la semilla del generador."),
    ]
    indice = " · ".join(f'<a href="#{i}">{t.split(".")[0]}</a>' for i, t, *_ in secciones)
    partes = [
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Resultados de los experimentos · Sokoban</title>",
        f"<style>{ESTILO}</style></head><body><main>",
        "<header><h1>Resultados de los experimentos</h1>"
        f'<p class="sub">Sokoban con búsqueda y restricciones · {n_esc} escenarios en 3 niveles · '
        f"{n_cfg} configuraciones · calentamiento descartado + {reps} repeticiones por corrida</p></header>",
        f'<p class="indice">{indice} · <a href="#graficas">Gráficas</a> · <a href="#glosario">Glosario</a></p>',
        f'<p class="nota">Las celdas <span class="leyenda">resaltadas</span> marcan el mejor valor del nivel (en la Tabla 3, la poda que más reduce; si ninguna reduce, no se resalta). '
        "Generado por <code>python -m backend.experimentos.correr</code> a partir de <code>corridas.csv</code>; "
        "ningún número está escrito a mano.</p>",
    ]
    for ident, titulo, sub, tabla, nota in secciones:
        partes.append(f'<section id="{ident}"><h2>{titulo}</h2><p class="sub">{sub}</p>{tabla}'
                      f'<p class="nota">{nota}</p></section>')
    partes.append(
        '<section id="graficas"><h2>Gráficas</h2>'
        f"<figure>{_svg_en_linea(svg_expandidos, 'expandidos')}<figcaption>Figura 1. Nodos expandidos por nivel "
        "(escala logarítmica: cada línea es 10 veces la anterior). Barra = promedio; punto = cada escenario.</figcaption></figure>"
        f"<figure>{_svg_en_linea(svg_tiempo, 'tiempo')}<figcaption>Figura 2. Tiempo de búsqueda por nivel "
        "(escala logarítmica). El costo no se grafica porque es igual en las cuatro configuraciones.</figcaption></figure>"
        "</section>")
    partes.append("""<section id="glosario"><h2>Glosario</h2><dl>
<dt>BFS</dt><dd>Búsqueda en anchura: explora por niveles. Es la línea base; encuentra el óptimo pero revisa muchos estados.</dd>
<dt>A* + hN</dt><dd>A* con la suma de distancias Manhattan de cada caja a su destino más cercano.</dd>
<dt>A* + hM + esquinas</dt><dd>A* con la mejor asignación caja–destino (Manhattan) y poda de esquinas. Propuesta principal.</dd>
<dt>A* + hE + esquinas + estática</dt><dd>A* con la mejor asignación usando la distancia de empuje, poda de esquinas y de celdas muertas. Propuesta mejorada.</dd>
<dt>Nodos expandidos</dt><dd>Estados que el algoritmo sacó de la frontera y revisó.</dd>
<dt>Nodos generados</dt><dd>Estados sucesores creados al expandir (incluye los que luego se descartan o ya se conocían).</dd>
<dt>Memoria máxima</dt><dd>Mayor cantidad de estados guardados a la vez: frontera + revisados.</dd>
<dt>Tiempo de búsqueda</dt><dd>Solo el algoritmo, en milisegundos. No incluye la animación de la interfaz.</dd>
<dt>Costo</dt><dd>Movimientos del montacargas en la solución (caminar o empujar, 1 cada uno).</dd>
<dt>Empujes</dt><dd>Movimientos de la solución que mueven una caja.</dd>
<dt>Penetrancia</dt><dd>Longitud de la solución / nodos generados. Mide qué tan directa fue la búsqueda.</dd>
<dt>Ramificación efectiva b*</dt><dd>Hijos por nodo que tendría un árbol uniforme con la misma profundidad y los mismos nodos generados. Mientras más cerca de 1, mejor guiada la búsqueda.</dd>
<dt>Ramificación promedio</dt><dd>Nodos generados / nodos expandidos.</dd>
<dt>Estados descartados</dt><dd>Sucesores eliminados por una regla de poda (esquina, celda muerta) o por h = ∞.</dd>
<dt>± desviación</dt><dd>Desviación estándar muestral entre los 5 escenarios del nivel (n − 1).</dd>
</dl></section>""")
    partes.append("</main></body></html>")
    return "\n".join(partes)
