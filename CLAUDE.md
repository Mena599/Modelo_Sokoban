# Integradora: Sokoban con búsqueda y restricciones

Guía de contexto para Claude Code. Léela completa antes de tocar código.

## Qué es el proyecto

Proyecto integrador del curso Fundamentos de Inteligencia Artificial (UTEZ, grupo 7B, docente Virna Viridiana Vela Rincón). Equipo de 6: Israel, Monica, Evelyn (ver nota de nombre abajo), Naoly, Beto y Yoseline.

Problema: reacomodo de cajas en un almacén (tipo Sokoban). Un montacargas solo puede empujar cajas, nunca jalarlas, y no atraviesa paredes ni cajas. Hay que llevar todas las cajas a sus destinos con la menor cantidad de movimientos.

Roles de desarrollo: Israel y Monica. El resto escribe documentación, experimentos y presentación.

## Entregables (de la actividad)

1. **Interfaz gráfica interactiva:** elegir algoritmo, cargar escenarios sin editar código, dibujar el tablero, animar la exploración (por revisar, revisados, descartados), marcar la ruta final o avisar que no hay solución, y mostrar métricas. Las métricas de búsqueda y las de animación se miden por separado.
2. **Metodología y experimentos:** estructuras de datos, pseudocódigo, conexión interfaz-algoritmos, 3 niveles de dificultad, repeticiones con semilla fija, promedios y desviación estándar, tablas, gráficas y capturas.
3. **Artículo IEEE** de 5 a 6 páginas, a dos columnas.
4. **Presentación en vivo** en la Semana 15. La demo funcionando es obligatoria.

Criterios: documento 40 %, código 25 %, interfaz 20 %, presentación 15 %. En el código importa que las métricas no estén mezcladas con la animación y que el proyecto sea fácil de ejecutar.

## Stack (decidido)

- **Backend:** Python 3.11 o superior, con **Flask**. Contiene toda la lógica: modelo, poda, heurísticas, búsqueda, métricas y generación de escenarios.
- **Frontend:** HTML, CSS y JavaScript de módulos, sin framework. Solo pide datos al backend y dibuja.
- **3D:** Three.js, **vendorizado** en `frontend/vendor/three/` (sin CDN). Se usa **solo** en `escena3d.js`, para reproducir la solución final. La exploración se ve en 2D.
- **Dependencias Python:** `flask` y `pytest`, en `requirements.txt`. No se usa SciPy: con n ≤ 4 cajas, hM se resuelve probando las n! asignaciones.
- **Ejecución:** `python run.py` arranca el servidor y abre `http://localhost:5000`. Flask corre con `threaded=True`, porque una búsqueda puede durar hasta 30 s. El frontend muestra un indicador de carga mientras espera.
- **Comunicación:** JSON entre frontend y backend. No hay Web Worker.

## Modelo matemático (definido en la Fase 1, no cambiar sin consultar al equipo)

Fuente de verdad: `documents/Fase1_Modelo_Sokoban_v3.pdf`. Resumen:

- Posiciones como (fila, columna). M = paredes, L = celdas libres, F = |L| (solo el interior del tablero), D ⊆ L = destinos, n = número de cajas.
- **Estado:** s = (p, B), con p ∈ L (montacargas), B ⊆ L (cajas), |B| = n, p ∉ B.
- **Estado inicial:** s₀ = (p₀, B₀), leído del escenario.
- **Meta:** B = D (la posición del montacargas no importa).
- **Acciones:** cuatro direcciones d. Sea q = p + d.
  - Caminar: si q ∈ L y q ∉ B, el sucesor es (q, B).
  - Empujar: si q ∈ B, r = q + d ∈ L y r ∉ B, el sucesor es (q, (B \ {q}) ∪ {r}).
- **Costo:** 1 por acción. El costo de la solución es el número de movimientos. Se reportan también los empujes.
- **Restricciones:** no atravesar paredes, no encimar cajas, una caja por transición, celda detrás libre para empujar, no jalar.
- **Tamaño del espacio:** |S| ≤ C(F, n) · (F − n).

### Poda de posiciones muertas (dos reglas, correctas pero incompletas)

1. **Esquina:** x ∉ D y (pared arriba o abajo) y (pared izquierda o derecha). Se evalúa solo tras un empuje.
2. **Muerte estática:** una vez por mapa, búsqueda hacia atrás desde cada destino, "jalando" una caja. Las celdas no alcanzables son muertas. Esta misma precomputación da la distancia de empuje para hE.

El bloqueo 2 × 2 queda como trabajo futuro, no se implementa en la versión medida.

