# HMA-08 — Primer equipo real (estado: BLOCKED — no ejecutado; por diseño y por la regla del titular)
Condiciones previas exigidas y su estado:
| Condición | Estado |
|---|---|
|Aislamiento y permisos mínimos efectivos demostrados|Parcial: demostrado con MOCK (padre 1 herramienta, hijos 0)|
|Presupuesto ≤8 solicitudes imponible de forma fiable|**No** con ajustes de Hermes (ver HMA_06); necesita un proxy contador propio|
|Una inferencia simultánea|Sí (`max_concurrent_children=1` + `NUM_PARALLEL=1`)|
|Tiempo ≤20 min con cancelación|Sí (taskkill del árbol por el adaptador)|
|Sin instalaciones ni comunicaciones externas|**Incumplida en HMA-07** (preparación de entorno de un HERMES_HOME nuevo): etapa detenida|
|Tool-calling de Qwen3.5:9b|NOT_TESTED|
**Siguiente paso propuesto (si el titular decide):** reutilizar `hermes_home_test` (ya preparado, sin descargas) añadiendo solo el bloque `delegation`, más proxy contador en loopback y una primera prueba de 1 llamada de `delegate_task` con Qwen real antes del equipo de 2.
