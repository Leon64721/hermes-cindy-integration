# Garantías del proxy: qué se verifica y qué depende de otros componentes
Cobertura: 16 casos originales (`test_proxy.py`) + 12 de robustez (`test_proxy_hardening.py`), todos con **servidores simulados loopback (MOCK_VERIFIED)**. Re-ejecutadas en HMA-07R: 28/28 PASS (con orden que evita la colisión de puertos H07R-AUD-T01).
| Garantía | Casos | ¿Depende solo del proxy? |
|---|---|---|
| Presupuesto global (8; novena rechazada sin llegar al upstream) | 01, 02 | **Sí** |
| Contador global entre clientes (padre e hijos) | 03 | Sí (si **todos** usan el proxy: lo impone la config `base_url`, no el proxy) |
| Una inferencia activa | 04 | Sí |
| Modelo seleccionado inmutable / otro modelo rechazado | 05 + `modelo_de_la_respuesta_distinto` | Petición: sí. **Respuesta**: solo se comprueba la 1.ª aparición de `"model"` en el flujo |
| Destino fijo, sin fallback alternativo | 06, 13, `proceso_proxy_sin_destino_variable` | Proxy: sí. Que **Hermes** no tenga otro destino: depende de la config (sin `fallback`) |
| Endpoints no autorizados rechazados; metadatos/sondeos diferenciados | 07, 14a, 14b | Sí |
| Plazo global y cancelación (en cola y activa) | 08, 09, `cancelacion_de_una_solicitud_en_cola_y_de_la_activa` | Sí |
| Reintentos contabilizados | 10 | Sí (cada reintento llega como petición nueva) |
| Streaming incremental, tokens | 11 | Proxy: sí; **tokens reportados** dependen de Ollama |
| Respuesta interrumpida | 12 | Proxy detecta; el contenido parcial lo decide Hermes |
| Fallo de persistencia / de escritura de evidencia → detención segura | `fallo_al_guardar_estado...`, `fallo_al_escribir_evidencia...` | Sí |
| Estado sucio sin reinicio de presupuesto; terminación inesperada | `estado_sucio...`, `terminacion_inesperada...` | Sí (fail-closed) |
| Cierre ordenado | `cierre_ordenado...`, 14c | Solo tras cancelación/plazo (**F06**: no en ejecución normal) |
| Digest / PID del upstream | `digest...`, `pid_del_upstream...` | Proxy compara con lo que **el lanzador** le pasa (**F07**: opcional) |
| Herramientas no autorizadas | `herramienta_no_autorizada...` | Solo si se pasa `--allowed-tools` (F07) |
## Lo que NO garantiza el proxy (depende de Ollama o Hermes)
- **Ollama:** que `num_parallel`, `max_loaded_models`, contexto, KV q8_0 sean los configurados (`stack_verify` los toma del entorno del lanzador, no los observa), la veracidad de `prompt_tokens/completion_tokens`, y el comportamiento real de qwen3.5:9b con *tool calling*.
- **Hermes:** que respete `base_url`, que no abra otras conexiones (mantenimiento), que los hijos no tengan terminal (en el MOCK no la tuvieron; con el modelo real **no probado**).
- Un MOCK aprobado **no** prueba el comportamiento con un modelo real: las dos únicas pruebas con Hermes real (HMA-07, regresiones) usaron un MOCK de modelo.
## Las tres consultas rechazadas
`GET /v1/models/mock-model` ×3 (padre + 2 hijos): se conservan como PROTECTION_WORKED + COMPATIBILITY_WARNING; lista de endpoints **sin ampliar**. Las otras dos regresiones repiten las mismas 3 (9 en total).
