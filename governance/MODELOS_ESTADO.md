# Estado de modelos locales (Ollama) — 2026-12-26
| Modelo | Estado | Motivo / nota |
|---|---|---|
| gemma4:31b (20 GB, digest 17ba34c06c80) | **DEFERRED** | Margen de memoria insuficiente: pesos ≈ 20 GiB frente a 18,9 GiB de RAM disponible y umbral de 5 GiB. Descargado y conservado; NO se elimina ni se vuelve a descargar. Reevaluar tras ampliar RAM o con un runtime que reparta mejor. |
| qwen2.5-coder:14b | Uso directo en Ollama (código/documentos cortos) | Ctx declarado 32 768 < 64 000 exigidos por Hermes → no apto como motor de Hermes. 8k: 5/5; 16k: 4/5 (interrumpido por guardián). |
| qwen2.5:32b, mistral, llama3.2-vision:11b | Sin evaluar | Solo se evaluarán ante una tarea específica. |
| qwen3.5:9b / gemma4:e4b (candidatos) | NO DESCARGADOS | Pendiente de aprobación del titular (ver informe de selección). |
