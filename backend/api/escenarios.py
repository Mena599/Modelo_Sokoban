"""Rutas de escenarios: lista y detalle de los mapas de escenarios/datos/."""

from __future__ import annotations

from flask import Blueprint, abort, jsonify

from backend.escenarios.cargador import Escenario, cargar_archivo, listar_escenarios

bp = Blueprint("escenarios", __name__, url_prefix="/api/escenarios")


def tablero_a_dict(esc: Escenario) -> dict:
    """Todo lo que la interfaz necesita para dibujar el estado inicial."""
    m = esc.mapa
    return {
        "nombre": esc.nombre,
        "filas": m.filas,
        "columnas": m.columnas,
        "paredes": [[f, c] for f in range(m.filas) for c in range(m.columnas) if m.es_pared((f, c))],
        "destinos": [list(m.celda(z)) for z in m.destinos],
        "montacargas": list(m.celda(esc.inicial.montacargas)),
        "cajas": [list(m.celda(b)) for b in esc.inicial.cajas],
        "n_cajas": m.n,
        "celdas_libres": m.F,
    }


def buscar_ruta(nivel: str, nombre: str):
    """Ruta del archivo, solo si existe en la lista (evita leer fuera de datos/)."""
    for ruta in listar_escenarios().get(nivel, []):
        if ruta.stem == nombre:
            return ruta
    return None


def cargar_por_id(identificador: str) -> Escenario | None:
    """'facil/mano_1' -> Escenario, o None si no existe."""
    nivel, _, nombre = identificador.partition("/")
    ruta = buscar_ruta(nivel, nombre)
    return None if ruta is None else cargar_archivo(ruta)


@bp.get("")
def lista():
    return jsonify({
        nivel: [{"id": f"{nivel}/{r.stem}", "nivel": nivel, "nombre": r.stem} for r in rutas]
        for nivel, rutas in listar_escenarios().items()
    })


@bp.get("/<nivel>/<nombre>")
def detalle(nivel: str, nombre: str):
    ruta = buscar_ruta(nivel, nombre)
    if ruta is None:
        abort(404, description=f"No existe el escenario {nivel}/{nombre}.")
    esc = cargar_archivo(ruta)
    datos = tablero_a_dict(esc)
    datos.update({"id": f"{nivel}/{nombre}", "nivel": nivel,
                  "texto": ruta.read_text(encoding="utf-8")})
    return jsonify(datos)
