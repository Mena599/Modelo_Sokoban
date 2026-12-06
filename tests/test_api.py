"""Pruebas de la API con el cliente de pruebas de Flask (no levanta el servidor)."""

import json

import pytest

from backend.app import crear_app
from backend.nucleo.ejecucion import CONFIGURACIONES

FIGURA_1 = "#####\n# $.#\n#@  #\n#####"


@pytest.fixture(scope="module")
def cliente():
    app = crear_app()
    app.testing = True
    return app.test_client()


def ejecutar(cliente, **cuerpo):
    return cliente.post("/api/ejecutar", json=cuerpo)


# --- Escenarios ---------------------------------------------------------------------

def test_lista_de_escenarios(cliente):
    r = cliente.get("/api/escenarios")
    assert r.status_code == 200
    datos = r.get_json()
    assert list(datos) == ["facil", "medio", "dificil", "demo"]
    assert sum(len(datos[n]) for n in ("facil", "medio", "dificil")) == 15
    assert datos["facil"][0] == {"id": "facil/1_destinos_cercanos", "nivel": "facil",
                                 "nombre": "1_destinos_cercanos", "origen": 103}
    assert datos["demo"] == [{"id": "demo/caja_contra_la_pared", "nivel": "demo",
                              "nombre": "caja_contra_la_pared", "origen": None}]


def test_detalle_de_escenario(cliente):
    r = cliente.get("/api/escenarios/facil/5_una_caja_sala_abierta")
    assert r.status_code == 200
    d = r.get_json()
    assert (d["id"], d["filas"], d["columnas"], d["n_cajas"]) == ("facil/5_una_caja_sala_abierta", 5, 5, 1)
    assert d["montacargas"] == [3, 3]
    assert d["cajas"] == [[2, 2]]
    assert d["destinos"] == [[1, 1]]
    assert [0, 0] in d["paredes"] and [2, 2] not in d["paredes"]
    assert d["texto"].startswith("#####")


@pytest.mark.parametrize("ruta", [
    "/api/escenarios/facil/no_existe",
    "/api/escenarios/imposible/1_destinos_cercanos",
    "/api/escenarios/..%2F..%2Frun/py",
])
def test_escenario_inexistente(cliente, ruta):
    r = cliente.get(ruta)
    assert r.status_code == 404
    assert "error" in r.get_json()


# --- Configuraciones -------------------------------------------------------------------

def test_configuraciones(cliente):
    d = cliente.get("/api/configuraciones").get_json()
    assert [c["clave"] for c in d["medidas"]] == list(CONFIGURACIONES)
    assert [c["clave"] for c in d["referencia"]] == ["dfs"]
    assert d["opciones"]["algoritmos"] == ["bfs", "astar", "dfs"]
    assert d["opciones"]["heuristicas"] == ["hN", "hM", "hE"]


# --- Ejecutar ------------------------------------------------------------------------

@pytest.mark.parametrize("clave", list(CONFIGURACIONES) + ["dfs"])
def test_ejecutar_cada_configuracion(cliente, clave):
    r = ejecutar(cliente, escenario="medio/2_vuelta_al_bloque", configuracion=clave)
    assert r.status_code == 200
    d = r.get_json()
    assert d["configuracion"]["clave"] == clave
    med, vis = d["medicion"], d["visualizacion"]
    assert med["resultado"] == vis["resultado"] == "solucion"
    # Las dos corridas van separadas y exploran lo mismo.
    assert vis["total_pasos"] == med["expandidos"]
    assert len(vis["camino"]) == med["costo"]
    assert "tiempo_busqueda_ms" in med and "tiempo_busqueda_ms" not in vis
    if clave != "dfs":
        assert med["costo"] == 32


def test_ejecutar_respuesta_completa(cliente):
    d = ejecutar(cliente, escenario="facil/5_una_caja_sala_abierta", configuracion="bfs").get_json()
    assert d["escenario"]["id"] == "facil/5_una_caja_sala_abierta"
    paso = d["visualizacion"]["pasos"][0]
    assert set(paso) == {"expandidos", "montacargas", "cajas", "frontera", "nuevos",
                         "descartados_paso", "descartados"}
    assert paso["montacargas"] == [3, 3]
    ultimo = d["visualizacion"]["camino"][-1]
    assert sorted(ultimo["cajas"]) == sorted(d["escenario"]["destinos"])
    assert set(d["visualizacion"]["camino"][0]) == {"direccion", "empuje", "montacargas", "cajas"}
    traza = d["visualizacion"]["traza"]
    assert len(traza["filas"]) == len(d["visualizacion"]["pasos"])
    assert set(traza["filas"][0]) == {"paso", "nodo", "g", "h", "f", "lista_abierta", "lista_cerrada",
                                     "descartados", "recortado"}
    assert traza["final"]["costo"] == d["medicion"]["costo"]


