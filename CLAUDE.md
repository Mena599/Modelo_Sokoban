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

Solo se implementan los algoritmos de esta tabla. La búsqueda voraz (GBFS) y Hill Climbing de los cuadernos de clase en `resources/` no están en el PDF ni en el plan: no se agregan (decisión del equipo, 6 de diciembre de 2026). Los cuadernos solo sirven como referencia de estilo: su A* usa la misma estructura que nuestro esqueleto (`lista_abierta` = frontera, `visitados` = cerrados, `g_costo` = g).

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

- Ramificación ("qué tan rápido se ramifica la búsqueda", lo pide la indicación de la profesora para la interfaz): **b\*** efectiva, la b que cumple N + 1 = 1 + b + … + b^d con N = generados y d = costo (Russell y Norvig; se resuelve por bisección; None si no hay solución o d = 0), y **ramificación promedio** = generados / expandidos. Se habían quitado; se regresaron el 6 de diciembre de 2026 por la rúbrica. Están en `Resultado`, en la API, en el panel de métricas y en los CSV (b* también en `resumen.md`).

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
- **Límites:** 30 s por corrida y 300 000 estados en memoria. El segundo valor cubre todo el nivel difícil. Confirmados con la corrida piloto (paso 11): ninguna corrida los alcanza. La corrida de visualización tiene un límite de tiempo más bajo (10 s).
- **Carga:** según la corrida piloto, las 4 configuraciones × 15 mapas × (1 + 5) corridas suman unos 1.5 s de búsqueda; el piloto completo (17 configuraciones) tarda unos 12 s.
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
│   │   ├── ejecucion.py      # configs de la Tabla 3, corrida de medición y de visualización
│   │   ├── traza.py          # tabla de traza (lista abierta y cerrada por paso)
│   │   └── metricas.py       # cronómetro y estadísticas
│   ├── escenarios/
│   │   ├── cargador.py       # lee el formato # $ . @ *
│   │   ├── generador.py      # tirones inversos con semilla
│   │   └── datos/            # 15 mapas: facil/, medio/, dificil/
│   └── experimentos/
│       ├── piloto.py         # corrida piloto: límites y carga (paso 11)
│       ├── correr.py         # calentamiento, R = 5, límites -> corridas.csv
│       ├── exportar.py       # tablas CSV, gráficas SVG y resumen.md
│       └── reporte.py        # tablas.html: reporte legible para la profesora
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
│   │   ├── tablaTraza.js     # tabla Paso | Nodo | Abierta | Cerrada | Ruta
│   │   └── escena3d.js       # Three.js: solo la solución final
│   └── vendor/
│       └── three/            # three.module.js y licencia MIT, copiados localmente
│
├── tests/                    # pytest, sin levantar el servidor
│   ├── espacio_completo.py   # espacio alcanzable con h* exacto (compartido)
│   ├── test_api.py           # cliente de pruebas de Flask
│   ├── test_ejecucion.py
│   ├── test_referencia.py    # DFS
│   ├── test_modelo.py
│   ├── test_poda.py
│   ├── test_heuristicas.py   # admisibilidad contra BFS
│   ├── test_busqueda.py
│   ├── test_traza.py
│   ├── test_piloto.py
│   ├── test_experimentos.py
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
- Código: pasos 1, 2 y 3 hechos. Estructura de carpetas, `requirements.txt`, `pytest.ini` (pone la raíz en el path), `nucleo/modelo.py`, `nucleo/codificacion.py`, `escenarios/cargador.py` y `escenarios/generador.py`. Los 15 mapas están en `escenarios/datos/` (nombres en `cargador.CATALOGO`; ver la tabla de equivalencias más abajo). Los generados se rehacen con `python -m backend.escenarios.generador`, y una prueba verifica que coinciden con los archivos.
- Paso 4 hecho. `nucleo/estructuras.py`: `ColaFIFO`, `Pila` y `ColaPrioridad` (montículo con desempate por orden de llegada). `nucleo/busqueda.py`: un solo esqueleto `buscar(mapa, inicial, heuristica, podas, limite_tiempo_s, limite_estados, registro)`; sin heurística es BFS (FIFO), con heurística es A* (prioridad (g + h, h)). Devuelve `Resultado` con resultado, camino, expandidos, generados, memoria_max, descartados por regla, tiempo_ms, costo, empujes y penetrancia.
- Convenciones del esqueleto: prueba de meta al sacar de la frontera (igual en BFS y A*); la meta no cuenta como expandida; las podas son pares `(nombre, función(sucesor) -> bool)`, se evalúan solo tras un empuje y en el orden recibido, y luego h = ∞; cada estado descartado se cuenta una vez. Con `registro=None` no se registra nada; si es una lista, recibe tuplas `(tipo, código, regla)` con tipo `expandir`, `frontera` o `descartar`.
- Dato de la corrida piloto preliminar: BFS resuelve los 15 escenarios en ≤ 32 ms y ≤ 9 402 expandidos (el máximo es dificil/5_cuatro_cajas_en_espejo). Los límites de 30 s y 300 000 estados no se alcanzan.
- Paso 5 hecho. `nucleo/heuristicas.py`: `crear_hN(mapa)` y `crear_hM(mapa)` devuelven funciones Estado -> número; `HEURISTICAS` las da por nombre. `_asignacion_minima(tabla, n, nombre)` sirve también para hE en el paso 7 (con la tabla de distE). A* es `buscar(mapa, inicial, heuristica=crear_hM(mapa))`.
- **Memo de heurísticas** (decisión de implementación, documentarla en el artículo): toda heurística guarda su valor por configuración de cajas, porque caminar no cambia h. No altera valores ni nodos, solo el tiempo (hM baja unas 3 veces). Se aplica igual a todas, y su tamaño no cuenta en la métrica de memoria. Cada `crear_*` empieza con memo vacío.
- `tests/test_heuristicas.py` calcula h* exacto en todo el espacio alcanzable de los 15 mapas y comprueba admisibilidad, consistencia, hN ≤ hM y que A* da el costo de BFS.
- Paso 6 hecho. `nucleo/distancias.py`: `distancias_empuje(mapa)` da la tabla distE[celda][destino] (BFS hacia atrás jalando, `math.inf` si no hay camino) y `celdas_muertas(tabla)`. Es la precomputación única con dos usos: muerte estática y hE. `nucleo/poda.py`: `crear_podas(mapa, esquina, estatica, tabla_distE=None)` devuelve la lista en el orden fijo; cada poda revisa solo la caja empujada (`suc.caja_hasta`). Pasar `tabla_distE` evita calcularla dos veces cuando también se usa hE.
- `tests/espacio_completo.py`: espacio alcanzable con h* exacto, compartido por las pruebas. `tests/test_poda.py` comprueba que ninguna regla descarta un estado con solución en los 15 mapas, que toda esquina es muerta estática y que el óptimo se conserva con las 4 combinaciones de poda.
- Hallazgo para el artículo: como toda esquina sin destino es también muerta estática, activar la regla de esquinas además de la estática no reduce nodos; solo cambia en qué regla se cuenta el descarte. Sola, la estática poda igual o más que la de esquinas (en dificil/4_fila_de_destinos, BFS: 6 139 → 2 318 con esquinas, 637 con estática).
- Paso 7 hecho. `crear_hE(mapa, tabla_distE=None)` en `heuristicas.py`; está en `HEURISTICAS`, así que las pruebas genéricas (admisibilidad, consistencia, óptimo) la cubren. Para la config mejorada se calcula `tabla = distancias_empuje(mapa)` una vez y se pasa a `crear_hE` y a `crear_podas`.
- Resultados preliminares (expandidos, dificil): BFS 147–9 402; A* + hN 54–4 764; A* + hM + esquinas 54–1 870; A* + hE + esquinas + estática 54–1 629. En dificil/4_fila_de_destinos: 6 139 → 4 764 → 1 870 → 568. El costo es igual en las 4 configs de los 15 mapas.
- Paso 8 hecho. `nucleo/ejecucion.py`: `CONFIGURACIONES` (las 4 de la Tabla 3, por clave `bfs`, `astar_hN`, `astar_hM_esq`, `astar_hE_esq_est`), `configuracion_personalizada(heuristica, esquina, estatica)`, `preparar`, `corrida_medicion` y `corrida_visualizacion`. `nucleo/metricas.py`: `Cronometro`, `promedio_y_desviacion` (muestral, n − 1), `reduccion` y `resultado_a_dict` (JSON).
- **Tiempo de búsqueda = preparación + ciclo** (decisión): `Resultado.tiempo_total_ms`. La preparación (distE, heurística, podas) se reporta aparte en `tiempo_preparacion_ms`; cuesta < 0.1 ms en estos tableros.
- **Registro compactado por pasos**: `compactar_registro` agrupa los eventos por expansión. Cada `Paso` trae el tablero expandido (coordenadas), frontera tras agregar sucesores, nuevos y descartados del paso, y acumulados. Si hay más de `MAX_PASOS` = 2 000 expansiones guarda uno de cada k (más el último); los acumulados siguen exactos. En dificil, BFS y A* + hN se recortan (k = 2 a 5). En A*, la frontera incluye entradas obsoletas (borrado perezoso), igual que la métrica de memoria.
- Límites en `ejecucion.py`: medición 30 s, visualización 10 s, 300 000 estados.
- Algoritmo de referencia DFS: `buscar(..., algoritmo="bfs" | "astar" | "dfs")`; por omisión es "astar" con heurística y "bfs" sin ella. BFS y DFS ignoran estados ya descubiertos (visitados); A* reabre con menor g. DFS mete los hijos al revés para explorar arriba, abajo, izquierda, derecha. `Configuracion` tiene `algoritmo` y `medida`; `REFERENCIA` = {`dfs`}. `configuracion_personalizada(algoritmo, heuristica, esquina, estatica)`. Pruebas en `tests/test_referencia.py`.
- Contraste útil para la presentación: DFS encuentra solución en los 15 mapas, pero con costos de hasta 100 donde el óptimo es 16 (dificil/3_tres_cajas).
- Paso 9 hecho. `backend/app.py` (`crear_app()`: sirve `frontend/` y registra la API; ValueError -> 400 con `{"error": ...}`), `backend/api/escenarios.py` (`GET /api/escenarios`, `GET /api/escenarios/<nivel>/<nombre>`; solo lee archivos que aparecen en `listar_escenarios`), `backend/api/busqueda.py` (`GET /api/configuraciones`, `POST /api/ejecutar`) y `run.py` (`--puerto`, `--sin-navegador`, `threaded=True`).
- `POST /api/ejecutar` recibe `escenario` (id `nivel/nombre`) o `texto` (mapa pegado, máx. 20 × 20 y 2 000 caracteres), y `configuracion` (clave o `{algoritmo, heuristica, esquina, estatica}`), y opcional `max_pasos`. Responde `{escenario, configuracion, medicion, visualizacion}`: `medicion` son las métricas sin registro y `visualizacion` trae `pasos`, `camino`, `k`, `recortado` y `total_pasos`. Las coordenadas van como `[fila, columna]`.
- `tests/test_api.py` usa el cliente de pruebas de Flask (sin servidor).
- Paso 10 hecho. Frontend en módulos ES sin framework: `index.html` (import map a `vendor/three/three.module.js`), `css/estilo.css`, y en `js/`: `api.js`, `tablero2d.js` (canvas), `reproductor.js` (exploración y luego ruta; velocidad logarítmica de 1 a 2 000 pasos/s), `graficaFrontera.js`, `panelMetricas.js`, `escena3d.js` y `main.js`. Three.js 0.187.0 (MIT) vendorizado con `OrbitControls.js`; `escena3d.js` se carga con import dinámico solo al pulsar "Ver solución en 3D".
- La interfaz muestra la ruta final y el botón 3D solo al terminar la exploración. El tiempo de animación se mide en el navegador, solo mientras se reproduce, y se marca si hubo saltos manuales; nunca se suma al de búsqueda. Si la corrida de visualización termina distinto que la de medición (límite de 10 s), se avisa.
- Parámetros de URL para capturas: `escenario`, `config`, `auto=1`, `fin=1`, `vista=3d`, `velocidad` (0..100). Verificado con capturas de Edge sin ventana (escritorio, ventana angosta y 3D con SwiftShader).
- Paso 11 hecho. `python -m backend.experimentos.piloto` (`--rapido` = solo fácil) escribe `documents/resultados/piloto.csv`. Corre 17 configuraciones (las 4 de la Tabla 3, las 4 combinaciones de poda de BFS, A* + hN, A* + hM y A* + hE, y DFS) en los 15 mapas: calentamiento, 3 repeticiones (mediana) y una corrida de visualización. También cuenta los estados alcanzables de cada mapa.
- Resultados del piloto: 0 límites alcanzados en 255 corridas. Peor medición: 58 ms (dificil/5_cuatro_cajas_en_espejo, BFS) = 0.19 % de 30 s. Peor visualización: 339 ms = 3.4 % de 10 s. Peor memoria: 11 443 estados = 3.8 % de 300 000. El espacio alcanzable más grande es de 64 296 estados (dificil/5_cuatro_cajas_en_espejo; cota del PDF 101 745), así que ninguna configuración puede llegar a 300 000 en estos mapas. Los límites quedan como red de seguridad, sobre todo para mapas pegados en la interfaz (hasta 20 × 20).
- Aviso para el paso 12 y el artículo: en el nivel fácil los tiempos son < 0.1 ms, cerca de la resolución y el ruido del reloj; ahí las métricas robustas son nodos y memoria. Consultar al equipo si se quiere repetir cada medición varias veces dentro del cronómetro.
- Paso 12 hecho. `python -m backend.experimentos.correr` (unos 5 s) corre 16 configuraciones (BFS, A* + hN, A* + hM y A* + hE, cada una con las 4 combinaciones de poda; incluyen las 4 de la Tabla 3, marcadas `tabla3`) en los 15 mapas: calentamiento descartado + R = 5. Comprueba que nodos, costo y memoria no cambian entre repeticiones; si el calentamiento alcanza un límite, no repite y deja los tiempos vacíos. Escribe `documents/resultados/corridas.csv` y llama a `exportar.py`, que genera `tabla_principal.csv`, `reduccion_vs_bfs.csv`, `efecto_podas.csv`, `grafica_expandidos.svg` (escala log, barra = promedio, punto = escenario; paleta categórica validada) y `resumen.md` (tablas en Markdown para el artículo). `python -m backend.experimentos.exportar` regenera las tablas sin volver a correr. Promedio ± desviación muestral entre los 5 escenarios; la reducción se calcula por escenario y luego se promedia; las filas con límite no entran en promedios (`n_limite`).
- Capturas de la interfaz en `documents/capturas/` (exploración BFS difícil, solución hM medio y hE difícil, escena 3D), tomadas con los parámetros de URL.
- Resultados (expandidos, promedio por nivel, difícil): BFS 4 333 → A* + hN 1 933 (−56 %) → A* + hM + esq 951 (−75 %) → A* + hE + esq + est 606 (−81 %). Medio: −41 %, −65 %, −73 %. Fácil: las tres A* quedan en 9.6 (−40 %). Las 16 configuraciones dan el mismo costo en los 15 mapas.
- Hallazgo para el artículo: con hE, ninguna poda reduce nodos (606 con o sin podas en difícil). hE = ∞ exactamente cuando una caja está en celda estáticamente muerta (distE = ∞ a todo destino), y toda esquina es muerta estática; las podas solo cambian en qué regla se cuenta el descarte. Con BFS, hN y hM las podas sí reducen (difícil: estática −53 %, −38 %, −35 %; esquinas −41 %, −27 %, −24 %). En el nivel fácil los tiempos (< 0.1 ms) están en el ruido del reloj: comparar por nodos.
- Tabla de traza hecha (6 de diciembre de 2026). `nucleo/traza.py`: `construir_traza(registro, mapa, algoritmo, camino, resultado, max_pasos)` y `indices_elegidos` (compartido con `compactar_registro`, así las filas son los mismos pasos que se animan). Diferencias con la especificación de abajo: recibe el registro y no los `pasos`, porque `Paso` no trae el contenido de la frontera; el nodo se escribe `M(f,c) B{…}` (M = montacargas, como en el tablero) en vez de `J(…)`; la lista cerrada da el total y los 5 más recientes (no todos); la ruta y el costo van en `traza.final` (flechas dobles ⇑ ⇓ ⇐ ⇒ = empuje). El evento FRONTERA del registro ahora lleva `(g, h)` (h = None sin heurística); solo existe en la corrida de visualización. La lista abierta se reconstruye con un diccionario por código, así quedan fuera las entradas obsoletas, y se ordena como saldría: (f, h, llegada) en A*, llegada en BFS, al revés en DFS. Va en `visualizacion.traza` de `POST /api/ejecutar`. Frontend: `js/tablaTraza.js` (resalta el paso del reproductor, clic = ir a ese paso, la fila final aparece al terminar la exploración). Pruebas: `tests/test_traza.py`.
- Tema visual "almacén" (decisión del usuario): gris acero, amarillo de seguridad, madera y franjas de precaución. Los colores están en las variables de `estilo.css` y repetidos en `tablero2d.js`, `graficaFrontera.js` y `escena3d.js`.
- Nombres de los mapas (6 de diciembre de 2026, a pedido del usuario): número + descripción, ordenados dentro de cada nivel por nodos expandidos por BFS (1 = más fácil). El catálogo nombre → origen ("mano" o semilla) está en `cargador.CATALOGO`; el generador lo usa para saber dónde escribir cada semilla. La interfaz muestra, por ejemplo, "1 · Destinos cercanos (semilla 103)". Equivalencias con los nombres anteriores (por si el PDF o el artículo citan los viejos):

