# Sokoban con búsqueda y restricciones

Proyecto integrador de Fundamentos de Inteligencia Artificial (UTEZ, 7B).

Un montacargas que solo puede empujar cajas debe dejarlas todas en sus destinos con la menor cantidad de movimientos. Se comparan BFS y A* con tres heurísticas (hN, hM, hE) y dos reglas de poda (esquinas y muerte estática).

El modelo matemático está en [documents/Fase1_Modelo_Sokoban_v3.pdf](documents/Fase1_Modelo_Sokoban_v3.pdf).

## Requisitos

- Python 3.11 o superior

## Instalación

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## Pruebas

```bash
pytest
```

## Ejecución

```bash
python run.py
```

Arranca el servidor y abre `http://localhost:5000`.

Opciones: `python run.py --puerto 8000` y `python run.py --sin-navegador`.

## Uso de la interfaz

1. Elige un mapa (agrupados por nivel) o "Pegar un mapa en texto…" para escribir uno con `# $ . @ *`.
2. Elige una configuración: las 4 que se miden, DFS de referencia o una personalizada (algoritmo, heurística y podas).
3. Pulsa **Ejecutar búsqueda**. Primero se anima la exploración (tablero del estado expandido, contadores y gráfica de la frontera) y luego la ruta final.
4. Con los botones y la barra se pausa, se avanza paso a paso o se salta al final. Si hay solución, **Ver solución en 3D** la reproduce con Three.js.

Debajo del tablero, la **traza de la búsqueda** muestra por paso el nodo actual (g, h, f), la lista abierta, la lista cerrada y, al final, la ruta y su costo. Al hacer clic en una fila, el tablero va a ese paso.

Las métricas de búsqueda (corrida de medición, en Python) y las de animación (en el navegador) se muestran en paneles separados.

Parámetros de URL útiles para capturas: `?escenario=dificil/3_tres_cajas&config=astar_hE_esq_est&auto=1` ejecuta al abrir; `&fin=1` salta al final; `&vista=3d` abre la escena 3D; `&velocidad=0..100` fija la velocidad; `&paso=N` se detiene en ese paso de la exploración.

Los mapas se llaman por número (1 = el más fácil de su nivel) y una descripción, por ejemplo `dificil/3_tres_cajas`. El grupo **Demostración** trae un mapa sin solución (`demo/caja_contra_la_pared`) para mostrar ese aviso en vivo.

## Corrida piloto

```bash
python -m backend.experimentos.piloto
```

Corre las configuraciones de los experimentos en los 15 mapas, comprueba que no se alcanzan los límites (30 s y 300 000 estados) y escribe `documents/resultados/piloto.csv`. Tarda unos 12 s.

## Experimentos

```bash
python -m backend.experimentos.correr
```

Corre 16 configuraciones en los 15 mapas (calentamiento + 5 repeticiones, unos 5 s) y escribe en `documents/resultados/`: `corridas.csv` (datos crudos), `tabla_principal.csv`, `reduccion_vs_bfs.csv`, `efecto_podas.csv`, `grafica_expandidos.svg`, `grafica_tiempo.svg` `resumen.md` (las tablas en Markdown) y **`tablas.html`**, el reporte legible para mostrar: tablas con unidades, promedio ± desviación, mejor valor resaltado, gráficas y glosario. Se abre con doble clic, se imprime a PDF con Ctrl + P y sus tablas se copian a Word o Excel. Los CSV llevan BOM para que Excel muestre bien los acentos. Para regenerar solo las tablas: `python -m backend.experimentos.exportar` (cerrar antes los CSV si están abiertos en Excel, que los bloquea).

## API

| Ruta | Qué hace |
|---|---|
| `GET /api/escenarios` | Lista de mapas por nivel |
| `GET /api/escenarios/<nivel>/<nombre>` | Tablero de un mapa |
| `GET /api/configuraciones` | Configuraciones de la Tabla 3, DFS y opciones |
| `POST /api/ejecutar` | Corrida de medición y de visualización, por separado |

Ejemplo de cuerpo para `POST /api/ejecutar`:

```json
{"escenario": "dificil/3_tres_cajas", "configuracion": "astar_hE_esq_est"}
```

En lugar de `escenario` se puede mandar `"texto"` con un mapa en el formato de abajo, y en lugar de una clave, `"configuracion": {"algoritmo": "astar", "heuristica": "hM", "esquina": false, "estatica": true}`.

## Estructura

- `backend/nucleo/`: lógica pura (modelo, poda, heurísticas, búsqueda, métricas). No depende de Flask.
- `backend/escenarios/`: carga de mapas y generador con semilla. Los mapas están en `datos/`.
- `backend/api/`: rutas de Flask.
- `backend/experimentos/`: corridas reproducibles y exportación a CSV.
- `frontend/`: interfaz en HTML, CSS y JavaScript.
- `tests/`: pruebas con pytest.
- `documents/`: documento de la Fase 1, capturas y resultados.

## Formato de escenarios

| Símbolo | Significado |
|---|---|
| `#` | pared |
| `$` | caja |
| `.` | destino |
| `@` | montacargas |
| `*` | caja en destino |
| `+` | montacargas en destino |
| espacio | celda libre |
