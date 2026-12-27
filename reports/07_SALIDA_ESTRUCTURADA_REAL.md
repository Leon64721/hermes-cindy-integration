# 07 — Salida estructurada real (B08) — 2026-12-27 · estado: PASS (compatibilidad) · calidad semántica: hallazgo abierto

**Configuración:** qwen3.5:9b Q4_K_M, ctx 65536, FA + KV q8_0, servidor temporal 11500, una solicitud a la vez, guardián activo. Ollama directo con `think=false`; Hermes-LITE (`-t clarify`, 0 herramientas) con `agent.reasoning_effort: none` en el config del sandbox (respaldo y restauración idéntica verificados). Misma tarea de 5 registros × 6 tareas (semilla 2026122701), mismo prompt. Diferencia no igualable: Hermes añade su propio mensaje de sistema (~4 KB) y el adaptador; Ollama directo usa `temperature=0.2`, Hermes no envía temperatura (sin override).
**Canario:** el esquema de B y D exige `verificado: boolean`, campo que el prompt NO menciona.

| Cond. | JSON válido 1.er intento | Esquema OK | Reintentos | Aciertos (de 30) | Canario | Campos inesperados | Duplicados | Tiempo mediana / máx | Tokens salida (mediana) |
|---|---|---|---|---|---|---|---|---|---|
| A Ollama, instrucción | 6/6 | 6/6 | 0 | 29 | 0/6 | 0 | 0 | 10,3 / 23,3 s | 188 |
| B Ollama, `format` nativo | 6/6 | 6/6 | 0 | 29 | **6/6** | 0 | 0 | 9,8 / 10,5 s | 194 |
| C Hermes, instrucción | 5/6 | 5/6 | 1 (BAD_JSON, falló también el reintento) | 21 | 0/6 | 0 | 0 | 14,6 / 25,5 s | 180 |
| D Hermes + `response_format` json_schema | 6/6 | 6/6 | 0 | 25 | **6/6** | 0 | 0 | 12,4 / 14,5 s | 176 |

## Conclusiones medidas
1. **Compatibilidad extremo a extremo demostrada:** Hermes transmite `response_format` declarado en `custom_providers[].extra_body` y Ollama (qwen3.5:9b, Vulkan) lo aplica: el canario aparece 6/6 en B y D y 0/12 sin esquema. Funciona con streaming (Hermes siempre hace stream; B se midió en stream).
2. **El esquema elimina fallos de formato:** con esquema 12/12 JSON válido; sin esquema en Hermes 5/6 (un BAD_JSON que el único reintento no resolvió). Muestra pequeña.
3. **Esquema ≠ corrección semántica:** D devolvió JSON perfecto con 5 clasificaciones erróneas (ej. importe 601 → BAJO con justificación "601 < 1000", ignorando la regla MEDIO ≥ 100; una justificación incluso contradice su etiqueta). La validación Python independiente sigue siendo imprescindible.
4. **Hallazgo abierto:** con la misma tarea y sin razonamiento, Ollama directo acierta 29/30 y Hermes 21/30 (C) y 25/30 (D). Con 6 tareas no se puede atribuir causa (mensaje de sistema de Hermes, ausencia de temperatura fija, ruido). Pendiente de B09 y B10.
5. **Latencia:** en esta tarea corta Hermes (reasoning none) tarda ~12-15 s frente a ~10 s directo: sobrecarga fija ≈ 2-5 s, no 45-50 s. Los 49-84 s de PILOT-001 vienen sobre todo del razonamiento (≈1.100-1.500 tokens de salida). La hipótesis de 45-50 s queda refutada para esta tarea; se mide por fases en B10.
6. Sin reparaciones silenciosas; sin llamadas externas; 0 herramientas ejecutadas.

Archivos: `pilots/b08_real.py`, `pilots/raw8/` (24 resultados con crudo, métricas y validación), `pilots/raw8/memguard.json`.
