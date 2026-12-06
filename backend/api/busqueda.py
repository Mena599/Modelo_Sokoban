"""Rutas de búsqueda: configuraciones disponibles y ejecución.

POST /api/ejecutar hace las dos corridas de la sección 6 del PDF y las devuelve
por separado:
- "medicion": métricas de la corrida sin registro (las que se reportan);
- "visualizacion": pasos y solución de la corrida con registro (para animar).
El tiempo de animación lo mide el navegador y nunca se suma al de búsqueda.

Cuerpo JSON:
    {
      "escenario": "facil/1_destinos_cercanos"  # o bien "texto": "#####\\n#@$.#\\n#####"
      "configuracion": "astar_hE_esq_est"    # o {"algoritmo", "heuristica", "esquina", "estatica"}
      "max_pasos": 2000                      # opcional
    }
"""

from __future__ import annotations

from flask import Blueprint, abort, jsonify, request

from backend.escenarios.cargador import cargar_texto
from backend.nucleo.busqueda import ALGORITMOS, CON_HEURISTICA
from backend.nucleo.ejecucion import (
    CONFIGURACIONES,
    MAX_PASOS,
    REFERENCIA,
    Configuracion,
    configuracion_personalizada,
    corrida_medicion,
    corrida_visualizacion,
)
from backend.nucleo.heuristicas import HEURISTICAS
from backend.nucleo.metricas import resultado_a_dict

from .escenarios import cargar_por_id, tablero_a_dict

bp = Blueprint("busqueda", __name__, url_prefix="/api")

MAX_TEXTO = 2_000        # caracteres de un mapa pegado
MAX_LADO = 20            # filas o columnas de un mapa pegado
MAX_PASOS_PERMITIDO = 20_000


def config_a_dict(c: Configuracion) -> dict:
    return {"clave": c.clave, "etiqueta": c.etiqueta, "algoritmo": c.algoritmo,
            "heuristica": c.heuristica, "esquina": c.esquina, "estatica": c.estatica, "medida": c.medida}


@bp.get("/configuraciones")
def configuraciones():
    return jsonify({
        "medidas": [config_a_dict(c) for c in CONFIGURACIONES.values()],
        "referencia": [config_a_dict(c) for c in REFERENCIA.values()],
        "opciones": {
            "algoritmos": list(ALGORITMOS),
            "con_heuristica": sorted(CON_HEURISTICA),
            "heuristicas": list(HEURISTICAS),
            "podas": ["esquina", "estatica"],
        },
        "max_pasos": MAX_PASOS,
    })


def _leer_configuracion(valor) -> Configuracion:
    if isinstance(valor, str):
        c = CONFIGURACIONES.get(valor) or REFERENCIA.get(valor)
        if c is None:
            raise ValueError(f"Configuración desconocida: {valor}")
        return c
    if isinstance(valor, dict):
        return configuracion_personalizada(
            valor.get("algoritmo", ""), valor.get("heuristica"),
            bool(valor.get("esquina", False)), bool(valor.get("estatica", False)))
    raise ValueError("Falta 'configuracion' (clave o diccionario).")


def _leer_escenario(cuerpo: dict):
    if "escenario" in cuerpo:
        esc = cargar_por_id(str(cuerpo["escenario"]))
        if esc is None:
            abort(404, description=f"No existe el escenario {cuerpo['escenario']}.")
        return esc, str(cuerpo["escenario"])
    texto = cuerpo.get("texto")
    if not isinstance(texto, str):
        raise ValueError("Falta 'escenario' o 'texto'.")
    if len(texto) > MAX_TEXTO:
        raise ValueError(f"El mapa tiene más de {MAX_TEXTO} caracteres.")
    renglones = [r for r in texto.splitlines() if r.strip()]
    if len(renglones) > MAX_LADO or any(len(r) > MAX_LADO for r in renglones):
        raise ValueError(f"El mapa pasa de {MAX_LADO} × {MAX_LADO}.")
    return cargar_texto(texto, "personalizado"), None


@bp.post("/ejecutar")
def ejecutar():
    cuerpo = request.get_json(silent=True)
    if not isinstance(cuerpo, dict):
        raise ValueError("El cuerpo debe ser un objeto JSON.")
    esc, identificador = _leer_escenario(cuerpo)
    config = _leer_configuracion(cuerpo.get("configuracion"))
    max_pasos = cuerpo.get("max_pasos", MAX_PASOS)
    if not isinstance(max_pasos, int) or not 1 <= max_pasos <= MAX_PASOS_PERMITIDO:
        raise ValueError(f"'max_pasos' debe ser un entero entre 1 y {MAX_PASOS_PERMITIDO}.")

    m, s = esc.mapa, esc.inicial
    medicion = corrida_medicion(config, m, s)
    vis = corrida_visualizacion(config, m, s, max_pasos=max_pasos)

    tablero = tablero_a_dict(esc)
    tablero["id"] = identificador
    return jsonify({
        "escenario": tablero,
        "configuracion": config_a_dict(config),
        "medicion": resultado_a_dict(medicion),
        "visualizacion": {
            "resultado": vis.resultado,
            "k": vis.k,
            "recortado": vis.recortado,
            "total_pasos": vis.total_pasos,
            "pasos": [p._asdict() for p in vis.pasos],
            "camino": vis.camino,
            "traza": vis.traza,
        },
    })