| Nivel | Antes | Ahora |
|---|---|---|
| facil | generado_103 | 1_destinos_cercanos |
| facil | mano_2 | 2_dos_cajas_y_pilar |
| facil | generado_101 | 3_destinos_apilados |
| facil | generado_102 | 4_dos_filas |
| facil | mano_1 | 5_una_caja_sala_abierta |
| medio | generado_201 | 1_tres_cajas_juntas |
| medio | mano_1 | 2_vuelta_al_bloque |
| medio | generado_203 | 3_destinos_en_esquinas |
| medio | generado_202 | 4_una_ya_en_destino |
| medio | mano_2 | 5_tres_destinos_separados |
| dificil | generado_302 | 1_dos_ya_en_destino |
| dificil | generado_303 | 2_inicio_sobre_destino |
| dificil | mano_1 | 3_tres_cajas |
| dificil | generado_301 | 4_fila_de_destinos |
| dificil | mano_2 | 5_cuatro_cajas_en_espejo |

- Mapa de demostración `datos/demo/caja_contra_la_pared.txt` (grupo "Demostración (sin solución)" en la interfaz; `listar_demos()`, fuera de los experimentos): la caja de abajo solo puede deslizarse por la pared y los destinos están arriba. BFS revisa 754 estados; A* + hM, 348; A* + hE lo detecta en el estado inicial (h = ∞) sin expandir nada.
- La traza tiene una columna de descartados: por fila, los sucesores eliminados y su regla, y el acumulado; si el inicial se descarta, `final.inicial_descartado` lo dice. Una prueba comprueba que suman lo de la medición.
- Reporte legible `documents/resultados/tablas.html` (`experimentos/reporte.py`, lo llama `exportar()`): Tabla 1 esfuerzo, Tabla 2 calidad y ramificación, Tabla 3 podas (familia × combinación), Tabla 4 detalle por escenario, gráficas en línea y glosario; mejor valor del nivel resaltado; se imprime a PDF. Los CSV se escriben en `utf-8-sig` (BOM) para Excel; `leer_corridas` lee con `utf-8-sig`.
- Gráfica de tiempo `grafica_tiempo.svg` (misma función que la de nodos, `grafica_barras_log`). El costo no se grafica porque es igual en las 4 configuraciones; `resumen.md` lo explica.
- Parámetro de URL nuevo: `paso=N` (con `auto=1`) detiene la animación en el paso N; útil para capturas de la traza.
- Capturas en `documents/capturas/`: exploración BFS, solución hM (medio) y hE (difícil), escena 3D, mapa sin solución con BFS y traza con descartados.
- Convenciones del núcleo: las celdas libres L se numeran 0..F-1 en orden de fila y columna; un estado es `Estado(montacargas, cajas)` con índices y cajas ordenadas; `mapa.vecino[i][d]` da la celda vecina o -1 (pared). Orden fijo de direcciones: arriba, abajo, izquierda, derecha.
- Documento de reparto de tareas: Google Doc "Reparto de tareas: Integradora".
- Faltan en el artículo: resumen y palabras clave, objetivos, conclusiones y trabajo futuro, revisión de literatura breve, y el formato de dos columnas.

