# Cobertura de pruebas por requisito (HMA-07R)
Generado 2026-12-27T20:28:34-0500. Fuente: `TEST_INVENTORY.json` (ejecución real en esta sesión) y `HMA07R_REQUIREMENTS.json`.

## 1. Ejecuciones
| Concepto | Valor |
|---|---|
| Total histórico comunicado | 95 (17+5+3+16+12+18+11+7+6) |
| **Ejecutadas de nuevo ahora** | **146** (las 95 + 2 pruebas de estado añadidas por la auditoría) |
| Aprobadas | 146 |
| Falladas | 0 |
| Omitidas / NOT_TESTED | 0 de las pruebas locales; **`hma_real.py` y cualquier prueba con Hermes+modelo real: NOT_TESTED** (no autorizadas) |
| Duración total | 167.5 s |

**Nota importante sobre la ejecución:** en una primera ejecución conjunta `test_proxy` 08 y 09 **fallaron** (`TimeoutError`) por **colisión de puertos** con `test_proxy_hardening` (11581/11582); reproducido 2/2 (`TEST_INVENTORY_run_con_colision_de_puertos.json`). Aisladas pasan (3/3). El inventario final ejecuta `test_proxy` primero. Es un defecto de aislamiento de las **pruebas** (H07R-AUD-T01), no del proxy; **no se ha corregido** en el código congelado.

## 2. Distribución por componente
| Componente | Pruebas | Simuladas (MOCK) | Con proceso real |
|---|---|---|---|
| HMA-07R2 regresiones F01-F07/T01 | 33 | 0 | 3 |
| adaptador | 17 | 17 | 1 |
| autorizacion | 18 | 3 | 1 |
| configuracion | 11 | 0 | 0 |
| estado | 9 | 0 | 0 |
| guardian | 5 | 0 | 0 |
| incidente HMA-07 | 6 | 0 | 0 |
| perfil LITE | 3 | 3 | 2 |
| proxy (16 originales) | 16 | 16 | 16 |
| proxy (robustez) | 12 | 12 | 0 |
| simulacion integrada (MOCK) | 16 | 16 | 2 |

## 3. Revisión de calidad de las pruebas
- **Sin aserciones** (unittest): ninguna.
- **Con ≤ 1 aserción** (débiles; revisar): 46 → test_hma07r2::F01_cada_comprobacion_obligatoria_de_la_pila_es_necesaria, test_hma07r2::F01_un_estado_distinto_de_PASS_en_la_pila_bloquea, test_hma07r2::F02_cada_comprobacion_obligatoria_de_la_etapa_A_es_necesaria, test_hma07r2::F02_cualquier_estado_no_pass_en_cualquier_comprobacion_deniega, test_hma07r2::F02_el_contexto_de_cada_campo_debe_coincidir, test_hma07r2::cada_defecto_se_detecta, test_hma07r2::config_valida_en_ambas_fases, test_hma07r2::sin_modificar_la_config_global, test_hma07r2::F06_durante_el_cierre_las_peticiones_nuevas_se_rechazan, test_hma07r2::formato_desconocido_o_vacio_no_es_evidencia, test_hma07r2::ipv6_por_defecto_es_warn_aunque_ipv4_este_cortada, test_hma07r2::observe_acepta_un_ejecutor_sintetico….
- **Pruebas que siempre pasan:** no se detectaron por análisis estático (todas tienen aserciones); no se hizo mutación sistemática del código bajo prueba (**NOT_TESTED**), salvo las comprobaciones dinámicas del verificador (6 mutaciones del verificador y los 4 *fail-open* encontrados, que **ninguna de las 97 detectaba**).
- **Excepciones ignoradas:** `test_proxy` 12 (`respuesta_interrumpida`) imprime trazas de `ConnectionResetError` esperadas en el servidor simulado; no se ignoran errores del proxy.
- **Modifican archivos versionados:** test_regresion_lite::comando_sin_herramientas_usa_perfil_minimo, test_regresion_lite::entorno_hacia_hermes_sin_proveedores, test_regresion_lite::payload_efectivo_cero_herramientas_y_no_ejecuta: `test_regresion_lite` reescribe `benchmarks/regresion_lite_mock.jsonl` y crea `audit/tasks/REG_*` (artefactos generados dentro del repositorio; **no tocan originales de proyectos**).
- **Dependientes de orden/entorno:** `test_proxy` ↔ `test_proxy_hardening` (puertos, T01); `test_incidente::el_entorno_hma07_no_se_ha_modificado...` depende de la existencia de `sandbox/hermes_home_hma07` (falla si se borra: es intencionado).
- **Simulaciones que sustituyen al componente validado:** (1) `stack_verify` se prueba contra un Ollama **falso** (formato de `/api/tags` y `/api/ps` asumido; la forma real **no está contrastada**); (2) las pruebas de proxy usan un upstream falso: validan la lógica del proxy, no su comportamiento con Ollama real; (3) `test_adapter_fixtures` usa fixtures de salida `stream-json`, no Hermes real (salvo la 14).
- **Pruebas negativas importantes ausentes (hasta esta auditoría):** informes de autorización vacíos/incompletos; ligadura de la exención a config/modelo; ejecución de `hma_real.py`; Hermes real con modelo real; importación de plugins en ejecución; `ConfigGuard` sobre el home real; Ollama real tras el proxy.

