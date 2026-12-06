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

Parámetros de URL útiles para capturas: `?escenario=dificil/mano_1&config=astar_hE_esq_est&auto=1` ejecuta al abrir; `&fin=1` salta al final; `&vista=3d` abre la escena 3D; `&velocidad=0..100` fija la velocidad.

## API

| Ruta | Qué hace |
|---|---|
| `GET /api/escenarios` | Lista de mapas por nivel |
| `GET /api/escenarios/<nivel>/<nombre>` | Tablero de un mapa |
| `GET /api/configuraciones` | Configuraciones de la Tabla 3, DFS y opciones |
| `POST /api/ejecutar` | Corrida de medición y de visualización, por separado |

Ejemplo de cuerpo para `POST /api/ejecutar`:

```json
{"escenario": "dificil/mano_1", "configuracion": "astar_hE_esq_est"}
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