## Nota

Hay una diferencia de ortografía en el nombre de una integrante: "Elvelyn" en las conversaciones y "Evelyn" en el PDF del equipo. Confirmar antes de usarlo en documentos finales.

## Tabla de traza en el frontend (hecha; especificación original)

Agregar una tabla debajo del tablero, como la de clase, con columnas: **Paso | Nodo actual | Lista abierta | Lista cerrada | Ruta final y costo**. Es solo presentación: no cambia ninguna métrica de la corrida de medición.

- **Fuente de datos:** los `pasos` de la corrida de visualización (`Paso` en `nucleo/busqueda.py`). Cada paso es una expansión. El nodo actual es el tablero expandido. La lista cerrada son los nodos de los pasos anteriores. La lista abierta es la frontera tras agregar los sucesores.
- **Backend:** `backend/nucleo/traza.py` con `construir_traza(pasos, camino, costo)`. Cada fila tiene: paso, nodo en formato compacto (por ejemplo `J(2,1) B{(1,2)}`), g, h, f, lista_abierta (los 10 de menor f, con "y N más" si hay más) y lista_cerrada.
  - Filtrar de la lista abierta las entradas obsoletas (estados ya cerrados o con un g mayor al mejor conocido), porque A* usa borrado perezoso.
  - La última fila tiene el camino como movimientos (↑ ↓ ← →, marcando empujes) y el costo total. Si no hay camino, dice "Sin solución".
  - Si el registro está recortado (`recortado`), cada fila lo indica para que el frontend muestre el aviso.
  - Si `Paso` no trae g, h y f de cada nodo de la frontera, agregarlos en `busqueda.py`. Son datos de la búsqueda, no del frontend.
  - Incluir la traza en el campo `visualizacion` de la respuesta de `POST /api/ejecutar`.
- **Frontend:** `frontend/js/tablaTraza.js` solo dibuja la tabla. Va en `index.html`, debajo del tablero, con estilos en `estilo.css`: fuente monoespaciada y scroll si hay muchas filas. Resalta la fila del paso que muestra el reproductor, y al hacer clic en una fila el tablero se posiciona en ese paso.
- **Pruebas:** `tests/test_traza.py` con un mapa pequeño:
  - Número de filas igual al de expansiones.
  - Lista abierta sin obsoletos y ordenada por f.
  - Lista cerrada creciente.
  - Costo de la última fila igual al de BFS.
  - Caso sin solución.
  - Que la traza no cambie las métricas de la corrida de medición.
- **Aceptación:** en `medio/2_vuelta_al_bloque` el costo final coincide con BFS. `pytest` pasa. En `dificil` la página no se traba: la tabla tiene scroll y muestra solo los pasos guardados.

Antes de programar, indicar qué archivos se van a tocar y esperar confirmación.
