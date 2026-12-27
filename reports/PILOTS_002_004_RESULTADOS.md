# PILOT-002/003/004 — resultados (2026-12-27, material 100 % sintético)

Datos: 6 casos por piloto (18). Puntuación: `pilots/score.py` contra referencia oculta (`pilots/_ref_oculta/`), abierta solo tras cerrar las respuestas de A, B y C.
Configuración: qwen3.5:9b Q4_K_M, ctx 65536, FA + KV q8_0, servidor temporal 11500, una solicitud a la vez. B = Ollama directo (think=false). C = Hermes-LITE (`-t clarify`, 0 herramientas, reasoning_effort por defecto = medium).

## Aviso metodológico (obligatorio leer)
- **El Grupo A NO es ciego.** La misma sesión de Cindy que respondió como A escribió `gen_cases.py` y conocía las plantillas de errores. Su 100 % (precisión, recall y F1 = 1,0) mide memoria del generador, no capacidad de revisión. **No se usa para concluir nada sobre Cindy sola.**
- **D = A ∪ C validado hereda esa contaminación**: su recall 1,0 viene de A. Solo es informativo sobre qué añade Hermes (ver "Aportes de C que A no tenía": ninguno medible porque A ya tenía todo).
- Para una comparación válida hace falta un Grupo A independiente: casos generados con otra semilla/plantillas por otro proceso, o respondidos por un revisor que no haya visto el generador.
- Muestra: 18 casos, 54 errores reales. Sin significación estadística.

## Resultados (B y C son comparables entre sí)
| Piloto | Grupo | TP | FP | FN | Precisión | Recall | F1 | Evidencia literal | Categoría correcta (P3) |
|---|---|---|---|---|---|---|---|---|---|
| P2 transcripciones (25 errores) | B Ollama directo | 16 | 2 | 9 | 0,89 | 0,64 | 0,74 | 18/18 | — |
| | C Hermes-LITE | 12 | 8 | 13 | 0,60 | 0,48 | 0,53 | 14/20 | — |
| | C tras filtro de evidencia | 12 | 2 | 13 | 0,86 | 0,48 | 0,62 | 14/14 | — |
| P3 metodología (23) | B | 18 | 1 | 5 | 0,95 | 0,78 | 0,86 | 19/19 | 11/18 |
| | C | 20 | 1 | 3 | 0,95 | 0,87 | 0,91 | 20/21 | 14/20 |
| P4 código (6 errores) | B | 4 | 13 | 2 | 0,24 | 0,67 | 0,35 | 17/17 | — |
| | C | 3 | 12 | 3 | 0,20 | 0,50 | 0,29 | 15/15 | — |

Lectura prudente: en P3 Hermes recupera algo más (recall 0,87 vs 0,78) y clasifica mejor la categoría; en P2 va peor; en P4 ambos modelos marcan casi todas las funciones (precisión ≈ 0,2). Con 18 casos no hay diferencia significativa entre B y C.
- Los FP de P2 del Grupo C incluyen identificadores mal formados (`/S2/`) que el filtro de evidencia descarta (6 de 8): es un fallo de formato del modelo, no de juicio.
- P4: parte de los "falsos positivos" (p. ej. `media_ultimos` con n > len) son advertencias de borde razonables que la referencia no cuenta; el conteo penaliza al revisor. No se reetiquetó nada.

## Fiabilidad de formato
- B: 18/18 JSON válido al primer intento, 0 reintentos.
- C: 16/18 válido al primer intento; **2 TIMEOUT de 420 s (P2-06, P4-04)** sin respuesta; 0 reintentos usados (el reintento solo se permite por error de formato, no por timeout). 0 respuestas inválidas aceptadas.

## Tiempos y coste
| | Mediana por caso | Media | Máximo | Total 18 casos |
|---|---|---|---|---|
| B Ollama directo | 19,4 s | 24,3 s | 54 s | 7,3 min |
| C Hermes-LITE | 81,4 s | 147,8 s | 435 s | 44,3 min |
- B genera ~21,8 tokens/s, mediana 377 tokens de salida, prefill ≈ 1 s.
- C: ~1.500 tokens de entrada y 1.100–1.550 de salida por caso (≈3–4× más salida que B). Hermes envía `reasoning_effort=medium` por defecto, y qwen3.5 "piensa" antes de responder; ahí está la mayor parte del coste adicional, junto con la caché (cache_read ≈ 990 tokens a partir del segundo caso).

## Estado
Valor añadido de Hermes frente a Ollama directo: NO demostrado en este conjunto (B ≥ C en P2 y P4; C ligeramente mejor en P3). Hermes aporta aislamiento de perfil, contrato de tarea, trazabilidad y validación del adaptador, que Ollama directo no da; esos beneficios son operativos, no de calidad de revisión.

## Experimento oficial: `agent.reasoning_effort: none` (Hermes-LITE, mismos 12 casos de P2 y P3)
Configuración del sandbox modificada solo durante la prueba (copia de respaldo; restaurada idéntica, verificado).
| | C (medium, por defecto) | C0 (none) |
|---|---|---|
| Mediana / media / máximo | 81,4 / 142,7 / 435 s | 66,7 / 71,7 / 117 s |
| Tokens de salida (mediana) | 1.516 | 506 |
| JSON válido 1.er intento | 11/12 | 11/12 |
| P2 F1 · P3 F1 | 0,53 · 0,91 | 0,62 · 0,82 |
- Quitar el razonamiento reduce ~3× los tokens de salida y elimina los picos (max 435 → 117 s), pero la mediana baja solo ~15 s: Hermes añade un coste fijo (arranque, contrato, gateway) de unos 45-50 s frente a los ~19 s de Ollama directo.
- Calidad: mixta (P2 algo mejor, P3 pierde precisión: 0,95 → 0,77). Sin diferencia concluyente con 12 casos.
- Decisión: NO se cambia el perfil por defecto; `reasoning_effort: none` queda como opción documentada para tareas de clasificación/extracción donde importa la latencia máxima.
