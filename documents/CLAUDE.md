# Integradora: Sokoban con búsqueda y restricciones

Guía de contexto para Claude Code. Léela completa antes de tocar código.

## Qué es el proyecto

Proyecto integrador del curso Fundamentos de Inteligencia Artificial (UTEZ, grupo 7B, docente Virna Viridiana Vela Rincón). Equipo de 6: Israel, Monica, Evelyn (ver nota de nombre abajo), Naoly, Beto y Yoseline.

Problema: reacomodo de cajas en un almacén (tipo Sokoban). Un montacargas solo puede empujar cajas, nunca jalarlas, y no atraviesa paredes ni cajas. Hay que llevar todas las cajas a sus destinos con la menor cantidad de movimientos.

Roles de desarrollo: Israel y Monica. El resto escribe documentación, experimentos y presentación.

## Entregables (de la actividad)

1. **Interfaz gráfica interactiva:** elegir algoritmo o variante, cargar escenarios sin editar código, dibujar el almacén, animar la exploración (por revisar, revisados, descartados), marcar la ruta final o avisar que no hay solución, y mostrar métricas. Las métricas de búsqueda y las de animación se miden por separado.
2. **Metodología y experimentos:** estructuras de datos, pseudocódigo, conexión interfaz-algoritmos, 3 niveles de dificultad, repeticiones con semilla fija, promedios y desviación estándar, tablas, gráficas y capturas.
3. **Artículo IEEE** de 5 a 6 páginas, a dos columnas.
4. **Presentación en vivo** en la Semana 15. La demo funcionando es obligatoria.

Criterios: documento 40 %, código 25 %, interfaz 20 %, presentación 15 %. En el código importa que las métricas no estén mezcladas con la animación y que el proyecto sea fácil de ejecutar.

## Stack (decidido)

- **Backend:** Python 3.11 o superior, con **Flask**. Contiene toda la lógica: modelo, poda, heurísticas, búsqueda, métricas y generación de escenarios.
- **Frontend:** HTML, CSS y JavaScript de módulos (sin framework). Solo pide datos al backend y dibuja.
- **3D:** Three.js, **vendorizado** en `frontend/vendor/three/` (sin CDN, para que funcione sin internet). Se usa **solo** en `escena3d.js`, para reproducir la solución final. La exploración se ve en 2D.
- **Dependencias Python:** `flask`, `scipy` (para la asignación húngara en hM y hE), `pytest`. Están en `requirements.txt`.
- **Ejecución:** `python run.py` arranca el servidor y abre `http://localhost:5000` en el navegador.
- **Comunicación:** JSON entre frontend y backend. No hay Web Worker: la búsqueda corre en Python, así que el problema de `file://` ya no aplica.

## Modelo matemático (definido en la Fase 1, no cambiar sin consultar al equipo)

Fuente de verdad: `docs/Fase1_Modelo_Sokoban.pdf`. Resumen:

- Posiciones como (fila, columna). M = paredes, L = celdas libres, F = |L|, D ⊆ L = destinos, n = número de cajas.
- **Estado:** s = (p, B), con p ∈ L (montacargas), B ⊆ L (cajas), |B| = n, p ∉ B.
- **Estado inicial:** s₀ = (p₀, B₀), leído del escenario.
- **Meta:** B = D (la posición del montacargas no importa).
- **Acciones:** cuatro direcciones d. Sea q = p + d.
  - Caminar: si q ∈ L y q ∉ B, el sucesor es (q, B).
  - Empujar: si q ∈ B, r = q + d ∈ L y r ∉ B, el sucesor es (q, (B \ {q}) ∪ {r}).
- **Costo:** 1 por acción. El costo de la solución es el número de movimientos. Se reportan también los empujes por separado.
- **Restricciones:** no atravesar paredes, no encimar cajas, una caja por transición, celda detrás libre para empujar, no jalar.
- **Tamaño del espacio:** |S| ≤ C(F, n) · (F − n).

### Poda de posiciones muertas (las tres reglas son correctas, no completas)

1. **Esquina:** x ∉ D y (pared arriba o abajo) y (pared izquierda o derecha). Se evalúa solo tras un empuje.
2. **Muerte estática:** una vez por mapa, búsqueda hacia atrás desde cada destino, "jalando" una caja. Las celdas no alcanzables son muertas. Esta misma precomputación da la distancia de empuje para hE.
3. **Bloqueo 2 × 2:** si un cuadrado 2 × 2 está lleno solo de paredes y cajas, y al menos una caja no está en destino, el estado se descarta.

