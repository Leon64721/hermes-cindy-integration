# 10 — Comparación ciega independiente (B11) — contrato de evaluación · estado: PASS (ejecutada con generador y Grupo A independientes, autorizados por el titular el 2026-12-27)

## Por qué se rehace
Los Grupos A y D de PILOT-002/003/004 están contaminados: la misma sesión de Cindy escribió el generador (`pilots/gen_cases.py`) y respondió como A. Sus resultados se conservan sin modificar y NO se usan como evidencia de la capacidad de Cindy.

## Principio
Una carpeta oculta no basta: quien crea o conoce las soluciones no puede ser quien responde como A, ni quien puntúa sin haber congelado las respuestas.

## Roles (contextos separados)
| Rol | Quién | Qué ve | Qué entrega |
|---|---|---|---|
| Generador | Proceso independiente G (contexto nuevo, sin acceso a `gen_cases.py`, plantillas ni resultados previos) | Solo este contrato y la rúbrica | `casos_publicos.json` (sin etiquetas) y `referencia_G.json` (guardada fuera del alcance del orquestador hasta cerrar A, B, C) |
| Grupo A | Proceso independiente A (contexto nuevo) | Solo `casos_publicos.json` y la instrucción habitual | `respuestas_A.json`, congelado (hash SHA-256 registrado) antes de ver nada más |
| Grupo B | Ollama directo qwen3.5:9b, esquema nativo | Solo los casos públicos | `respuestas_B.json` |
| Grupo C | Hermes-LITE + qwen3.5:9b | Solo los casos públicos | `respuestas_C.json` |
| Grupo D | Cindy (orquestador) + Hermes | Casos públicos + A congelado + C congelado; NO la referencia ni las puntuaciones | Decide por evidencia, observación a observación, si acepta o rechaza cada hallazgo adicional de C frente a A (no une todo); registra el motivo |
| Evaluador | `score.py` (determinista) | Referencia + los cuatro archivos congelados | Puntuación y métricas |

## Casos nuevos (18)
6 transcripciones, 6 metodología, 6 código sintético (gestión de datos, estadística, series temporales, indicadores, métricas, validación, registros, documentos). Cada caso incluye: fragmentos correctos sin error, casos con información insuficiente y, en código, una **especificación explícita del comportamiento esperado de cada función**.

## Rúbrica v2 (predefinida; no se cambia tras ver resultados)
- Hallazgo válido: defecto funcional confirmado, resultado matemático incorrecto, error de índices o temporal, caso límite previsto en el contrato.
- Neutral (no cuenta como TP ni FP; se informa aparte): advertencia defensiva razonable marcada como opcional, caso límite fuera del contrato, mejora de legibilidad o rendimiento, preferencia de estilo.
- Falso positivo real: afirmar un defecto en código/fragmento correcto según la especificación.
- Cada hallazgo exige cita literal del fragmento. Métricas: precisión, recall, F1, evidencia literal, afirmaciones inventadas, tiempo, tokens.
- Verificación de código por pruebas Python independientes escritas por G.

## Condiciones de validez
Si G o A comparten contexto con el orquestador, o si el orquestador conoce la referencia antes de congelar A y C, la evaluación se marca NO CIEGA y no se usa para recomendar.

## Mecanismo necesario
Dos procesos de contexto separado (G y A) bajo la autorización del titular. No se usan proveedores externos adicionales. Autorizados por el titular (2026-12-27): dos subagentes Sonnet con contexto separado. Ejecución real abajo.

---
# RESULTADOS (2026-12-27)
**Independencia demostrada:** G (subagente 1) creó 18 casos y la referencia en `pilots/b11/_ref/` sin acceso a `gen_cases.py` ni a resultados previos (informó 0 lecturas fuera de b11). El orquestador NO abrió la referencia hasta tener A, B, C y D congelados con SHA-256 (`respuestas/*.sha256`). A (subagente 2) solo leyó una copia de los casos públicos (`A_input/`) y no vio generador, referencia ni resultados. D se decidió sobre texto público, sin puntuaciones. P4 con especificación explícita por función y pruebas Python de G (33/33 autoverificaciones).
**Configuración:** B = Ollama directo qwen3.5:9b `think=false`, formato por instrucción; C = Hermes-LITE (`-t clarify`), reasoning por defecto (medium), formato por instrucción; mismo prompt. **Diferencia no igualada:** B sin razonamiento y C con razonamiento: confunde "Hermes" con "razonar".

