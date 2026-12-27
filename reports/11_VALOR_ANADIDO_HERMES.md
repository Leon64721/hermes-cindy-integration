# 11 — Valor añadido de Hermes (B12) — borrador con la evidencia disponible al 2026-12-27

## A. Valor intelectual (calidad de respuesta con el mismo modelo)
| Medida | Ollama directo | Hermes-LITE | Veredicto |
|---|---|---|---|
| PILOT-002 transcripciones F1 | 0,74 | 0,53 (0,62 filtrando evidencia) | Ollama ≥ Hermes (18 casos) |
| PILOT-003 metodología F1 | 0,86 | 0,91 | señal débil a favor de Hermes |
| PILOT-004 código F1 | 0,35 | 0,29 | ambos malos; benchmark por rediseñar |
| B08 clasificación (30 reg.) | 29 | 25 (con esquema) / 21 (sin) | Ollama > Hermes |
| B09 20 tareas (100 reg.) | 88 | 93 | Hermes > Ollama |
**Conclusión:** las diferencias cambian de signo entre experimentos y están dentro del ruido (±6-7 puntos). **No se ha demostrado valor intelectual adicional de Hermes**; tampoco inferioridad. Mismo modelo de 9 B ⇒ no cabe esperar más razonamiento de Hermes por sí solo; cualquier ganancia vendría del mensaje de sistema y del bucle de agente, que en LITE (0 herramientas, 1 turno) se reduce a una llamada.
B11 (ciega, independiente; informe 10): Cindy independiente (A) F1 1,00 en P2/P3/P4; Hermes-LITE+9B (C) 0,85/0,92/0,97; Ollama directo (B) 0,53/0,58/0,79; con Hermes como segunda lectura (D) 0 errores verdaderos adicionales y 1 FP. Valor intelectual incremental de Hermes sobre Cindy: NO demostrado (techo del benchmark). C > B por razonamiento (confusión no igualada).

## B. Valor operativo — qué aporta Hermes y qué el adaptador
| Capacidad | Origen | ¿Lo daría el adaptador a Ollama directo? |
|---|---|---|
| Contrato de tarea, validación de esquema, deduplicación, timeout/cancelación por PID, límites de profundidad | Adaptador (nuestro) | Sí, es independiente de Hermes |
| Lista blanca de modelos/endpoints, entorno explícito sin credenciales | Adaptador | Sí |
| Registro/auditoría por tarea, resultados sanitizados | Adaptador | Sí |
| Aislamiento de configuración por perfil (HERMES_HOME), sesiones, gateway reutilizable | Hermes | Parcial (config propia) |
| Control de herramientas por toolsets (`-t`) y bloqueo de clientes elevados | Hermes | No aplica (Ollama no tiene herramientas); es una ventaja solo si se necesitan herramientas |
| `response_format` por proveedor vía config; reintentos HTTP; abstracción multi-proveedor | Hermes | Ollama directo lo da nativo (`format`) |
| Ecosistema de skills/MCP/delegación/memoria | Hermes | NO usado ni validado; desactivado por seguridad |
**Conclusión:** en el modo LITE actual casi todo el valor operativo medido viene del adaptador. Hermes añadiría valor operativo propio solo si se usan sus herramientas/skills/subagentes, lo cual NO está validado ni autorizado (requiere aislamiento a nivel de sistema operativo).
Mantenimiento: cada actualización de Hermes obliga a repetir `test_regresion_lite.py` y B04/B05 (incidente de las 19 herramientas).

## C. Valor computacional
| | Ollama directo | Hermes-LITE (none) | Hermes (medium) |
|---|---|---|---|
| Tarea corta (5 reg.) | 9,3 s | 12,8 s | 81 s (picos 435 s) |
| Sobrecarga fija | 0 | 2,1 s caliente; 15,9 s en frío (1.ª vez/600 s) | igual + 3× más tokens |
| Tokens de entrada | ~400 | ~1.500 | ~1.500 |
| RAM/VRAM | igual (mismo modelo) | + ~60 MiB de procesos Hermes + gateway | igual |
Agrupar registros y `reasoning none` reducen el coste; el razonamiento por defecto multiplica el tiempo ×6-9 sin beneficio medido.

## Estado
PASS: caracterización objetiva y comparación ciega hechas. Hermes se mantiene EXPERIMENTAL; falta una prueba con casos más difíciles donde Cindy independiente falle, para ver si Hermes aporta algo.