def test_ejecutar_configuracion_personalizada(cliente):
    d = ejecutar(cliente, escenario="dificil/3_tres_cajas",
                 configuracion={"algoritmo": "astar", "heuristica": "hM", "estatica": True}).get_json()
    assert d["configuracion"]["clave"] == "astar_hM_est"
    assert d["configuracion"]["medida"] is False
    assert set(d["medicion"]["descartados"]) == {"estatica", "h_inf"}


def test_ejecutar_mapa_pegado(cliente):
    d = ejecutar(cliente, texto=FIGURA_1, configuracion="astar_hM_esq").get_json()
    assert d["escenario"]["id"] is None
    assert d["medicion"]["costo"] == 2 and d["medicion"]["empujes"] == 1
    assert [p["direccion"] for p in d["visualizacion"]["camino"]] == ["arriba", "derecha"]


def test_ejecutar_sin_solucion(cliente):
    d = ejecutar(cliente, texto="#####\n#$ .#\n# @ #\n#####", configuracion="bfs").get_json()
    assert d["medicion"]["resultado"] == "sin_solucion"
    assert d["medicion"]["costo"] is None
    assert d["visualizacion"]["camino"] == []


def test_ejecutar_con_recorte(cliente):
    d = ejecutar(cliente, escenario="dificil/5_cuatro_cajas_en_espejo", configuracion="bfs", max_pasos=100).get_json()
    vis = d["visualizacion"]
    assert vis["recortado"] and vis["k"] > 1
    assert len(vis["pasos"]) <= 101
    assert vis["pasos"][-1]["expandidos"] == d["medicion"]["expandidos"]


def test_respuesta_es_json_con_acentos(cliente):
    r = ejecutar(cliente, escenario="facil/5_una_caja_sala_abierta", configuracion="astar_hE_esq_est")
    assert "estática" in r.get_data(as_text=True)
    json.loads(r.get_data(as_text=True))


@pytest.mark.parametrize("cuerpo,codigo", [
    ({"escenario": "facil/no_existe", "configuracion": "bfs"}, 404),
    ({"escenario": "facil/5_una_caja_sala_abierta", "configuracion": "no_existe"}, 400),
    ({"escenario": "facil/5_una_caja_sala_abierta"}, 400),
    ({"configuracion": "bfs"}, 400),
    ({"texto": "#####\n#@$ #\n#####", "configuracion": "bfs"}, 400),            # caja sin destino
    ({"texto": "#" * 30 + "\n#@$.#", "configuracion": "bfs"}, 400),            # demasiado ancho
    ({"escenario": "facil/5_una_caja_sala_abierta", "configuracion": {"algoritmo": "dfs", "heuristica": "hM"}}, 400),
    ({"escenario": "facil/5_una_caja_sala_abierta", "configuracion": "bfs", "max_pasos": 0}, 400),
    ({"escenario": "facil/5_una_caja_sala_abierta", "configuracion": "bfs", "max_pasos": "mil"}, 400),
])
def test_errores(cliente, cuerpo, codigo):
    r = ejecutar(cliente, **cuerpo)
    assert r.status_code == codigo
    assert "error" in r.get_json()


def test_cuerpo_no_json(cliente):
    r = cliente.post("/api/ejecutar", data="hola", content_type="text/plain")
    assert r.status_code == 400


# --- Frontend ------------------------------------------------------------------------

def test_sirve_la_pagina(cliente):
    r = cliente.get("/")
    assert r.status_code == 200
    assert "<html" in r.get_data(as_text=True)


def test_demo_sin_solucion(cliente):
    """El mapa de demostración avisa que no hay solución; hE lo detecta sin expandir nada."""
    bfs = ejecutar(cliente, escenario="demo/caja_contra_la_pared", configuracion="bfs").get_json()
    assert bfs["medicion"]["resultado"] == "sin_solucion" and bfs["medicion"]["expandidos"] > 0
    assert bfs["visualizacion"]["traza"]["final"]["texto"] == "Sin solución"
    he = ejecutar(cliente, escenario="demo/caja_contra_la_pared", configuracion="astar_hE_esq_est").get_json()
    assert he["medicion"]["resultado"] == "sin_solucion" and he["medicion"]["expandidos"] == 0