## 4. Cobertura por requisito
| Requisito | Resultado | Pruebas |
|---|---|---|
| H07R-03-002 | PASS | 2 (UNIT_TEST) |
| H07R-04-002 | PASS | 4 (UNIT_TEST) |
| H07R-04-003 | PASS | 2 (UNIT_TEST) |
| H07R-04-004 | PARTIAL | 1 (UNIT_TEST) |
| H07R-04-005 | PASS | 2 (UNIT_TEST) |
| H07R-04-007 | PASS | 1 (STATIC_ANALYSIS) |
| H07R-04-008 | PASS | 18 (UNIT_TEST) |
| H07R-05-001 | PASS | 2 (UNIT_TEST) |
| H07R-05-002 | PASS | 2 (UNIT_TEST) |
| H07R-05-003 | PASS | 4 (UNIT_TEST) |
| H07R-06-002 | PASS | 1 (UNIT_TEST) |
| H07R-08-001 | PASS | 16 (MOCK_VERIFIED) |
| H07R-08-002 | PASS | 2 (MOCK_VERIFIED) |
| H07R-08-003 | PASS | 1 (MOCK_VERIFIED) |
| H07R-08-004 | PASS | 2 (MOCK_VERIFIED) |
| H07R-08-005 | PASS | 3 (MOCK_VERIFIED) |
| H07R-08-006 | PASS | 3 (MOCK_VERIFIED) |
| H07R-08-007 | PARTIAL | 2 (MOCK_VERIFIED) |
| H07R-08-008 | PASS | 3 (MOCK_VERIFIED) |
| H07R-08-009 | PASS | 2 (MOCK_VERIFIED) |
| H07R-09-002 | PARTIAL | 7 (MOCK_VERIFIED) |
| H07R-10-003 | PASS | 1 (UNIT_TEST) |
| H07R-12-002 | PASS | 2 (UNIT_TEST) |
| H07R-12-003 | PASS | 2 (UNIT_TEST) |
| H07R-12-004 | PASS | 4 (UNIT_TEST) |
| H07R-14-003 | PASS | 17 (UNIT_TEST) |
| H07R-09-004 | PASS | 1 (MOCK_VERIFIED) |
| H07R-04-009 | PASS | 4 (AUTOMATED_CHECK) |
| H07R-04-010 | PARTIAL | 2 (UNIT_TEST) |
| H07R-04-011 | PASS | 5 (AUTOMATED_CHECK) |
| H07R2-02-001 | PASS | 2 (UNIT_TEST) |
| H07R2-02-002 | PASS | 2 (UNIT_TEST) |
| H07R2-02-003 | PASS | 4 (UNIT_TEST) |
| H07R2-02-004 | PASS | 2 (UNIT_TEST) |
| H07R2-02-005 | PASS | 3 (UNIT_TEST) |
| H07R2-02-006 | PASS | 3 (UNIT_TEST) |
| H07R2-02-007 | PASS | 3 (UNIT_TEST) |
| H07R2-03-001 | PASS | 1 (UNIT_TEST) |
| H07R2-03-004 | PASS | 6 (UNIT_TEST) |
| H07R2-04-001 | PASS | 2 (UNIT_TEST) |
| H07R2-04-002 | PASS | 3 (UNIT_TEST) |
| H07R2-04-003 | PASS | 6 (UNIT_TEST) |
| H07R2-05-001 | PASS | 8 (MOCK_VERIFIED) |
| H07R2-05-002 | PASS | 4 (UNIT_TEST) |
| H07R2-05-003 | PASS | 29 (MOCK_VERIFIED) |
| H07R2-05-004 | PASS | 1 (UNIT_TEST) |
| H07R2-05-005 | PARTIAL | 1 (STATIC_ANALYSIS) |
| H07R2-06-001 | PASS | 3 (UNIT_TEST) |
| H07R2-08-001 | PASS | 16 (MOCK_VERIFIED) |
| H07R2-08-004 | PASS | 2 (UNIT_TEST) |
| H07R2-10-003 | PASS | 1 (UNIT_TEST) |

- Requisitos **sin ninguna prueba automática** (97): se sostienen en comprobaciones del verificador, análisis estático o revisión de documentos (ver `HMA07R_TRACEABILITY.csv`).
- Pruebas **sin requisito asociado** (16): test_hma07r2::base_completa_autoriza, test_hma07r2::observe_acepta_un_ejecutor_sintetico, test_memguard::cancela_bajo_4gib_y_registra_tiempos, test_memguard::classify_umbrales, test_memguard::lectura_real_y_sobrecarga, test_memguard::no_inicia_escalon_en_hold, test_memguard::normal_sin_cancelacion, test_regresion_lite::comando_sin_herramientas_usa_perfil_minimo, test_regresion_lite::entorno_hacia_hermes_sin_proveedores, test_regresion_lite::payload_efectivo_cero_herramientas_y_no_ejecuta… (cubren comportamiento de la implementación no listado como requisito atómico; no es un defecto).
- Las **93 vs 95**: 95 = cifra comunicada tras HMA-07R; 97 incluye las 2 pruebas nuevas de recuperación de estado.
