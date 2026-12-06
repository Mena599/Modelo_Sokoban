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

Arranca el servidor y abre `http://localhost:5000`. (La interfaz aún está en desarrollo.)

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
