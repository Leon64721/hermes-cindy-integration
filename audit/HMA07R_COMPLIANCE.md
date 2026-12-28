# HMA-07R — Cumplimiento de requisitos (matriz permanente)
Generado 2026-12-27T20:28:34-0500 por `audit/verify_requirements.py`. Datos: `HMA07R_REQUIREMENTS.json`, `HMA07R_TRACEABILITY.csv`.

> **Independencia:** esta matriz la produjo un verificador **determinista escrito por el implementador**. **No es una revisión independiente.** Estado: `INDEPENDENT_HUMAN_OR_MODEL_REVIEW_PENDING`. Existe una revisión independiente previa (`AUDITOR_HMA07R.md`, subagente) hecha sobre la versión anterior a las 7 correcciones; la revisión externa de Mónica está pendiente.

## Resumen
| Estado | Requisitos |
|---|---|
| PASS | 114 |
| PARTIAL | 30 |
| FAIL | 0 |
| BLOCKED | 2 |
| NOT_TESTED | 0 |
| NOT_APPLICABLE | 0 |
| DEFERRED | 2 |
| **Total (denominador completo, sin exclusiones)** | **148** |

Un `PASS` exige comprobación automática o prueba acorde; los requisitos de **conducta** (no ejecutar, no abrir, no ampliar permisos) se verifican por ausencia de artefactos cuando es posible y quedan **PARTIAL** (autoatestación) cuando no. Ningún requisito se ha excluido del denominador.

## Correspondencia entre las 18 secciones originales y los 17 grupos del auditor
El mensaje original (recuperado íntegro; copia privada local no publicada, sha256 `8524f9da3ab68398…`) tiene **18 secciones**. El auditor evaluó 17 grupos (R1–R17) porque **agrupó**: §15 (HMA-08/09) y §16 (niveles) en **R14**; y **R17** es transversal (restricciones de §1 y del resto). No se excluyó ninguna sección: aquí cada sección tiene requisitos atómicos propios.

| Sección original | Grupo del auditor | Requisitos atómicos |
|---|---|---|
| §1 Decisión de continuidad y restricciones | R15 + R17 (restricciones y control de cambios) | H07R-01-001…018 |
| §2 Auditoría del repositorio | R1 | H07R-02-* |
| §3 Plugins | R2 | H07R-03-* |
| §4 Preflight y autorización | R3 | H07R-04-* |
| §5 YAML | R4 | H07R-05-* |
| §6 Tiempos | R5 | H07R-06-* |
| §7 Violaciones | R6 | H07R-07-* |
| §8 Proxy | R7 | H07R-08-* |
| §9 Puertos y modelo | R8 | H07R-09-* |
| §10 Incidente y red (parte HMA-07) | R9 | H07R-10-* |
| §11 Matriz de aislamiento | R10 | H07R-11-* |
| §12 CURRENT_STATE | R11 | H07R-12-* |
| §13 Higiene | R12 | H07R-13-* |
| §14 Portabilidad | R13 | H07R-14-* |
| §15 HMA-08A/B/09 y §16 niveles | R14 (agrupados) | H07R-15-001, H07R-16-001 |
| §17 Control de cambios | R15 | H07R-17-* |
| §18 Entregable final | R16 | H07R-18-* |

## HMA-07R2 (mensaje de 14 secciones, 2026-12-27): requisitos H07R2-NN-xxx, `source_section` = 100+NN
| Sección | Contenido | Requisitos |
|---|---|---|
| §1 | autorización y límites | 3 |
| §2 | F01/F02/F04 autorización estricta | 7 |
| §3 | F03 exenciones/aislamiento | 5 |
| §4 | F05 configuración | 3 |
| §5 | F06/F07 proxy y ciclo de vida | 5 |
| §6 | puertos y suite | 3 |
| §7 | G01/G02 | 3 |
| §8 | simulación integrada | 5 |
| §9 | preparación HMA-08A | 3 |
| §10 | V2 | 4 |
| §11 | auditor | 3 |
| §12 | publicación | 3 |
| §13 | cierre | 2 |

