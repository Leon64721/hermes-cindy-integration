# HMA-10 — Métricas de orquestación (definiciones; estado: DISEÑO)
| Grupo | Métrica | Cómo se mide (independiente del modelo) |
|---|---|---|
|Planificación|Cobertura de requisitos, calidad de descomposición, asignación correcta, orden, dependencias|Lista de requisitos con ids en la referencia; el plan se parsea del `delegate_task` registrado (goal/context por tarea); Python marca cada requisito cubierto/omitido|
|Ejecución|% tareas completadas, trabajo duplicado, evidencia por especialista|Resultados por hijo (`output_schema`, `schema_valid`); solapamiento de citas literales|
|Calidad|Errores exclusivos de un trabajador, errores repetidos, falsos positivos aceptados en consolidación, hallazgos verdaderos descartados|Comparación hallazgo a hallazgo hijos ↔ consolidado ↔ referencia (protocolo B11)|
|Contradicciones|Resueltas, ignoradas|Pares inyectados en la referencia|
|Insuficiencia|Reconoce información insuficiente|Casos sin evidencia; se premia abstenerse|
|Operación|Recuperación de fallos, intervenciones humanas, ahorro de coordinación de Cindy|Fallos inyectados (timeout, JSON roto); contar acciones humanas/Cindy|
|Recursos|Tiempo de coordinación y total, tokens (coordinación/ejecución/consolidación), RAM/VRAM, nº de solicitudes|Registro del proxy contador + guardián + métricas de `delegate_task` (tokens/coste por hijo, ya devueltos por Hermes)|
|Mantenimiento|Complejidad, reproducibilidad, trazabilidad|Líneas de configuración, repetibilidad con semilla, ids trazables|
Regla: longitud de salida **no** puntúa; solo hallazgos verificados.
