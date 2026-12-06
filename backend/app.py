"""Aplicación Flask: sirve el frontend y registra las rutas de la API."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, send_from_directory
from werkzeug.exceptions import HTTPException

from .api import busqueda, escenarios

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


def crear_app() -> Flask:
    app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")
    app.json.ensure_ascii = False  # acentos legibles en las respuestas
    app.json.sort_keys = False

    app.register_blueprint(escenarios.bp)
    app.register_blueprint(busqueda.bp)

    @app.get("/")
    def inicio():
        return send_from_directory(FRONTEND, "index.html")

    @app.errorhandler(ValueError)
    def datos_invalidos(e: ValueError):
        return jsonify({"error": str(e)}), 400

    @app.errorhandler(HTTPException)
    def error_http(e: HTTPException):
        return jsonify({"error": e.description}), e.code

    return app
