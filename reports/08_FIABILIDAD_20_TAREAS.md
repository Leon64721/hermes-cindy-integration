# 08 — Fiabilidad en 20 tareas (B09) — 2026-12-27 · estado: PASS formato · exactitud semántica 88-93 %

**Diseño:** 20 tareas independientes × 5 registros = 100 registros sintéticos (semilla 777003, distinta de B08), 5 familias × 4 tareas: clasificación con valores ausentes, extracción de decimales (con comisiones ausentes), fechas (3 formatos + inválidas), porcentajes (con "sin dato"), evidencia suficiente (n y p-valor, con ausentes). Referencia calculada por Python, nunca en el prompt. Mismo esquema genérico en ambas condiciones. Un único reintento solo por error de formato (no fue necesario). Reasoning none en Hermes; `think=false` en Ollama. qwen3.5:9b, ctx 65536, FA + KV q8_0, servidor temporal 11500, guardián activo; config del sandbox restaurada idéntica (verificado).

| Condición | JSON válido 1.er intento | Reintentos | JSON válido final | Registros correctos | Incorrectos | Omitidos | Duplicados / ids inventados | Tareas perfectas (5/5) | Tiempo mediana / máx | Tiempo total |
|---|---|---|---|---|---|---|---|---|---|---|
| B Ollama directo, `format` nativo | 20/20 (100 %) | 0 | 20/20 | **88/100** | 12 | 0 | 0 / 0 | 13/20 | 9,3 / 20,8 s | 3,3 min |
| D Hermes-LITE + `response_format` | 20/20 (100 %) | 0 | 20/20 | **93/100** | 7 | 0 | 0 / 0 | 14/20 | 12,8 / 16,4 s | 4,3 min |

Por familia (correctos de 20): B — clasificación 15, extracción 20, fechas 18, porcentajes 20, evidencia 15. D — clasificación 19, extracción 20, fechas 17, porcentajes 20, evidencia 17.
Estados no OK: ninguno (0 TIMEOUT, 0 BAD_JSON). Herramientas ejecutadas: 0. Respuestas inválidas aceptadas: 0.

## Lectura
- Objetivos de formato cumplidos: ≥95 % JSON válido al primer intento (100 %), 100 % tras el reintento, 0 inválidas aceptadas. **Con esquema estructurado el formato dejó de ser el problema.**
- Los errores restantes son semánticos (aplicar mal reglas en orden: p. ej. un p-valor ausente sin marcar INSUFICIENTE, importes 100-999 → ALTO, fechas válidas marcadas INVALIDA). El esquema no los evita; solo Python lo detecta.
- **En B08 Hermes quedó peor que Ollama (25 vs 29 de 30); aquí queda mejor (93 vs 88 de 100).** Las diferencias entre ambos van en ambas direcciones según la muestra → son ruido estadístico, no evidencia de superioridad de ninguno. Con 100 registros el intervalo de incertidumbre es de ±6-7 puntos.
- Tiempo: Hermes ≈ 3,5 s más por tarea (mediana 12,8 vs 9,3 s); en estas tareas cortas la sobrecarga fija de Hermes es pequeña.
- No se declara fiabilidad definitiva: 20 tareas; una sola semilla; modelo de 9 B.

Archivos: `pilots/b09_20tareas.py`, `pilots/raw9/` (40 resultados con crudo, métricas y validación por registro).