### Heurísticas (admisibles y consistentes, probadas en la Fase 1)

- **hN:** suma de distancias Manhattan de cada caja a su destino más cercano. Línea base; admisible pero poco informada.
- **hM (propuesta principal):** mínimo sobre asignaciones biyectivas caja-destino de la suma de distancias Manhattan. Se prueban las n! asignaciones (n ≤ 4 en todos los experimentos).
- **hE (propuesta mejorada):** igual que hM, pero la distancia es la distancia de empuje (distE), precomputada por mapa. Si no hay asignación finita, hE = ∞ y el estado se descarta. Es admisible porque los empujes son siempre ≤ los movimientos.
- Cadena: hN ≤ hM ≤ hE ≤ h*.

## Algoritmos y configuraciones a comparar

| Config | Frontera | Garantía | Estatus |
|---|---|---|---|
| BFS | Cola FIFO | Óptima (costo uniforme) | Medida (base) |
| A* + hN | Cola de prioridad por f = g + h | Óptima | Medida (comparación) |
| A* + hM + esquinas | Cola de prioridad por f | Óptima | Medida (propuesta) |
| A* + hE + esquinas + estática | Cola de prioridad por f | Óptima | Medida (mejorada) |
| DFS | Pila, con visitados | No óptima | Referencia; no se mide |

Cada regla de poda es un interruptor independiente. La comparación de podas se hace activando y desactivando cada una.

**Orden fijo de las podas:** esquina → muerte estática → h = ∞. Así un estado con una caja en celda muerta se cuenta en una sola regla, y los descartes son reproducibles.

Pseudocódigo de referencia: Algoritmo 1 del PDF (A* con poda y registro de eventos). BFS usa el mismo esqueleto cambiando la cola.

## Métricas por corrida

- Tiempo de búsqueda en ms (`time.perf_counter`, solo el algoritmo).
- Tiempo de animación. Nunca se suma al anterior.
- Costo y empujes.
- Nodos expandidos y generados.
- Memoria máxima: máximo de |frontera| + |expandidos|.
- Penetrancia P = ℓ / N, con ℓ la longitud de la solución y N los nodos generados (definición de Korf y Nilsson). Vale 1 si todo nodo generado pertenece a la solución.
- Descartados por cada regla de poda o por h = ∞.
- Resultado: solución, sin solución, o límite alcanzado (tiempo o memoria).

No se calcula la ramificación efectiva b* ni la ramificación promedio (se quitaron).

Cada ejecución corre dos veces: una **corrida de medición** sin registro (produce las métricas) y una **corrida de visualización** que genera un registro de eventos (EXPANDIR, FRONTERA, DESCARTAR). En el nivel difícil el registro guarda uno de cada k estados, y la interfaz avisa cuando recorta. La API devuelve ambos resultados por separado.

## Interfaz de exploración (decisión tomada)

En lugar de un mapa de calor, la interfaz muestra:
- El tablero del estado que se está expandiendo.
- Una gráfica del tamaño de la frontera a lo largo del tiempo.
- Contadores de por revisar, revisados y descartados.

## Escenarios y experimentos

| Nivel | Tablero | Cajas | Paredes internas | Tirones K | Escenarios | Semillas |
|---|---|---|---|---|---|---|
| Fácil | 5 × 5 | 1 a 2 | 0 a 1 | 4 | 2 a mano + 3 generados | 101–103 |
| Medio | 6 × 6 | 2 a 3 | 2 a 4 | 8 | 2 a mano + 3 generados | 201–203 |
| Difícil | 7 × 7 | 3 a 4 | 4 a 8 | 12 | 2 a mano + 3 generados | 301–303 |

Cotas de |S| (con F = celdas del interior): fácil ≤ 252; medio ≤ 7 280; difícil ≤ 265 650.