### Heurísticas (admisibles y consistentes, probadas en la Fase 1)

- **hN:** suma de distancias Manhattan de cada caja a su destino más cercano. Es la línea base; admisible pero poco informada.
- **hM (propuesta principal):** mínimo sobre asignaciones biyectivas caja-destino de la suma de distancias Manhattan. Con n ≤ 4 se prueban las n! asignaciones; con más cajas se usa `scipy.optimize.linear_sum_assignment`, que es el método húngaro, O(n³).
- **hE (propuesta mejorada):** igual que hM, pero la distancia es la distancia de empuje (distE), precomputada por mapa. Si no hay asignación finita, hE = ∞ y el estado se descarta.
- Cadena: hN ≤ hM ≤ hE ≤ h*.

## Algoritmos y configuraciones a comparar

| Config | Frontera | Garantía |
|---|---|---|
| BFS | Cola FIFO | Óptima (costo uniforme) |
| DFS | Pila, con visitados | Encuentra solución, no óptima |
| A* + hN | Cola de prioridad por f = g + h | Óptima |
| A* + hM + esquinas | Cola de prioridad por f | Óptima |
| A* + hE + estática + 2×2 | Cola de prioridad por f | Óptima |

Cada regla de poda es un interruptor independiente, para medir por separado cuánto aporta cada una.

Pseudocódigo de referencia: Algoritmo 1 del PDF (A* con poda y registro de eventos). BFS y DFS usan el mismo esqueleto cambiando cola o pila.

## Métricas por corrida

- Tiempo de búsqueda en ms (`time.perf_counter`, solo el algoritmo).
- Tiempo de animación. Nunca se suma al anterior.
- Costo y empujes.
- Nodos expandidos y generados.
- Memoria máxima: máximo de |frontera| + |expandidos|.
- Ramificación efectiva b*: N + 1 = 1 + b* + … + (b*)^ℓ, con N generados y ℓ la longitud de la solución.
- Descartados por cada regla de poda o por h = ∞.

Cada ejecución corre dos veces: una **corrida de medición** sin registro (produce las métricas) y una **corrida de visualización** que genera un registro de eventos (EXPANDIR, FRONTERA, DESCARTAR). La API devuelve ambos resultados por separado, y el frontend reproduce el registro a la velocidad elegida.

## Escenarios y experimentos

| Nivel | Mapa | Cajas | Paredes internas | Tirones K | Escenarios | Semillas |
|---|---|---|---|---|---|---|
| Fácil | 6 × 6 | 2 | 0 a 2 | 10 | 2 a mano + 3 generados | 101–103 |
| Medio | 8 × 8 | 3 | 4 a 6 | 20 | 2 a mano + 3 generados | 201–203 |
| Difícil | 10 × 10 | 4 | 8 a 14 | 35 | 2 a mano + 3 generados | 301–303 |

- **Generación reproducible:** se parte de la meta y se aplican K tirones (empujes al revés) al azar con semilla fija. La solución existe por construcción. Se descartan mapas desconectados o demasiado cerca de la meta.
- **Repeticiones:** una corrida de calentamiento descartada y R = 10 repeticiones de tiempo. Los algoritmos son deterministas, así que la dispersión de nodos, costo y memoria se calcula entre los 5 escenarios de cada nivel.
- **Límites:** 60 s o 2 000 000 de estados en memoria. **Estos valores son provisionales:** Python es más lento que JavaScript, así que hay que confirmarlos con una corrida piloto antes de los experimentos finales.
- **Salidas:** tablas de promedio ± desviación estándar por nivel, reducción de nodos frente a BFS, gráfica de nodos expandidos en escala logarítmica, efecto de cada poda y capturas de la interfaz.

Formato de escenarios (texto estándar de Sokoban): `#` pared, `$` caja, `.` destino, `@` montacargas, `*` caja en destino.

## Estructura del proyecto

