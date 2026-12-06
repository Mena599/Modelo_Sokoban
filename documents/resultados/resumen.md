# Resultados de los experimentos

Generado por `python -m backend.experimentos.correr` a partir de `corridas.csv`. Promedio ± desviación estándar muestral entre los 5 escenarios de cada nivel. Tiempo: promedio de R = 5 repeticiones por escenario (tras un calentamiento descartado), luego promedio ± desviación entre escenarios.

## Comparación principal (Tabla 3)

| Nivel | Configuración | Expandidos | Generados | Memoria máx. | Costo | Empujes | Penetrancia | b* | Tiempo (ms) | Reducción de expandidos vs BFS |
|---|---|---|---|---|---|---|---|---|---|---|
| Fácil | BFS | 17.2 ± 9.7 | 39.8 ± 26.9 | 24.2 ± 14.0 | 4.4 ± 0.9 | 2.2 ± 0.4 | 0.1706 ± 0.1329 | 1.923 ± 0.360 | 0.055 ± 0.028 | 0.0 % ± 0.0 % |
| Fácil | A* + hN | 9.6 ± 4.5 | 22.0 ± 13.3 | 14.6 ± 6.8 | 4.4 ± 0.9 | 2.2 ± 0.4 | 0.2569 ± 0.1310 | 1.628 ± 0.217 | 0.049 ± 0.015 | 39.9 % ± 15.5 % |
| Fácil | A* + hM + esquinas | 9.6 ± 4.5 | 22.0 ± 13.3 | 14.4 ± 6.4 | 4.4 ± 0.9 | 2.2 ± 0.4 | 0.2569 ± 0.1310 | 1.628 ± 0.217 | 0.055 ± 0.014 | 39.9 % ± 15.5 % |
| Fácil | A* + hE + esquinas + estática | 9.6 ± 4.5 | 22.0 ± 13.3 | 14.0 ± 6.4 | 4.4 ± 0.9 | 2.2 ± 0.4 | 0.2569 ± 0.1310 | 1.628 ± 0.217 | 0.059 ± 0.014 | 39.9 % ± 15.5 % |
| Medio | BFS | 469.8 ± 134.6 | 1 138.0 ± 381.2 | 534.6 ± 170.6 | 18.8 ± 8.2 | 5.8 ± 0.8 | 0.0183 ± 0.0111 | 1.438 ± 0.214 | 1.378 ± 0.443 | 0.0 % ± 0.0 % |
| Medio | A* + hN | 273.6 ± 99.9 | 656.8 ± 223.7 | 325.0 ± 91.4 | 18.8 ± 8.2 | 5.8 ± 0.8 | 0.0300 ± 0.0099 | 1.362 ± 0.145 | 1.007 ± 0.325 | 40.7 % ± 24.2 % |
| Medio | A* + hM + esquinas | 155.0 ± 45.5 | 368.6 ± 90.3 | 182.2 ± 38.5 | 18.8 ± 8.2 | 5.8 ± 0.8 | 0.0499 ± 0.0120 | 1.314 ± 0.139 | 0.630 ± 0.135 | 65.2 % ± 12.7 % |
| Medio | A* + hE + esquinas + estática | 121.6 ± 25.7 | 291.8 ± 59.7 | 144.4 ± 20.6 | 18.8 ± 8.2 | 5.8 ± 0.8 | 0.0646 ± 0.0268 | 1.295 ± 0.137 | 0.526 ± 0.055 | 73.0 % ± 7.4 % |
| Difícil | BFS | 4 333.4 ± 3 575.1 | 10 813.6 ± 8 810.2 | 5 002.6 ± 4 260.3 | 22.2 ± 10.4 | 7.6 ± 0.9 | 0.0074 ± 0.0108 | 1.495 ± 0.226 | 14.068 ± 11.949 | 0.0 % ± 0.0 % |
| Difícil | A* + hN | 1 933.2 ± 1 874.1 | 4 808.8 ± 4 654.4 | 2 283.6 ± 2 070.2 | 22.2 ± 10.4 | 7.6 ± 0.9 | 0.0196 ± 0.0308 | 1.390 ± 0.139 | 7.893 ± 7.828 | 55.9 % ± 22.3 % |
| Difícil | A* + hM + esquinas | 950.6 ± 834.2 | 2 358.0 ± 2 053.3 | 1 144.8 ± 974.8 | 22.2 ± 10.4 | 7.6 ± 0.9 | 0.0244 ± 0.0286 | 1.352 ± 0.137 | 5.044 ± 4.238 | 74.7 % ± 11.1 % |
| Difícil | A* + hE + esquinas + estática | 605.6 ± 607.3 | 1 480.4 ± 1 469.9 | 745.8 ± 774.9 | 22.2 ± 10.4 | 7.6 ± 0.9 | 0.0303 ± 0.0260 | 1.333 ± 0.151 | 3.406 ± 3.629 | 81.4 % ± 11.8 % |