- **Generación reproducible:** se parte de la meta y se aplican hasta K tirones (empujes al revés) al azar con semilla fija. **K es un máximo** (decisión del equipo, 5 de diciembre de 2026): si ya no hay ningún tirón posible, el generador se detiene. En el interior de 3 × 3 cada tirón acerca la caja al centro y desde ahí no se puede jalar, así que K = 4 exacto es imposible. Falta reflejarlo en la sección 7 del PDF. La solución existe por construcción. Se descartan mapas desconectados y los que no alcanzan el mínimo de empujes de su nivel (fácil ≥ 2, medio ≥ 4, difícil ≥ 6), medidos con la solución óptima de BFS.
- **Mapas a mano:** deben pasar por el solucionador en las pruebas, para confirmar que tienen solución.
- **Repeticiones:** una corrida de calentamiento descartada y R = 5 repeticiones de tiempo. Los algoritmos son deterministas, así que la dispersión de nodos, costo y memoria se calcula entre los 5 escenarios de cada nivel. Si el calentamiento alcanza el límite, no se repite y se registra como "límite alcanzado".
- **Límites:** 30 s por corrida y 300 000 estados en memoria. El segundo valor cubre todo el nivel difícil. Son provisionales: se confirman con una corrida piloto. La corrida de visualización tiene un límite de tiempo más bajo.
- **Carga:** se estimará con la corrida piloto, porque depende de cuántos estados expande BFS en el nivel difícil.
- **Salidas:** tablas de promedio ± desviación estándar por nivel, reducción de nodos frente a BFS, gráfica de nodos expandidos en escala logarítmica, efecto de cada poda (activada y desactivada) y capturas de la interfaz.

Formato de escenarios (texto estándar de Sokoban): `#` pared, `$` caja, `.` destino, `@` montacargas, `*` caja en destino.

## Estructura del proyecto

```
Integradora_Sokoban/
├── README.md
├── CLAUDE.md                 # este archivo, en la raíz para que Claude Code lo cargue
├── requirements.txt          # flask, pytest
├── run.py                    # arranca Flask y abre el navegador
│
├── backend/                  # Python: lógica y API
│   ├── app.py                # Flask: crea la app y registra rutas
│   ├── api/
│   │   ├── escenarios.py     # GET lista y detalle de escenarios
│   │   └── busqueda.py       # POST ejecutar: medición y registro
│   ├── nucleo/               # lógica pura, sin Flask ni HTML
│   │   ├── modelo.py         # estado, sucesores, meta
│   │   ├── codificacion.py   # estado <-> entero en base F
│   │   ├── poda.py           # esquinas y muerte estática
│   │   ├── distancias.py     # distancia de empuje por mapa
│   │   ├── heuristicas.py    # hN, hM, hE
│   │   ├── estructuras.py    # cola FIFO y cola de prioridad
│   │   ├── busqueda.py       # BFS y A* con registro opcional
│   │   └── metricas.py       # cronómetro y estadísticas
│   ├── escenarios/
│   │   ├── cargador.py       # lee el formato # $ . @ *
│   │   ├── generador.py      # tirones inversos con semilla
│   │   └── datos/            # 15 mapas: facil/, medio/, dificil/
│   └── experimentos/
│       ├── correr.py         # calentamiento, R = 5, límites
│       └── exportar.py       # CSV para la documentación
│
├── frontend/                 # HTML, CSS y JavaScript
│   ├── index.html
│   ├── css/
│   │   └── estilo.css
│   ├── js/
│   │   ├── main.js           # arranque y controles
│   │   ├── api.js            # llamadas al backend
│   │   ├── tablero2d.js      # tablero del estado expandido
│   │   ├── reproductor.js    # reproduce el registro de eventos
│   │   ├── panelMetricas.js  # métricas de búsqueda y de animación
│   │   ├── graficaFrontera.js
│   │   └── escena3d.js       # Three.js: solo la solución final
│   └── vendor/
│       └── three/            # three.module.js y licencia MIT, copiados localmente
│
├── tests/                    # pytest, sin levantar el servidor
│   ├── test_modelo.py
│   ├── test_poda.py
│   ├── test_heuristicas.py   # admisibilidad contra BFS
│   ├── test_busqueda.py
│   └── test_escenarios.py
│
└── documents/
    ├── Fase1_Modelo_Sokoban_v3.pdf
    ├── capturas/
    └── resultados/           # CSV de los experimentos
```

**Reglas de separación:**
- `backend/nucleo/` no importa Flask ni nada del frontend. Se prueba con pytest sin servidor.
- El frontend no contiene lógica de búsqueda. Solo pide datos y dibuja.
- `escenarios/datos/` guarda los mapas como archivos de texto, para cargarlos sin editar código.

Estado serializado como un solo entero: posición del montacargas y posiciones de las cajas ordenadas, en base F.

## Orden de trabajo sugerido