| Piloto | Grupo | TP | FP | FN | Neutral | Precisión | Recall | F1 | Evidencia no literal |
|---|---|---|---|---|---|---|---|---|---|
| P2 (13 errores) | A Cindy indep. | 13 | 0 | 0 | – | 1,00 | 1,00 | 1,00 | 1/13 |
| | B Ollama directo | 5 | 1 | 8 | – | 0,83 | 0,38 | 0,53 | 1/6 |
| | C Hermes-LITE | 11 | 2 | 2 | – | 0,85 | 0,85 | 0,85 | 0/13 |
| | D A + Hermes con evidencia | 13 | 1 | 0 | – | 0,93 | 1,00 | 0,96 | 1/14 |
| P3 (19) | A | 19 | 0 | 0 | – | 1,00 | 1,00 | 1,00 | 0/19 |
| | B | 9 | 3 | 10 | – | 0,75 | 0,47 | 0,58 | 0/12 |
| | C | 18 | 2 | 1 | – | 0,90 | 0,95 | 0,92 | 2/20 |
| | D | 19 | 0 | 0 | – | 1,00 | 1,00 | 1,00 | 0/19 |
| P4 (15) | A | 15 | 0 | 0 | 0 | 1,00 | 1,00 | 1,00 | 0/15 |
| | B | 13 | 5 | 2 | 3 | 0,72 | 0,87 | 0,79 | 0/21 |
| | C | 15 | 1 | 0 | 3 | 0,94 | 1,00 | 0,97 | 0/19 |
| | D | 15 | 0 | 0 | 0 | 1,00 | 1,00 | 1,00 | 0/15 |
Formato: B 18/18 JSON válido; C 17/18 (1 TIMEOUT de 420 s sin respuesta). Tiempo: B mediana 16,6 s (6,0 min en total); C mediana 175 s, máx 435 s (59,3 min).

**Grupo D (decisiones, sin referencia):** C aportó 7 hallazgos que A no tenía; D aceptó 1 y rechazó 6 con motivo escrito (`respuestas/D.json`). Ese único aceptado (P2-04 S1) resultó ser un FP, así que **D no mejora a A**: Hermes aportó 0 errores verdaderos adicionales y 7 propuestas, de las cuales 6 eran incorrectas y 1 discutible.

## Conclusiones
1. **Valor incremental de Hermes sobre Cindy independiente: ninguno medible en este conjunto.** A ya detecta todo (techo): la prueba no puede mostrar mejora; no se concluye que Hermes no pueda aportar en casos más difíciles.
2. **Hermes+9B (C) supera claramente a Ollama directo+9B (B)** (F1 0,85/0,92/0,97 frente a 0,53/0,58/0,79), pero la comparación está confundida por el razonamiento: C razona (medium), B no. La diferencia es probablemente razonamiento, no Hermes. Coste: C 10× más tiempo.
3. Con especificación explícita y rúbrica (P4), el modelo local 9B con razonamiento rinde mucho mejor que en el benchmark anterior (F1 0,97 vs 0,29): **el benchmark anterior de programación era deficiente**, no el modelo.
4. Los falsos positivos de C vienen de afirmar defectos inexistentes (p. ej. confundir el alfa de Wilder, o decir que `stdev` lanza excepción): necesitan verificación humana o determinista.
5. Sesgo posible: G y A son ambos modelos Claude (misma familia); A pudo coincidir con el estilo de G. Techo 100 % sugiere casos fáciles para un revisor grande. Muestra: 18 casos, 47 errores.
6. Autorización pendiente: conclusión definitiva sobre la integración permanente.
