# 12 — Recomendación de la Etapa 2 (2026-12-27) — B11 completada; el rediseño PILOT-004 v2 está incorporado en B11 (P4 con especificación)

Leyenda de evidencia: **M** = medido en este laboratorio; **E** = extrapolación no probada. Clases: RECOMENDADO / RECOMENDADO CON CONDICIONES / EXPERIMENTAL / NO RECOMENDADO / PENDIENTE DE VALIDACIÓN. Confianza: alta/media/baja. Modelo local = qwen3.5:9b salvo indicación. Toda salida de modelo local es BORRADOR y se valida con Python.

| # | Trabajo | Herramienta / modelo | Hermes u Ollama directo | Cindy / Claude | Validación determinista | Tiempo y coste | Evidencia · confianza | Clase |
|---|---|---|---|---|---|---|---|---|
| 1 | Transcripciones | yt-dlp con subtítulos originales (procedimiento 20-dic) + limpieza; revisión de errores por Ollama | Ollama directo (B superó a C en PILOT-002: F1 0,74 vs 0,53) | Cindy orquesta; Claude no necesario | Cifras/números contra el texto fuente por script | ~19 s por caso corto; baja carga | M (PILOT-002, 18 casos) · media | RECOMENDADO CON CONDICIONES (Ollama directo para auditar; Hermes no aporta) |
| 2 | Extracción de información de videos | qwen2.5-coder:14b (procedimiento actual) o qwen3.5:9b con esquema | Ollama directo con `format` JSON Schema | Cindy revisa; fichas escritas por Cindy | Números del análisis contra la transcripción (el validador ya marcó artefactos) | ~2 min/trozo con coder 14B (cola de 10 videos ≈ 1 h) | M (cola de 10 videos; B09: 88-93 % exactitud en extracción/formatos) · media | RECOMENDADO CON CONDICIONES (borrador siempre supervisado) |
| 3 | Fichas técnicas | Cindy | No usar modelo local para el dictamen | Cindy redacta y decide el dictamen | Cifras contra la transcripción | manual | M (10 fichas) · alta | RECOMENDADO (Cindy; Ollama solo para borradores de inventario) |
| 4 | Investigación de estrategias | Cindy / Claude (planificador-quant) | Ninguno | Cindy + Claude; decisiones metodológicas nunca en Ollama | Pre-registro, hashes, costes OANDA | – | regla del proyecto · alta | NO RECOMENDADO delegar a modelo local |
| 5 | Revisión metodológica de papers | Cindy como revisora principal; segunda opinión local | Hermes-LITE mostró señal débil (F1 0,91 vs 0,86, 6 casos); sin comparar con Cindy ciega | Cindy decide; Claude para casos graves | Lista de comprobación fija (fuga temporal, costes, comparaciones múltiples) | ~80 s (medium) / ~13 s (none) por pieza | M parcial · baja | EXPERIMENTAL (segunda lectura; pendiente B11) |
| 6 | Auditoría estadística | Python (scipy/statsmodels) | Ninguno para el cálculo | Cindy interpreta | Todo cálculo en Python, nunca LLM | segundos | E · alta | RECOMENDADO CON CONDICIONES (cálculo determinista; modelo solo para sugerir pruebas) |
| 7 | Programación Python | Claude Code / ejecutor-codigo; qwen2.5-coder:14b para borradores | Ollama directo para borradores de scripts sencillos | Cindy + ejecutores; Claude para diseño | Pruebas unitarias y ejecución en entorno aislado | – | PILOT-004: precisión 0,20-0,24, benchmark deficiente · baja | EXPERIMENTAL para revisión por modelo local; PENDIENTE DE VALIDACIÓN (rediseño con especificaciones) |
| 8 | Revisión conceptual de MQL5 | Cindy / Claude | Ninguno validado | Cindy | Compilación + paridad SQX↔MT5 (T9) | – | NOT_TESTED | PENDIENTE DE VALIDACIÓN |
| 9 | Revisión conceptual de NinjaScript | Cindy / Claude | Ninguno validado | Cindy | Compilación NT8 en el proyecto NT8 | – | NOT_TESTED | PENDIENTE DE VALIDACIÓN |
| 10 | StrategyQuant X | Cindy + procedimientos sqx-* (CLI) | Ninguno (no mezclar con el AI Assistant de SQX) | Cindy/ejecutores; Claude para diseño | Paridad MT5, hashes, reglas del proyecto | – | reglas del proyecto · alta | NO RECOMENDADO usar Hermes aquí |
| 11 | Documentación | Ollama (borradores de README/índices) | Ollama directo | Cindy revisa | Rutas y cifras por script | ~10-30 s | M (uso previo) · media | RECOMENDADO CON CONDICIONES |
| 12 | Control de calidad | Scripts Python deterministas + preflight/regresión | Ninguno | Cindy | `test_regresion_lite.py`, `hermes_preflight.py`, hashes | segundos | M · alta | RECOMENDADO |
| 13 | Revisión cruzada independiente | Segundo revisor local como señal adicional; Claude/Cindy independiente | Hermes-LITE o Ollama directo; sin diferencia demostrada | Cindy decide aceptar/rechazar cada observación con evidencia (Grupo D) | Citas literales verificadas por script | ~13 s (none) o ~80 s (medium) | M parcial; B11 pendiente · baja | EXPERIMENTAL (PENDIENTE DE VALIDACIÓN) |
| – | Clasificación/extracción estructurada de lotes pequeños | qwen3.5:9b + `format`/`response_format`, reasoning none | **Ollama directo** (más simple y rápido); Hermes solo si se quiere el aislamiento/contrato | Cindy verifica con Python | Referencia calculada por Python | 9 s/tarea de 5 registros | M (B08, B09: 100 % JSON válido, 88-93 % exactitud) · media | RECOMENDADO CON CONDICIONES (con validación Python por registro; no se debe confiar en exactitud) |
| – | Documentos largos hasta ~16k tokens | qwen3.5:9b, ctx 64k, FA+KV q8_0 | Ollama directo | Cindy | Verificación de cifras y citas | prefill 77 s a 15k | M (8/8) · media; con Hermes NO probado | RECOMENDADO CON CONDICIONES (≤16k; 32k/64k no probados) |