```
Integradora_Sokoban/
├── README.md
├── CLAUDE.md
├── requirements.txt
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
│   │   ├── poda.py           # esquinas, estática, bloqueo 2x2
│   │   ├── distancias.py     # distancia de empuje por mapa
│   │   ├── heuristicas.py    # hN, hM, hE
│   │   ├── estructuras.py    # cola FIFO y cola de prioridad
│   │   ├── busqueda.py       # BFS, DFS, A* con registro opcional
│   │   └── metricas.py       # cronómetro, b*, estadísticas
│   ├── escenarios/
│   │   ├── cargador.py       # lee el formato # $ . @ *
│   │   ├── generador.py      # tirones inversos con semilla
│   │   └── datos/            # 15 mapas: facil/, medio/, dificil/
│   └── experimentos/
│       ├── correr.py         # calentamiento, R = 10, límites
│       └── exportar.py       # CSV para la documentación
│
├── frontend/                 # HTML, CSS y JavaScript
│   ├── index.html
│   ├── css/
│   │   └── estilo.css
│   ├── js/
│   │   ├── main.js           # arranque y controles
│   │   ├── api.js            # llamadas al backend
│   │   ├── tablero2d.js      # cuadrícula, colores por estado
│   │   ├── reproductor.js    # reproduce el registro de eventos
│   │   ├── panelMetricas.js  # métricas de búsqueda y de animación
│   │   ├── graficaFrontera.js
│   │   └── escena3d.js       # Three.js: solo la solución final
│   └── vendor/
│       └── three/            # three.module.js, copiado localmente
│
├── tests/                    # pytest, sin levantar el servidor
│   ├── test_modelo.py
│   ├── test_poda.py
│   ├── test_heuristicas.py   # admisibilidad contra BFS
│   ├── test_busqueda.py
│   └── test_escenarios.py
│
└── docs/
    ├── Fase1_Modelo_Sokoban.pdf
    ├── capturas/
    └── resultados/           # CSV de los experimentos
```

**Reglas de separación:**
- `backend/nucleo/` no importa Flask ni nada del frontend. Se prueba con pytest sin servidor.
- El frontend no contiene lógica de búsqueda. Solo pide datos y dibuja.
- `escenarios/datos/` guarda los mapas como archivos de texto, para cargarlos sin editar código.

Estado serializado como un solo entero: posición del montacargas y posiciones de las cajas ordenadas, en base F. Esto hace rápido el conjunto de visitados.

## Orden de trabajo sugerido

1. Crear el repo, la estructura de carpetas, `requirements.txt` y el README.
2. **`backend/nucleo/modelo.py`** con pruebas en `tests/test_modelo.py`: estado, sucesores (caminar y empujar), meta, validación de restricciones. Todo lo demás depende de esto.
3. `backend/escenarios/`: cargar el formato de texto y los 15 mapas. Después el generador con semilla.
4. `backend/nucleo/busqueda.py` con BFS y DFS, y `estructuras.py` (FIFO y montículo).
5. A* con hN, y después hM.
6. Poda en `poda.py`: esquinas, estática y 2 × 2, cada una como interruptor.
7. hE en `distancias.py` y `heuristicas.py`.
8. `metricas.py` y la separación entre corrida de medición y de visualización.
9. `backend/api/` con Flask y `run.py`.
10. Frontend: selector de algoritmo y escenario, tablero 2D, reproductor, paneles y escena 3D al final.
11. Corrida piloto para confirmar los límites de tiempo y memoria.
12. Experimentos reproducibles y exportación de tablas en CSV en `backend/experimentos/`.

## Reglas para trabajar en este repo

- No cambiar las definiciones matemáticas del PDF sin consultar al equipo. Si una implementación las contradice, señalarlo.
- Nada de números a mano: los resultados salen de código reproducible.
- Métricas y animación siempre separadas.
- Cada heurística debe tener una prueba que compruebe admisibilidad en escenarios pequeños, comparando contra la solución óptima de BFS.
- Escribir pruebas antes de conectar la interfaz.
- Three.js se usa solo donde aporte claridad (la solución final). No agregar escenas 3D para la exploración.
- Si algo del modelo no se puede implementar tal cual, documentarlo en el PDF o en este archivo y consultar.

## Estado actual

- Fase 1 (modelo y diseño): documento terminado (`Fase1_Modelo_Sokoban_1.pdf`). Sección 8 pendiente de corregir para la arquitectura Python + Flask.
- Repo `Modelo_Sokoban`: por crear en GitHub (cuenta Mena599, visibilidad privada, sin README ni .gitignore).
- Código: no hay nada todavía.
- Documento de reparto de tareas: Google Doc "Reparto de tareas: Integradora".
- Faltan en el artículo: resumen y palabras clave, objetivos, conclusiones y trabajo futuro, revisión de literatura breve, y el formato de dos columnas.

## Nota

Hay una diferencia de ortografía en el nombre de una integrante: "Elvelyn" en las conversaciones y "Evelyn" en el PDF del equipo. Confirmar antes de usarlo en documentos finales.
