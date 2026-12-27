# HMA-04 — Biblioteca de roles (diseño; estado: DISEÑO, sin ejecutar). 38 roles, activables selectivamente; NO son procesos simultáneos
**Campos comunes a todo rol:** entrada = solo el `context` entregado (sin rutas); salida = JSON con esquema (`output_schema`) + evidencia literal; herramientas = **ninguna** salvo indicación; contexto = 4k–16k tokens efectivos; reutilización = plantilla (instrucciones + esquema) versionada; rechazo = evidencia no literal, id inexistente, JSON inválido tras 1 reintento, o afirmación sin cita. Coste: 1 turno de modelo por rol (≈10–20 s sin razonamiento, ≈80–170 s con *medium*, medidos con qwen3.5:9b). Un proyecto activa 2–4 roles, nunca los 38.
| Dpto. | Rol | Objetivo y criterio de aceptación | Modelo candidato |
|---|---|---|---|
|A Ciencia|Director de investigación|Descompone el objetivo, asigna roles, consolida. Acepta si cubre todos los requisitos listados|qwen3.5:9b|
|A|Analista bibliográfico|Extrae afirmaciones citables del texto dado|qwen3.5:9b|
|A|Revisor metodológico|Sesgos, fuga temporal, comparaciones múltiples (medido F1 0,92 en B11)|qwen3.5:9b (razonando)|
|A|Analista estadístico|Verifica supuestos y cifras con Python como árbitro|qwen3.5:9b + Python|
|A|Especialista reproducibilidad|Parámetros, semillas, versiones faltantes|qwen3.5:9b|
|A|Auditor de sesgos|Selección, supervivencia, optimización|qwen3.5:9b|
|A|Revisor crítico independiente|Intenta refutar la conclusión; rechaza lo no respaldado|qwen3.5:9b|
|A|Consolidador científico|Funde hallazgos, descarta los sin evidencia|qwen3.5:9b|
|B Transcripciones|Analista de transcripciones|Resume por fragmentos con ids|qwen2.5-coder:14b (procedimiento actual)|
|B|Extractor de reglas|Reglas de entrada/salida/parámetros con cita|qwen3.5:9b|
|B|Verificador de cifras|Cifra ↔ texto, Python recalcula|qwen3.5:9b + Python|
|B|Especialista en clasificación|Etiqueta con reglas explícitas (medido 5/5, 15/15)|Ollama directo|
|B|Detector de duplicados|Compara ids/hash (determinista, **sin modelo**)|Python|
|B|Analista de novedad|Compara con `PROCESADOS.md`|qwen3.5:9b|
|B|Revisor de evidencia|Comprueba citas literales (determinista)|Python|
|B|Documentador|Ficha técnica; borrador supervisado|qwen3.5:9b|
|C Programación|Arquitecto|Estructura y contratos|Cindy/Claude|
|C|Analista de requisitos|Especificación por función|Cindy|
|C|Programador Python|Borrador de código|qwen2.5-coder:14b|
|C|Especialista conceptual MQL5 / NinjaScript|Revisión conceptual sin ejecutar|qwen2.5-coder:14b / Cindy|
|C|Diseñador de pruebas|Casos que fallan en código defectuoso|Python/Cindy|
|C|Revisor funcional|Viola o no la especificación (medido F1 0,97 con especificación)|qwen3.5:9b|
|C|Especialista en rendimiento|Sugerencias opcionales (marcadas NEUTRAL)|qwen2.5-coder:14b|
|C|Documentador técnico|Docstrings/README|qwen3.5:9b|
|D Trading|Analista de hipótesis|Reformula y delimita (sin pre-registrar)|Cindy|
|D|Revisor de reglas|Ambigüedades de reglas|qwen3.5:9b|
|D|Especialista en datos|Huecos/calidad por script|Python|
|D|Revisor de costes|Costes OANDA según CLAUDE.md|Python + Cindy|
|D|Revisor estadístico / Auditor sobreoptimización|Múltiples comparaciones, holdout (sin acceso)|qwen3.5:9b + Python|
|D|Revisor de reproducibilidad / Limitaciones operativas|Faltantes, riesgos|qwen3.5:9b|
|E Calidad|Verificador de evidencia|Cita literal presente (determinista)|Python|
|E|Detector de contradicciones|Pares de afirmaciones incompatibles|qwen3.5:9b|
|E|Auditor de cálculos|Recalcula|Python|
|E|Revisor de completitud|Requisitos vs entregables|Python + qwen3.5:9b|
|E|Revisor de trazabilidad|Ids y hashes|Python|
|E|Revisor crítico de conclusiones|Conclusión ≤ evidencia|qwen3.5:9b|
**Observación clave:** 13 de 38 roles son deterministas (Python): son los de mayor valor por coste y no necesitan Hermes ni modelo.
