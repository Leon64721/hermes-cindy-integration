# B05 — Prompt DEFAULT frente a HERMES-LITE (2026-12-26)
Etiquetas: MEDIDO = leído de la solicitud real que Hermes envió a un proveedor MOCK local (`benchmarks/b05_*.json`, `mock_requests.jsonl`) · ESTIMADO = bytes/4.

| Perfil (arranque) | Herramientas enviadas | Bytes instrucciones del sistema | Bytes totales de la solicitud | Tokens (estimado = bytes/4) | Arranque→respuesta MOCK |
|---|---|---|---|---|---|
| DEFAULT (sin `-t`) | **19** (MEDIDO) | 9 927 | 43 288 | ≈10 800 (ESTIMADO) | 2,2 s |
| **HERMES-LITE** (`-t clarify`) | **0** (MEDIDO) | 4 033 | 4 331 | ≈1 080 (ESTIMADO) | 1,9 s |
| LITE + `--ignore-user-config` / `--safe-mode` | 0 | 4 033 | 4 331 | igual | 8–11 s (más lento; sin ganancia) |
| `-t none` | — | — | — | — | RECHAZADO por Hermes (`invalid_params`) |

- Reducción total: **−90,0 % de bytes** (43 288 → 4 331); instrucciones del sistema −59 % (9 927 → 4 033); herramientas 19 → 0.
- La referencia previa (DEFAULT: 19 herramientas, 7 306 B instrucciones, 36 064 B esquemas, 43 370 B) coincide con lo medido hoy en el total (43 288 B). La partición instrucciones/esquemas difiere porque hoy se mide el campo `system` del mensaje (9 927 B) y no el prompt sin skills.
- Tokens efectivamente procesados (MEDIDO por Hermes/Ollama en el piloto real con LITE): **1 242 de entrada** para la tarea de 5 registros, coherente con los ≈1 080 estimados + la tarea. Para DEFAULT no se midieron tokens reales (sin inferencia real con DEFAULT): solo estimado.
- **Hallazgo de seguridad:** sin `-t`, Hermes habilita *todos* los toolsets (19 herramientas, incluidas terminal, escritura de archivos, navegador, delegación, memoria). El adaptador original, con `allowed_tools=[]`, **no pasaba `-t`** y por tanto enviaba las 19; que nunca se ejecutara ninguna se debía solo a que el MOCK no las pedía. Corregido: el adaptador usa `-t clarify` por defecto (0 herramientas medidas en la solicitud).
- El toolset `clarify` es una herramienta interactiva que Hermes no expone en modo no interactivo: por eso la solicitud lleva 0. No es una garantía contra futuros cambios de Hermes: el piloto registra `tools` por solicitud para detectarlo.
- HERMES-DOCUMENTAL y HERMES-CODE-REVIEW: **mismo arranque que LITE** (`-t clarify`); solo cambia el contenido que Cindy incluye en la solicitud. No tienen medida propia de prompt; el contenido adicional se suma byte a byte.
- Capacidades excluidas en LITE (por ausencia en la solicitud): terminal, ejecución de código, escritura/parcheo de archivos, lectura de archivos, navegador, delegación, conexiones, memoria, generación de imágenes. No se modificó código de Hermes ni se desactivó ningún control de seguridad.
- Objetivo orientativo −50 %: superado (−90 %).
- Cambios: `adapters/cindy_hermes.py` (`-t clarify` por defecto; se retira `--run-budget`, que la CLI gateway rechaza; se añade el puerto 11500 a la lista loopback), `sandbox/hermes_home_test/config.yaml` (+`agent.run_budget_seconds: 300`, copia `.bak_B04_20261226`).