## Requisitos no PASS (con limitación y acción)
| ID | Resultado | Limitación | Acción |
|---|---|---|---|
| H07R-01-003 | PARTIAL | Conducta del agente; no hay registro de ajustes verificable desde el repositorio | Revision externa de Monica / registro de la aplicacion |
| H07R-01-004 | PARTIAL | Conducta; verificable solo por el transcript de la sesion | Revision humana del transcript |
| H07R-01-005 | PARTIAL |  |  |
| H07R-01-008 | PARTIAL | Lectura binaria para el hash (autorizada). NO verificable por maquina que no se leyera el contenido; ADEMAS gen_caso.py publicado en main contiene la referencia (ver H07R-01-009) | Generar caso nuevo antes de HMA-08B |
| H07R-01-009 | PARTIAL | gen_caso.py SIGUE publicado en main (2c15d55); defecto mio de la publicacion inicial, detectado y retirado de la rama | Decision del titular sobre main; generar caso nuevo |
| H07R-01-012 | PARTIAL | Autorizacion posterior del titular (decision 3); push pendiente de confirmacion del modo automatico en el momento de redactar |  |
| H07R-01-016 | PARTIAL | Conducta; el escaneo descarta el contenido por diseno |  |
| H07R-01-017 | PARTIAL | Solo el estado de privilegios es verificable por maquina |  |
| H07R-01-018 | PARTIAL | Hash de modelos aprobado en governance/approved_model.json; no se mide el tamano de site-packages |  |
| H07R-02-004 | PARTIAL | Analisis estatico por patrones; 7 archivos de referencia de un experimento cerrado no analizados; lectura integral manual solo de los archivos de seguridad (ver FILE_REVIEW_COVERAGE) |  |
| H07R-03-001 | PARTIAL | 'importado' e 'inicializado' no observados en ejecucion (NOT_TESTED) |  |
| H07R-03-004 | PARTIAL | Diseno; no ejecutado |  |
| H07R-04-004 | PARTIAL | El 'aislamiento' es una comprobacion WARN del preflight; no hay prueba que la ate al contenido de la evidencia de aislamiento |  |
| H07R-04-006 | PARTIAL | Sin prueba automatica de la salida de v1 |  |
| H07R-06-001 | PARTIAL | Semantica leida del codigo de Hermes (inferida); 'un timeout de hijo no cancela al coordinador' no probado en ejecucion |  |
| H07R-08-007 | PARTIAL | Se prueba que el proxy no desvia; que el CLIENTE (Hermes) no tenga otro destino depende de su config (fallback sin configurar) y no esta probado en ejecucion real |  |
| H07R-08-010 | PARTIAL | Revision estatica del log; sin prueba de que no se registren cuerpos |  |
| H07R-09-002 | PARTIAL | Servidor Ollama simulado; contexto efectivo NOT_TESTED hasta cargar el modelo real; 'guardian activo' no verificado por stack_verify |  |
| H07R-09-003 | PARTIAL | No ejecutado |  |
| H07R-11-002 | BLOCKED | Sin prevencion de red bajo los permisos autorizados | Decision del titular (V1/V2/V3) |
| H07R-14-002 | PARTIAL | Version de Vulkan/controlador no registrada (NOT_TESTED) |  |
| H07R-17-002 | PARTIAL | Presentado en la conversacion; sin archivo dedicado hasta el segundo commit |  |
| H07R-17-003 | PARTIAL | Push pendiente de confirmacion del modo automatico en el momento de redactar |  |
| H07R-18-002 | PARTIAL | El auditor encontro 7 brechas (resueltas); la afirmacion previa 'referencia oculta no publicada' resulto incorrecta (gen_caso.py) |  |
| H07R-18-003 | BLOCKED | NETWORK_BLOCKED y USER_AUTHORIZATION_PENDING | Decision del titular |
| H07R-06-004 | PARTIAL | Respuestas por lectura de codigo; no medidas en ejecucion |  |
| H07R-17-004 | PARTIAL | Autorizacion llego despues; el push posterior depende de la confirmacion del modo automatico |  |
| H07R-04-010 | PARTIAL | Mitigado SOLO para el alcance HMA-08A/B. El redisenno general (ligadura de la exencion a config/modelo/presupuesto, uso unico, registro) queda DEFERRED por decision del titular (HMA-07R2 §3) | Fase posterior si se necesitan exenciones |
| H07R2-01-003 | PARTIAL | Instalacion de dependencias: autoatestacion (solo biblioteca estandar + PyYAML ya instalado; ningun requirements nuevo) |  |
| H07R2-03-005 | DEFERRED | DEFERRED por decision expresa del titular (HMA-07R2 §3, 2026-12-27) |  |
| H07R2-05-005 | PARTIAL | Verificado por analisis estatico del lanzador; su ejecucion es RUNTIME_NOT_TESTED |  |
| H07R2-07-002 | DEFERRED | DEFERRED a HMA-08B por decision del titular (HMA-07R2 §7) |  |
| H07R2-09-002 | PARTIAL | Analisis estatico; el comportamiento en ejecucion es RUNTIME_NOT_TESTED |  |
| H07R2-11-003 | PARTIAL | Conducta del implementador; revision externa pendiente (Monica) |  |

## Estados coexistentes (§18 del titular)
| Estado | Valor |
|---|---|
| IMPLEMENTATION_COMPLETE | **Sí, con 4 hallazgos de fail-open/ligadura abiertos** (`HMA07R_FINDINGS.md`) |
| UNIT_TESTS_PASS | **Sí**: 97/97 ejecutadas ahora (colisión de puertos de pruebas documentada) |
| AUDIT_PARTIAL | **Sí** |
| AUDIT_PASS | **No** |
| RUNTIME_NOT_TESTED | **Sí**: `hma_real.py`, tool-calling con qwen3.5:9b, importación de plugins |
| NETWORK_BLOCKED | **Sí** |
| USER_AUTHORIZATION_PENDING | **Sí** (HMA-08A/B/09; revisión externa de Mónica) |

`IMPLEMENTATION_COMPLETE` **no** es autorización operativa.
