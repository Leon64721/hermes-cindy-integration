# Reevaluación posterior a las correcciones (HMA-07R)
Se **conserva intacto** el informe original `AUDITOR_HMA07R.md` (veredicto PARTIAL: 13 cumplidos / 4 parciales / 7 brechas). Este documento lo complementa; no sustituye ni reescribe sus hallazgos.
**Independencia:** el auditor original fue un subagente que **no implementó** las correcciones, pero revisó la versión *anterior* a ellas. Esta reevaluación la hace el **implementador** con un verificador determinista (`verify_requirements.py`): **no es revisión independiente** → `INDEPENDENT_HUMAN_OR_MODEL_REVIEW_PENDING` (no se lanzan nuevos subagentes por instrucción del titular §6).

## Correspondencia 18 secciones ↔ 17 grupos
Mensaje original recuperado íntegro (18 secciones; copia privada local). El auditor agrupó §15+§16 en R14 y trató las restricciones como grupo transversal R17: **no se perdió ninguna sección**. Detalle en `HMA07R_COMPLIANCE.md`.

## Las 7 brechas
Commit de implementación: `8ab120c` (todas las correcciones documentales/funcionales están en él). Resultado = estado tras esta reevaluación.
| # | Hallazgo original | Gravedad | Archivo | Corrección aplicada | Prueba de regresión | Reevaluación | Limitación residual | Estado definitivo |
|---|---|---|---|---|---|---|---|---|
| 1 | Exención de WARN falsificable/sin caducidad | Alta | `launch_authorization.py`, `audit/make_waiver.py` | Exención sellada (sha256), frase exacta, nonce≥16, caducidad ≤24 h, solo `WARN`, creación solo interactiva | `test_launch_authorization` (10) | El sello **sigue sin ser firma** y **no liga config/modelo/presupuesto ni es de un solo uso** (F03); además hay *fail-open* con datos incompletos (F01/F02) | **Alta**: ver `AUTORIZACION_MODELO_DE_CONFIANZA.md` | **PARTIAL** (empeora respecto a lo informado: se descubren F01–F03) |
| 2 | Evidencia HMA-07 insuficiente | Media | `reports/evidencia_HMA07/` (privado) | Copia privada mínima de 11 archivos + `INDEX.json`, revisada sin secretos | `test_incidente` | 11 archivos presentes, `uv.lock` con 336 paquetes verificado | Evidencia **no publicada** (decisión del titular) | **PASS** |
| 3 | Incoherencia 411/391 MiB y 336/115 | Media | `INCIDENTE_HMA07.md` | Medido en Python: venv 391 MiB, `installs` 411 MiB, cache 300 MiB, total home 737 MiB; lockfile≠instalado | `test_incidente` | Coherente con medidas | Medidas puntuales; el titular también cita 737 MiB (coincide) | **PASS** |
| 4 | "35 vs 47 archivos analizados" | Baja | `REPOSITORY_AUDIT.md` | Corregido: 40 de 47 con análisis estático; los 7 restantes (`pilots/b11/_ref/_h.py`, `tests_P4-01..06.py`) listados | — (documental) | Declarado honestamente | 7 archivos sin análisis | **PARTIAL** |
| 5 | Rutas absolutas en 2 `.ps1` | Baja | `adapters/hermes_clean.ps1`, `audit/watch_port_20128.ps1` | Documentado, no refactorizado; versión Vulkan NOT_TESTED | verificador `no_abs_paths` (solo `.py`) | Los `.py` prioritarios portables; los `.ps1` no | Dependencia de `E:\PROYECTOS\…` | **PARTIAL** |
| 6 | Violaciones de las otras 2 regresiones | Baja | `ANALISIS_VIOLACIONES_PROXY.md` | Documentado: las mismas 3 (`GET /v1/models/mock-model`) por regresión | — | Clasificado PROTECTION_WORKED + COMPATIBILITY_WARNING | Origen por lectura de código [COD], no por trazado en ejecución | **PASS** (con limitación) |
| 7 | Estados Q4/Q14 en la matriz | Baja | `HMA_07R_AISLAMIENTO_RED.md` | Corregidos a WARN | verificador | Coherente | — | **PASS** |
**Recuento:** PASS 4 · PARTIAL 3 (brechas 1, 4, 5). Ninguna se declara PASS sin evidencia.

## Hallazgos nuevos de esta pasada (no estaban en el informe original)
`H07R-AUD-F01…F07`, `T01`, `G01` → `HMA07R_FINDINGS.md`. Los más graves: **fail-open de las dos etapas de autorización con datos vacíos/incompletos**, exención no ligada a la configuración, y la **referencia oculta HMA-08 reconstruible desde `main`** (`gen_caso.py`, error mío de publicación inicial). Ninguno se corrige en el código congelado; se solicita autorización para una revisión de código.
