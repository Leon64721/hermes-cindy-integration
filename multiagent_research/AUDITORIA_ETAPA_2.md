# Auditoría de cierre de la Etapa 2 (2026-12-27) — comprobaciones reales, no declarativas

## Verificado por script
| Comprobación | Resultado |
|---|---|
| Config del sandbox restaurada idéntica tras los experimentos (comparada con el respaldo B09; sin `custom_providers` ni `reasoning_effort`) | PASS |
| Ejecuciones Hermes revisadas en los registros (raw8, raw9, b11, pilotos) con herramientas ejecutadas | 81 revisadas, **0** con herramientas |
| Hashes SHA-256 de A, B, C y D de B11 coinciden con los archivos | PASS (4/4) |
| Referencia de B11 creada **antes** de las respuestas de A, B, C y D (marcas de tiempo) | PASS |
| Informes 07-12 + 13 y históricos (PILOTS_002_004, A contaminado) conservados sin cambios | PASS |
| `test_regresion_lite.py` (payload real = 0 herramientas) | 3/3 OK |
| `hermes_preflight.py` | PASS; sin procesos Hermes residuales |
| RAM libre mínima (guardián): B08 10,2 · B09 8,18 · B11 8,62 · documentos largos 6,48 GiB (sin WARN/HOLD/CANCEL) | PASS |

## Cumplimiento por instrucción: desviaciones y huecos (sin maquillar)
1. **B10:** "individual vs agrupado" NO se midió; se derivó aritméticamente de la sobrecarga medida (2,1 s). Etapas 4-5, 8-10, 12 y 15 del desglose: no observables sin modificar Hermes (declarado). Modelo frío frente a residente salió de una sola primera llamada, no de un experimento repetido.
2. **B08/B09:** los informes no incluían VRAM por ejecución ni tokens totales. Añadido aquí: B09 Ollama directo 8.321 tokens totales (entrada mediana 253); Hermes 28.508 (entrada mediana 1.257; ≈3,4× más). VRAM del modelo: 5,54 GiB constante (`/api/ps`); no se muestreó VRAM dinámica por ejecución (contador GPU devolvió vacío/cero en B07).
3. **B08:** no se pudo igualar la temperatura (Hermes no la envía) ni el mensaje de sistema; declarado. Las condiciones A/B usaron `think=false` y C/D `reasoning none`: equivalentes en intención, no verificado que sean idénticos internamente.
4. **B11:** B (sin razonamiento) frente a C (razonamiento medium) confunde "Hermes" con "razonar" (declarado). La nueva instrucción HMA-09 pide B con razonamiento activado: **corrección pendiente** en la Etapa 3.
5. **Ubicación:** `CURRENT_STATE.json` está en `reports\`, no en `governance\` (declarado el 27-dic; se mantiene la ubicación real).
6. **Servidor Ollama principal:** descargué `qwen2.5-coder:14b` (keep_alive 0) del servidor 11434 tras la cola de videos para liberar RAM; era el modelo que había cargado mi propia cola, pero el servidor es compartido. Sin efecto en los resultados.
7. **Alcance:** los 9 videos anteriores al 21-dic que no están en `PROCESADOS.md` NO se procesaron (fuera del corte); pendiente de decisión del titular.
8. **Sin incumplimientos detectados** de: Admin=False, sin proveedores externos, sin descargas, sin actualizaciones, sin holdouts/VPS/MT5 Live, 32k/64k DEFERRED, subagentes solo los dos autorizados (G y A).
9. Hallazgo de proceso corregido: 2 errores míos de diseño (esquema `string` en documentos largos; autoverificación de `max_drawdown`) se corrigieron y se documentaron como experimentos separados, sin tocar resultados históricos.

## Cierre formal de la Etapa 2
**Conclusión que se mantiene dentro de su alcance:** el valor intelectual adicional de **HERMES-LITE como revisor individual** (0 herramientas, 1 turno) frente a Cindy independiente no está demostrado (B11: D = A; 0 errores verdaderos adicionales).
**Lo que NO demuestra:** que Hermes carezca de valor como plataforma de coordinación multiagente. Esa hipótesis no se evaluó en la Etapa 2 (LITE desactiva por diseño las capacidades multiagente) y es el objeto de la Etapa 3.
Resultados y informes 07-13 sin cambios.
