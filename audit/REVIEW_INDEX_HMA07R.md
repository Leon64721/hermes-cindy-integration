# Índice de revisión HMA-07R / HMA-07R2 (para Mónica)
Commit de **implementación congelado**: `8ab120c8bfa1c187ca73afd59df68193915c76a4` (rama `review/hma07r-preflight-safety`, base `main` = `2c15d558ee1b`). Versión del índice: 2026-12-27. Los enlaces con rango de líneas apuntan a ese commit; **no** hay implementación duplicada.

## Commits de la rama (orden cronologico)
- `8ab120c` HMA-07R: auditoría integral, puerta de autorización estricta, composición estructurada de configuración, proxy endurecido, migración de estado y sanea
- `97e5c98` HMA-07R: evidencia de auditoria (matriz de 99 requisitos, hallazgos F01-F07/T01/G01, inventario de 97 pruebas, cobertura, indice de revision, estudio 
- `809d02e` HMA-07R2: cierre de hallazgos de autorización, configuración y proxy antes de HMA-08A
- `72cf30a` HMA-07R2: el vigilante del lanzador detiene a Hermes si la red se reconecta durante la ejecución

**HMA-07R2** (correcciones F01–F07, T01, D01): commits `HMA-07R2: …`; matriz en `HMA07R_COMPLIANCE.md` (148 requisitos), resolucion por hallazgo en `HMA07R2_HALLAZGOS.csv`.

> Todo lo de `audit/` y `multiagent_research/HMA_07R_*` posterior al commit de implementación es **documental**. El código funcional **no** se ha modificado desde `8ab120c8`, salvo las 2 pruebas de estado añadidas en `reports/test_state.py` (nota en `TEST_COVERAGE_REQUIREMENTS.md`).

## 1. Código funcional modificado/nuevo
| Archivo | Líneas | Bytes | Requisitos | Funciones/clases (enlace al rango) |
|---|---|---|---|---|
| [`adapters/launch_authorization.py`](../adapters/launch_authorization.py) | 117 | 10708 | H07R-04-002, H07R-04-003, H07R-04-004, H07R-04-005, H07R-04-009, H07R-04-010, H07R2-02-001, H07R2-02-002, H07R2-02-003, H07R2-02-004, H07R2-03-001 | [`_canon`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/launch_authorization.py#L21-L21); [`seal_report`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/launch_authorization.py#L22-L24); [`report_integrity_ok`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/launch_authorization.py#L25-L25); [`_load`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/launch_authorization.py#L27-L29); [`waiver_digest`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/launch_authorization.py#L32-L37); [`waiver_valid`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df681 |
| [`multiagent_research/hma_launch_gate.py`](../multiagent_research/hma_launch_gate.py) | 43 | 4792 | H07R-18-003, H07R-04-011, H07R2-02-005, H07R2-02-006, H07R2-02-007 | [`build`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/multiagent_research/hma_launch_gate.py#L9-L14); [`run_preflight`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/multiagent_research/hma_launch_gate.py#L15-L31); [`evaluate`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/multiagent_research/hma_launch_gate.py#L32-L38) |
| [`audit/make_waiver.py`](../audit/make_waiver.py) | 12 | 1526 | H07R-01-002 |  |
| [`adapters/stack_verify.py`](../adapters/stack_verify.py) | 75 | 7669 | H07R-09-002, H07R-09-004, H07R2-05-002 | [`approved`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/stack_verify.py#L7-L7); [`port_is_free`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/stack_verify.py#L8-L12); [`listener_pid`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/stack_verify.py#L13-L18); [`image_of`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/stack_verify.py#L19-L21); [`_get`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/stack_verify.py#L22-L22); [`_chk`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/stack_verify.py#L23-L23); [`verify_stack` |
| [`adapters/netcheck.py`](../adapters/netcheck.py) | 37 | 3217 | H07R2-03-004, H07R2-10-003 | [`_active_part`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/netcheck.py#L10-L15); [`parse_routes`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/netcheck.py#L16-L22); [`classify`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/netcheck.py#L23-L29); [`_route`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/netcheck.py#L30-L34); [`observe`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/netcheck.py#L35-L37) |
| [`adapters/hma_lifecycle.py`](../adapters/hma_lifecycle.py) | 30 | 2240 | H07R2-05-001, H07R2-05-004, H07R2-08-005 | [`stage_b_expected`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/hma_lifecycle.py#L4-L4); [`read_state`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/hma_lifecycle.py#L5-L11); [`finish_proxy`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/hma_lifecycle.py#L12-L30) |
| [`adapters/config_compose.py`](../adapters/config_compose.py) | 124 | 9338 | H07R-03-002, H07R-05-001, H07R-05-002, H07R-05-003, H07R-05-004, H07R-06-002, H07R-06-003, H07R2-04-001, H07R2-04-002, H07R2-04-003 | [`DuplicateKeyError`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/config_compose.py#L7-L7); [`_UniqueLoader`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/config_compose.py#L8-L8); [`_construct`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/config_compose.py#L9-L15); [`load_unique`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/config_compose.py#L18-L22); [`find_duplicates`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/config_compose.py#L23-L25); [`deep_merge`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/confi |
| [`adapters/inference_proxy.py`](../adapters/inference_proxy.py) | 193 | 16419 | H07R-07-003, H07R-08-002, H07R-08-003, H07R-08-004, H07R-08-005, H07R-08-006, H07R-08-007, H07R-08-008, H07R-08-009, H07R-08-010, H07R2-05-001, H07R2-05-002, H07R2-05-003, H07R2-05-004 | [`_failsafe`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/inference_proxy.py#L20-L22); [`save`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/inference_proxy.py#L24-L36); [`log`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/inference_proxy.py#L37-L40); [`expired`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/inference_proxy.py#L41-L41); [`closing`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/inference_proxy.py#L42-L42); [`cancelled`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/inference_proxy.py#L43-L46); [`H |
| [`adapters/hermes_preflight_v2.py`](../adapters/hermes_preflight_v2.py) | 84 | 10731 | H07R-09-001 | [`add`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/hermes_preflight_v2.py#L11-L11); [`get`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/hermes_preflight_v2.py#L12-L12); [`cfg_text`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/hermes_preflight_v2.py#L13-L15); [`_arg_early`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/hermes_preflight_v2.py#L16-L16); [`_arg`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/hermes_preflight_v2.py#L76-L77) |
| [`adapters/cindy_hermes.py`](../adapters/cindy_hermes.py) | 238 | 15538 |  | [`TaskError`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/cindy_hermes.py#L26-L27); [`RunResult`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/cindy_hermes.py#L30-L31); [`_is_reparse`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/cindy_hermes.py#L34-L36); [`safe_path`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/cindy_hermes.py#L38-L52); [`validate_task`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/cindy_hermes.py#L54-L85); [`build_env`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/cindy_hermes.py#L88-L94);  |
| [`adapters/hma_paths.py`](../adapters/hma_paths.py) | 12 | 1156 | H07R-14-001 | [`lab`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/adapters/hma_paths.py#L10-L10) |
| [`multiagent_research/hma_real.py`](../multiagent_research/hma_real.py) | 150 | 17305 | H07R-01-001, H07R-04-007, H07R-09-003, H07R2-05-005, H07R2-09-002 | [`query`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/multiagent_research/hma_real.py#L13-L25); [`fp`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/multiagent_research/hma_real.py#L26-L33); [`dns`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/multiagent_research/hma_real.py#L34-L36); [`blocked`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/multiagent_research/hma_real.py#L37-L38); [`archive_previous`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/multiagent_research/hma_real.py#L39-L42); [`main`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/multiagent_research/hma |
| [`reports/state_tools.py`](../reports/state_tools.py) | 43 | 3043 | H07R-12-002, H07R-12-003, H07R-12-004 | [`now_iso`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/reports/state_tools.py#L8-L8); [`atomic_write`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/reports/state_tools.py#L9-L14); [`validate`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/reports/state_tools.py#L15-L42); [`sha256_file`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/reports/state_tools.py#L43-L43) |
| [`reports/migrate_state.py`](../reports/migrate_state.py) | 42 | 6115 | H07R-12-001, H07R-12-005 | [`live_processes`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/reports/migrate_state.py#L6-L8); [`build`](https://github.com/Leon64721/hermes-cindy-integration/blob/8ab120c8bfa1c187ca73afd59df68193915c76a4/reports/migrate_state.py#L9-L34) |

## 2. Pruebas
| Archivo | Líneas | Qué valida |
|---|---|---|
| [`adapters/test_launch_authorization.py`](../adapters/test_launch_authorization.py) | 91 | política de autorización, exenciones heredadas, etapa B |
| [`adapters/test_hma07r2.py`](../adapters/test_hma07r2.py) | 210 | HMA-07R2: F01–F07, red, config, puertos (33) |
| [`multiagent_research/test_integrado_simulado.py`](../multiagent_research/test_integrado_simulado.py) | 161 | simulación integrada MOCK + puerta F04 (16) |
| [`adapters/test_config_compose.py`](../adapters/test_config_compose.py) | 51 | composición de config, plugins, restauración |
| [`multiagent_research/test_proxy.py`](../multiagent_research/test_proxy.py) | 122 | 16 casos del proxy (script propio) |
| [`multiagent_research/test_proxy_hardening.py`](../multiagent_research/test_proxy_hardening.py) | 97 | 12 casos de robustez |
| [`reports/test_state.py`](../reports/test_state.py) | 32 | estado, validación, escritura atómica, recuperación |
| [`multiagent_research/test_incidente_hma07.py`](../multiagent_research/test_incidente_hma07.py) | 30 | regresión del incidente HMA-07 |
| [`adapters/test_adapter_fixtures.py`](../adapters/test_adapter_fixtures.py) | 87 | adaptador (17) |
| [`adapters/test_memguard.py`](../adapters/test_memguard.py) | 40 | guardián (5) |
| [`adapters/test_regresion_lite.py`](../adapters/test_regresion_lite.py) | 45 | perfil LITE (3) |

## 3. Informes y evidencia (navegar en este orden)
| Documento | Contenido |
|---|---|
| [`audit/HMA07R_COMPLIANCE.md`](../audit/HMA07R_COMPLIANCE.md) | matriz resumen, estados coexistentes, correspondencia 18 secciones↔17 grupos (109 líneas) |
| [`audit/HMA07R_TRACEABILITY.csv`](../audit/HMA07R_TRACEABILITY.csv) | requisitos atómicos (CSV) (149 líneas) |
| [`audit/HMA07R_REQUIREMENTS.json`](../audit/HMA07R_REQUIREMENTS.json) | mismos con comprobaciones ejecutadas (168 KiB) |
| [`audit/HMA07R_FINDINGS.md`](../audit/HMA07R_FINDINGS.md) | **hallazgos nuevos F01–F07, T01, G01** (34 líneas) |
| [`audit/AUDITOR_HMA07R.md`](../audit/AUDITOR_HMA07R.md) | informe ORIGINAL del auditor independiente (conservado) (167 líneas) |
| [`audit/AUDITOR_HMA07R_RECHECK.md`](../audit/AUDITOR_HMA07R_RECHECK.md) | reevaluación de las 7 brechas (22 líneas) |
| [`audit/HMA07R2_HALLAZGOS.csv`](../audit/HMA07R2_HALLAZGOS.csv) | **resolución de F01–F07, T01, D01, G01, G02 (estado anterior → nuevo)** (12 líneas) |
| [`multiagent_research/HMA_08A_PREPARACION.md`](../multiagent_research/HMA_08A_PREPARACION.md) | **preparación de HMA-08A y conclusión READY_FOR_USER_AUTHORIZATION_HMA08A** (42 líneas) |
| [`multiagent_research/HMA_V2_PROCEDIMIENTO.md`](../multiagent_research/HMA_V2_PROCEDIMIENTO.md) | **procedimiento V2 paso a paso para el titular** (34 líneas) |
| [`governance/B11_CLASIFICACION.json`](../governance/B11_CLASIFICACION.json) | G02 (0 KiB) |
| [`governance/HMA08_REFERENCE_HASH.json`](../governance/HMA08_REFERENCE_HASH.json) | G01 (solo hashes) (1 KiB) |
| [`audit/TEST_INVENTORY.json`](../audit/TEST_INVENTORY.json) | 95+2 pruebas, una fila por prueba (125 KiB) |
| [`audit/TEST_INVENTORY_run_con_colision_de_puertos.json`](../audit/TEST_INVENTORY_run_con_colision_de_puertos.json) | primera ejecución con las 2 fallas por colisión (57 KiB) |
| [`audit/TEST_COVERAGE_REQUIREMENTS.md`](../audit/TEST_COVERAGE_REQUIREMENTS.md) | cobertura por requisito y calidad de pruebas (98 líneas) |
| [`audit/FILE_REVIEW_COVERAGE.csv`](../audit/FILE_REVIEW_COVERAGE.csv) | cobertura de revisión por archivo (qué se leyó íntegro y qué solo se validó automáticamente) (87 líneas) |
| [`audit/AUTORIZACION_MODELO_DE_CONFIANZA.md`](../audit/AUTORIZACION_MODELO_DE_CONFIANZA.md) | modelo de confianza de la exención (34 líneas) |
| [`multiagent_research/HMA_07R_CONFIG_IMPACTO_RETROSPECTIVO.md`](../multiagent_research/HMA_07R_CONFIG_IMPACTO_RETROSPECTIVO.md) | configuración/plugins y matriz retrospectiva (30 líneas) |
| [`multiagent_research/HMA_07R_GARANTIAS_PROXY.md`](../multiagent_research/HMA_07R_GARANTIAS_PROXY.md) | garantías del proxy vs dependientes de otros (25 líneas) |
| [`multiagent_research/HMA_07R_AISLAMIENTO_RED.md`](../multiagent_research/HMA_07R_AISLAMIENTO_RED.md) | matriz de aislamiento de red (20 líneas) |
| [`multiagent_research/HMA_07R_V2_VIABILIDAD.md`](../multiagent_research/HMA_07R_V2_VIABILIDAD.md) | viabilidad V2 (sin ejecución) (41 líneas) |
| [`multiagent_research/INCIDENTE_HMA07.md`](../multiagent_research/INCIDENTE_HMA07.md) | incidente HMA-07 corregido (75 líneas) |
| [`multiagent_research/ANALISIS_VIOLACIONES_PROXY.md`](../multiagent_research/ANALISIS_VIOLACIONES_PROXY.md) | las 3(+6) violaciones (27 líneas) |
| [`multiagent_research/HMA_07R_AUDITORIA_INTEGRAL.md`](../multiagent_research/HMA_07R_AUDITORIA_INTEGRAL.md) | informe integral HMA-07R (54 líneas) |
| [`audit/REPOSITORY_AUDIT.md`](../audit/REPOSITORY_AUDIT.md) | inventario del repositorio (109 líneas) |
| [`audit/SECURITY_SCAN.md`](../audit/SECURITY_SCAN.md) | higiene local sin valores (20 líneas) |
| [`REPRODUCIBILIDAD.md`](../REPRODUCIBILIDAD.md) | entorno y pruebas reproducibles (26 líneas) |

## 4. Reproducir las pruebas SIN inferencia (PowerShell normal, sin administrador, sin red externa)
```powershell
cd <raíz del repositorio>
python -W ignore audit\run_tests_inventory.py        # 146 pruebas (≈3 min); test_proxy se ejecuta primero (colisión de puertos T01)
python -W ignore audit\verify_requirements.py       # regenera HMA07R_REQUIREMENTS.json / TRACEABILITY.csv
python -W ignore audit\build_reports.py             # COMPLIANCE y TEST_COVERAGE
python multiagent_research\hma_launch_gate.py compat  # evalúa la autorización; NO arranca nada (hoy: DENEGADO)
```
**No ejecutar** `multiagent_research\hma_real.py` (no autorizado).

## 5. Qué comprobar en GitHub
1. `main` sigue en `2c15d558ee1b`; la rama contiene el commit de implementación `8ab120c8bfa1` y el commit documental.
2. Que **no** aparezcan: `local/`, `sandbox/hermes_home_*`, `reports/evidencia_HMA07/`, `pilot_hma08/_ref/`, `gen_caso.py`, `waivers.json` (excepto `examples/`).
3. Los hallazgos F01–F03: reproducir con `audit/verify_requirements.py` (comprobaciones dinámicas `policy_*`).
4. Que `HMA07R_COMPLIANCE.md` no declare `AUDIT_PASS`.

## 6. Limitaciones pendientes
Independencia (revisión de Mónica), RUNTIME_NOT_TESTED (`hma_real.py`, tool-calling real, importación de plugins), NETWORK_BLOCKED, 4 requisitos FAIL (F01–F04), gen_caso.py aún en `main`.