## Decisión sobre Hermes (basada en evidencia)
1. **No hay evidencia de que Hermes mejore la calidad de revisión frente a Ollama directo con el mismo modelo.** Las diferencias van en ambas direcciones y quedan dentro del ruido.
2. La sobrecarga de Hermes es pequeña con `reasoning_effort: none` (≈2,1 s, 15,9 s en frío); con razonamiento por defecto el coste es de inferencia (×6-9).
3. El valor operativo medido procede sobre todo del adaptador propio; Hermes aporta valor propio solo con herramientas/skills/subagentes, no validados.
4. **Recomendación:** mantener Hermes como EXPERIMENTAL y de uso opcional en perfil HERMES-LITE; usar Ollama directo + validación Python para clasificación, extracción y borradores; no activar integración permanente. Reevaluar tras B11 y con casos de revisión rediseñados.
5. Condiciones que no cambian: sin administrador, sin proveedores externos, sin herramientas de archivos sobre originales, sin holdouts/VPS/MT5 Live, regresión de herramientas tras cada actualización.

## Evidencia B11 incorporada (informe 10)
Segunda lectura con Hermes sobre Cindy independiente: 0 errores verdaderos adicionales, 7 propuestas (6 falsas). En revisión de código con especificación, Hermes+9B con razonamiento alcanzó F1 0,97 (el benchmark anterior era deficiente). Filas 5, 7 y 13: se mantienen EXPERIMENTAL; fila 7 sube a EXPERIMENTAL con evidencia (P4 con especificación, F1 0,97, validar con pruebas).

## Pendiente para cerrar la Etapa 2
Decidir si se prueba documentos largos a través de Hermes y escalones de 32k.