1. Crear la estructura de carpetas, `requirements.txt` y el README (el repo ya existe con un commit). Mover el PDF de Fase 1 a `documents/`.
2. **`backend/nucleo/modelo.py`** y `codificacion.py`, con pruebas en `tests/test_modelo.py`: estado, sucesores (caminar y empujar), meta, validación de restricciones. Todo lo demás depende de esto.
3. `backend/escenarios/`: cargar el formato de texto y los 15 mapas. Después el generador con semilla. Verificar que los mapas a mano tienen solución.
4. `backend/nucleo/busqueda.py` con BFS, y `estructuras.py` (FIFO y montículo).
5. A* con hN, y después hM.
6. Poda en `poda.py`: esquinas y muerte estática, cada una como interruptor.
7. hE en `distancias.py` y `heuristicas.py`.
8. `metricas.py` y la separación entre corrida de medición y de visualización.
9. `backend/api/` con Flask (`threaded=True`) y `run.py`.
10. Frontend: selector de algoritmo y escenario, tablero del estado expandido, gráfica de frontera, reproductor, paneles, indicador de carga y escena 3D al final.
11. Corrida piloto para confirmar los límites de 30 s y 300 000 estados.
12. Experimentos reproducibles y exportación de tablas en CSV en `backend/experimentos/`.

## Reglas para trabajar en este repo

- No cambiar las definiciones matemáticas del PDF sin consultar al equipo. Si una implementación las contradice, señalarlo.
- Nada de números a mano: los resultados salen de código reproducible.
- Métricas y animación siempre separadas.
- Cada heurística debe tener una prueba que compruebe admisibilidad en escenarios pequeños, comparando contra la solución óptima de BFS.
- Escribir pruebas antes de conectar la interfaz.
- Three.js se usa solo para la solución final. No agregar escenas 3D para la exploración.
- Si algo del modelo no se puede implementar tal cual, documentarlo en el PDF o en este archivo y consultar.

## Estado actual

- Fase 1 (modelo y diseño): documento versión 3 (`documents/Fase1_Modelo_Sokoban_v3.pdf`), aprobado por el equipo. Incluye tableros 5 × 5, 6 × 6 y 7 × 7, mínimo de empujes por nivel, penetrancia y orden fijo de las podas.
- Repo `Modelo_Sokoban`: creado en GitHub (cuenta Mena599, privado).
- Código: pasos 1, 2 y 3 hechos. Estructura de carpetas, `requirements.txt`, `pytest.ini` (pone la raíz en el path), `nucleo/modelo.py`, `nucleo/codificacion.py`, `escenarios/cargador.py` y `escenarios/generador.py`. Los 15 mapas están en `escenarios/datos/` (`mano_1`, `mano_2` y `generado_<semilla>` por nivel). Los generados se rehacen con `python -m backend.escenarios.generador`, y una prueba verifica que coinciden con los archivos.
- Paso 4 hecho. `nucleo/estructuras.py`: `ColaFIFO`, `Pila` y `ColaPrioridad` (montículo con desempate por orden de llegada). `nucleo/busqueda.py`: un solo esqueleto `buscar(mapa, inicial, heuristica, podas, limite_tiempo_s, limite_estados, registro)`; sin heurística es BFS (FIFO), con heurística es A* (prioridad (g + h, h)). Devuelve `Resultado` con resultado, camino, expandidos, generados, memoria_max, descartados por regla, tiempo_ms, costo, empujes y penetrancia.
- Convenciones del esqueleto: prueba de meta al sacar de la frontera (igual en BFS y A*); la meta no cuenta como expandida; las podas son pares `(nombre, función(sucesor) -> bool)`, se evalúan solo tras un empuje y en el orden recibido, y luego h = ∞; cada estado descartado se cuenta una vez. Con `registro=None` no se registra nada; si es una lista, recibe tuplas `(tipo, código, regla)` con tipo `expandir`, `frontera` o `descartar`.
- Dato de la corrida piloto preliminar: BFS resuelve los 15 escenarios en ≤ 32 ms y ≤ 9 402 expandidos (el máximo es dificil/mano_2). Los límites de 30 s y 300 000 estados no se alcanzan.
- Siguiente: paso 5 (A* con hN y hM en `heuristicas.py`).
- Convenciones del núcleo: las celdas libres L se numeran 0..F-1 en orden de fila y columna; un estado es `Estado(montacargas, cajas)` con índices y cajas ordenadas; `mapa.vecino[i][d]` da la celda vecina o -1 (pared). Orden fijo de direcciones: arriba, abajo, izquierda, derecha.
- Documento de reparto de tareas: Google Doc "Reparto de tareas: Integradora".
- Faltan en el artículo: resumen y palabras clave, objetivos, conclusiones y trabajo futuro, revisión de literatura breve, y el formato de dos columnas.

## Nota

Hay una diferencia de ortografía en el nombre de una integrante: "Elvelyn" en las conversaciones y "Evelyn" en el PDF del equipo. Confirmar antes de usarlo en documentos finales.