## Efecto de cada poda

Reducción de expandidos frente a la misma familia sin poda. Descartados: promedio por escenario, por regla, en el orden fijo esquina → estática → h = ∞.

| Nivel | Familia | Podas | Expandidos | Reducción | Desc. esquina | Desc. estática | Desc. h = ∞ | Tiempo (ms) |
|---|---|---|---|---|---|---|---|---|
| Fácil | BFS | sin poda | 17.2 ± 9.7 | 0.0 % | 0.0 | 0.0 | 0.0 | 0.055 ± 0.028 |
| Fácil | BFS | esquinas | 16.6 ± 9.2 | 2.6 % | 1.0 | 0.0 | 0.0 | 0.054 ± 0.026 |
| Fácil | BFS | estática | 14.8 ± 7.3 | 9.9 % | 0.0 | 1.8 | 0.0 | 0.059 ± 0.020 |
| Fácil | BFS | esquinas + estática | 14.8 ± 7.3 | 9.9 % | 1.0 | 0.8 | 0.0 | 0.061 ± 0.021 |
| Fácil | A* + hN | sin poda | 9.6 ± 4.5 | 0.0 % | 0.0 | 0.0 | 0.0 | 0.049 ± 0.015 |
| Fácil | A* + hN | esquinas | 9.6 ± 4.5 | 0.0 % | 0.2 | 0.0 | 0.0 | 0.050 ± 0.015 |
| Fácil | A* + hN | estática | 9.6 ± 4.5 | 0.0 % | 0.0 | 0.4 | 0.0 | 0.059 ± 0.014 |
| Fácil | A* + hN | esquinas + estática | 9.6 ± 4.5 | 0.0 % | 0.2 | 0.2 | 0.0 | 0.063 ± 0.013 |
| Fácil | A* + hM | sin poda | 9.6 ± 4.5 | 0.0 % | 0.0 | 0.0 | 0.0 | 0.051 ± 0.015 |
| Fácil | A* + hM | esquinas | 9.6 ± 4.5 | 0.0 % | 0.2 | 0.0 | 0.0 | 0.055 ± 0.014 |
| Fácil | A* + hM | estática | 9.6 ± 4.5 | 0.0 % | 0.0 | 0.4 | 0.0 | 0.062 ± 0.015 |
| Fácil | A* + hM | esquinas + estática | 9.6 ± 4.5 | 0.0 % | 0.2 | 0.2 | 0.0 | 0.064 ± 0.014 |
| Fácil | A* + hE | sin poda | 9.6 ± 4.5 | 0.0 % | 0.0 | 0.0 | 0.6 | 0.053 ± 0.015 |
| Fácil | A* + hE | esquinas | 9.6 ± 4.5 | 0.0 % | 0.2 | 0.0 | 0.4 | 0.056 ± 0.015 |
| Fácil | A* + hE | estática | 9.6 ± 4.5 | 0.0 % | 0.0 | 0.4 | 0.2 | 0.058 ± 0.015 |
| Fácil | A* + hE | esquinas + estática | 9.6 ± 4.5 | 0.0 % | 0.2 | 0.2 | 0.2 | 0.059 ± 0.014 |
| Medio | BFS | sin poda | 469.8 ± 134.6 | 0.0 % | 0.0 | 0.0 | 0.0 | 1.378 ± 0.443 |
| Medio | BFS | esquinas | 250.0 ± 28.4 | 43.8 % | 17.0 | 0.0 | 0.0 | 0.758 ± 0.095 |
| Medio | BFS | estática | 229.2 ± 43.3 | 48.7 % | 0.0 | 15.4 | 0.0 | 0.723 ± 0.176 |
| Medio | BFS | esquinas + estática | 229.2 ± 43.3 | 48.7 % | 14.0 | 1.4 | 0.0 | 0.723 ± 0.138 |
| Medio | A* + hN | sin poda | 273.6 ± 99.9 | 0.0 % | 0.0 | 0.0 | 0.0 | 1.007 ± 0.325 |
| Medio | A* + hN | esquinas | 173.4 ± 48.3 | 31.7 % | 12.6 | 0.0 | 0.0 | 0.651 ± 0.155 |
| Medio | A* + hN | estática | 155.2 ± 38.2 | 36.9 % | 0.0 | 11.4 | 0.0 | 0.592 ± 0.130 |
| Medio | A* + hN | esquinas + estática | 155.2 ± 38.2 | 36.9 % | 10.0 | 1.4 | 0.0 | 0.601 ± 0.119 |
| Medio | A* + hM | sin poda | 244.4 ± 93.3 | 0.0 % | 0.0 | 0.0 | 0.0 | 0.964 ± 0.280 |
| Medio | A* + hM | esquinas | 155.0 ± 45.5 | 31.8 % | 12.0 | 0.0 | 0.0 | 0.630 ± 0.135 |
| Medio | A* + hM | estática | 137.0 ± 27.5 | 37.2 % | 0.0 | 10.6 | 0.0 | 0.573 ± 0.095 |
| Medio | A* + hM | esquinas + estática | 137.0 ± 27.5 | 37.2 % | 9.4 | 1.2 | 0.0 | 0.577 ± 0.091 |
| Medio | A* + hE | sin poda | 121.6 ± 25.7 | 0.0 % | 0.0 | 0.0 | 12.4 | 0.534 ± 0.064 |
| Medio | A* + hE | esquinas | 121.6 ± 25.7 | 0.0 % | 8.4 | 0.0 | 4.0 | 0.520 ± 0.054 |
| Medio | A* + hE | estática | 121.6 ± 25.7 | 0.0 % | 0.0 | 9.4 | 3.0 | 0.512 ± 0.061 |
| Medio | A* + hE | esquinas + estática | 121.6 ± 25.7 | 0.0 % | 8.4 | 1.0 | 3.0 | 0.526 ± 0.055 |
| Difícil | BFS | sin poda | 4 333.4 ± 3 575.1 | 0.0 % | 0.0 | 0.0 | 0.0 | 14.068 ± 11.949 |
| Difícil | BFS | esquinas | 2 574.8 ± 2 708.0 | 41.2 % | 126.0 | 0.0 | 0.0 | 8.344 ± 9.033 |
| Difícil | BFS | estática | 2 051.2 ± 2 904.6 | 53.0 % | 0.0 | 90.6 | 0.0 | 6.850 ± 9.984 |
| Difícil | BFS | esquinas + estática | 2 051.2 ± 2 904.6 | 53.0 % | 73.8 | 16.8 | 0.0 | 6.743 ± 9.748 |
| Difícil | A* + hN | sin poda | 1 933.2 ± 1 874.1 | 0.0 % | 0.0 | 0.0 | 0.0 | 7.893 ± 7.828 |
| Difícil | A* + hN | esquinas | 1 193.2 ± 1 037.8 | 27.3 % | 67.0 | 0.0 | 0.0 | 4.976 ± 4.477 |
| Difícil | A* + hN | estática | 845.2 ± 919.6 | 37.5 % | 0.0 | 40.0 | 0.0 | 3.386 ± 3.803 |
| Difícil | A* + hN | esquinas + estática | 845.2 ± 919.6 | 37.5 % | 30.2 | 9.8 | 0.0 | 3.380 ± 3.806 |
| Difícil | A* + hM | sin poda | 1 432.6 ± 1 398.8 | 0.0 % | 0.0 | 0.0 | 0.0 | 7.752 ± 7.145 |
| Difícil | A* + hM | esquinas | 950.6 ± 834.2 | 24.3 % | 53.8 | 0.0 | 0.0 | 5.044 ± 4.238 |
| Difícil | A* + hM | estática | 656.6 ± 665.6 | 35.3 % | 0.0 | 31.0 | 0.0 | 3.424 ± 3.651 |
| Difícil | A* + hM | esquinas + estática | 656.6 ± 665.6 | 35.3 % | 22.6 | 8.4 | 0.0 | 3.467 ± 3.731 |
| Difícil | A* + hE | sin poda | 605.6 ± 607.3 | 0.0 % | 0.0 | 0.0 | 36.4 | 3.554 ± 3.744 |
| Difícil | A* + hE | esquinas | 605.6 ± 607.3 | 0.0 % | 19.6 | 0.0 | 16.8 | 3.399 ± 3.569 |
| Difícil | A* + hE | estática | 605.6 ± 607.3 | 0.0 % | 0.0 | 27.4 | 9.0 | 3.343 ± 3.622 |
| Difícil | A* + hE | esquinas + estática | 605.6 ± 607.3 | 0.0 % | 19.6 | 7.8 | 9.0 | 3.406 ± 3.629 |

## Gráficas

![Nodos expandidos por nivel](grafica_expandidos.svg)

![Tiempo de búsqueda por nivel](grafica_tiempo.svg)

El costo no se grafica: las 4 configuraciones son óptimas y dan el mismo costo en los 15 mapas (ver la columna Costo de la tabla principal).
