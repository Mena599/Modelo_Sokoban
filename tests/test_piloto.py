"""Prueba rápida de la corrida piloto (paso 11), solo con el nivel fácil."""

import csv

from backend.experimentos.piloto import configuraciones_piloto, correr, resumen
from backend.nucleo.ejecucion import CONFIGURACIONES


def test_configuraciones_del_piloto():
    claves = [c.clave for c in configuraciones_piloto()]
    assert len(claves) == len(set(claves))
    assert set(CONFIGURACIONES) <= set(claves)          # las 4 de la Tabla 3
    assert "dfs" in claves                               # referencia
    assert {"bfs_esq", "bfs_est", "astar_hE", "astar_hM_esq_est"} <= set(claves)  # combinaciones de poda


def test_piloto_facil(tmp_path):
    salida = tmp_path / "piloto.csv"
    filas = correr(niveles=("facil",), repeticiones=1, salida=salida, mostrar=lambda *_: None)
    assert len(filas) == 5 * len(configuraciones_piloto())
    for f in filas:
        assert f["resultado"] == f["resultado_visualizacion"] == "solucion"
        assert f["alcanzables"] <= f["cota_espacio"]
        if f["configuracion"] in ("bfs", "dfs"):
            # Sin reaperturas, frontera + cerrados son estados distintos.
            assert f["memoria_max"] <= f["alcanzables"]
    with salida.open(encoding="utf-8-sig") as fh:
        assert len(list(csv.DictReader(fh))) == len(filas)
    assert "Límites alcanzados: 0." in resumen(filas)
