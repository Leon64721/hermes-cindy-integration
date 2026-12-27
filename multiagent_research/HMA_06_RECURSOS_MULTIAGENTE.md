# HMA-06 — Recursos multiagente (estado: PARCIAL; piloto real NO ejecutado)
## Verificado
- Concurrencia configurable oficialmente: `delegation.max_concurrent_children` (defecto 10; mínimo 1) y `max_tasks_per_call` (cola). Con 1 y 2 → **máx. 1 inferencia en vuelo (MOCK)**. Además `OLLAMA_NUM_PARALLEL=1` del servidor temporal serializa en el servidor.
- Profundidad máxima 1 (`max_spawn_depth=1`; hijos hoja, sin `delegate_task`). Cap one-shot `oneshot_max_children=2` = exactamente los 2 trabajadores. Hijos no recursivos: comprobado por el catálogo de herramientas de hijos (`[]`).
- Mismo servidor y mismo modelo para padre e hijos (heredan endpoint/credenciales). El modelo residente se comparte: los pesos **no se duplican**; sí crece el KV/contexto por solicitud (cada hijo prefilla su propio contexto) → coste en tiempo, no en pesos.
## NO medido (requiere piloto real)
Memoria por agente, tokens de coordinación/ejecución/consolidación, tiempos con Qwen real. Estimación (extrapolación, no medida): 4 turnos de modelo × 80–170 s con razonamiento *medium* ≈ 5–11 min; sin razonamiento ≈ 1–2 min. Dentro de los 20 min del presupuesto.
## Presupuesto de ≤8 solicitudes
Hermes **no** ofrece un tope global de peticiones al modelo (solo `--max-turns` del padre y `max_iterations` por hijo). El MOCK mostró 3 peticiones extra sin mensajes que contarían contra ese tope. **No es imponible de forma fiable con ajustes de Hermes.** Opción propia: un proxy contador en loopback delante de Ollama que rechace la petición nº 9 (código nuestro; requiere autorización). El tiempo (20 min) sí se impone con `taskkill` del árbol por el adaptador. **Por la regla del titular, el piloto real queda sin iniciar.**
