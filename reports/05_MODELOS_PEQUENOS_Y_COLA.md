# 05 — Modelos pequeños candidatos y cola de trabajo pendiente (2026-12-26)
Etiquetas: MEDIDO (leído del artefacto/API) · DOCUMENTADO · ESTIMADO · HIPÓTESIS · NOT TESTED.

## Candidatos (metadatos MEDIDOS leyendo la cabecera GGUF del registro oficial de Ollama; ninguno descargado)
| | qwen3.5:9b | qwen3.5:4b | gemma4:e4b | gemma4:e2b |
|---|---|---|---|---|
| Desarrollador | Alibaba (Qwen) | Alibaba (Qwen) | Google | Google |
| Arquitectura | qwen35 híbrida: 24 capas SSM (estado fijo) + 8 de atención completa (intervalo 4) | idem | gemma4: SWA (ventana 512) + globales, KV compartido en 18 capas, embeddings por capa | gemma4, KV compartido en 20 capas |
| Parámetros | 9,0B (size_label) | 4,2B | 7,5B totales (E4B = ~4B efectivos) | 4,6B totales (E2B) |
| Cuantización / blob | Q4_K_M · 5,24 GiB (manifiesto 6,10 GiB con proyector de visión) | 2,47 GiB (3,10 total) | 5,12 GiB (6,13 total) | 3,26 GiB (4,27 total) |
| Contexto declarado | 262 144 | 262 144 | 131 072 | 131 072 |
| KV a 64k, FP16 (ESTIMADO) | ≈1,95 GiB (8 capas × 4 KV heads × 512 × 2 B = 32 KiB/token); ≈1,0 con Q8_0; SSM ≈ decenas de MiB | ≈1,95 GiB | ≈1,0 GiB (supone patrón 5:1 y que las 18 capas compartidas son las últimas: NO verificado) | ≈0,4 GiB (idem, NO verificado) |
| Memoria total a 64k (ESTIMADO) | ≈7,2 GiB (FP16) / ≈6,3 (Q8) + buffers ≈0,5–1 | ≈4,5 GiB | ≈6,2 GiB + buffers | ≈3,7 GiB |
| VRAM 7,2 GiB libres | justo; con Q8_0 probable casi todo en GPU | cabe completo | justo | cabe completo |
| Herramientas | página de Ollama del modelo la lista (DOCUMENTADO, parcial); fiabilidad con Hermes NOT TESTED | idem | página gemma4 lista "tools" (DOCUMENTADO); fiabilidad NOT TESTED | idem |
| Evidencia con Hermes | La guía oficial de Hermes (local-llm-on-mac) recomienda Qwen3.5-9B para uso local (DOCUMENTADO); no es prueba en nuestro equipo | — | La guía oficial Ollama de Hermes cita gemma4:31b con tool calling (otro tamaño) | — |
| Ollama 0.40.25 | Gemma4 31b exige ≥0.30.9 (MEDIDO); requisito de qwen35 NO verificado (HIPÓTESIS: soportado) | idem | cumple | cumple |

**Recomendación (a decidir por el titular):** principal **qwen3.5:9b** (mayor capacidad dentro del presupuesto; contexto declarado 4× el mínimo de Hermes; KV a 64k ~6 veces menor que Qwen2.5-14B gracias a la arquitectura híbrida). Alternativo **gemma4:e4b** (otra familia; KV muy pequeña; ventana 131k). Plan B de velocidad: qwen3.5:4b.
Riesgos abiertos (HIPÓTESIS, a probar antes de aceptar): (1) en modelos híbridos con capas recurrentes la reutilización parcial de prefijo en llama.cpp puede ser limitada → el prompt fijo de ~11–14 k tokens podría reprocesarse en cada turno; (2) modo "thinking" por defecto puede inflar tokens de salida; (3) fiabilidad real de llamadas a herramientas con Hermes; (4) velocidad de prefill en Vulkan/RX 6600 XT sin medir.
Descarga prevista si aprueba: qwen3.5:9b ≈ 6,1 GiB (disco libre >300 GiB).

## Cola de videos (MEDIDO con yt-dlp, solo metadatos; ventana ≥ 2026-12-21)
| Canal | Videos nuevos | Notas |
|---|---|---|
| Algovibes (@algovibes) | Y8psxK9yiFk (12-26), dP2Po4X3s18 (12-24), Fo2Py_v-vt4 (12-23), 5EWCYCjOK-8 (12-22) | 4 nuevos |
| Quantified Strategies | d_asEKg_PPk (12-25), QWWVcXvXnRI (12-23), y_Vwox648ek (12-21) | 3 nuevos (Y3nbUdDNNjo es del 12-18: fuera de ventana) |
| Estrategias Ganadoras | uZbdMkUBkxo (12-23) | 1 nuevo; 2 estrenos programados (LzYL6xXLOIg en ~3 días, aweScNgcUsY en ~15 h): aún no disponibles. PELJW2lL-_M ya procesado |
| Kevin Davey · SQ Oficial Español · Juanmi Fernandez | — | **BLOCKED**: no consta el identificador del canal en CANALES.md (no se adivina) |
Total confirmado: 8 videos nuevos en 3 de 6 canales (la estimación de 6 era menor). Los 5 videos del 14–18 dic siguen "ficha localizada, transcripción no localizada". Papers pendientes: NOT TESTED (inventario aún no iniciado). Nada de esto se ha procesado ni se ha modificado el proyecto PAPER SQX.
