# Hallazgos nuevos de la auditoría posterior (sobre el commit de implementación congelado)
Commit auditado: el primero de la rama `review/hma07r-preflight-safety` (implementación). **Ninguno de estos hallazgos se ha corregido en el código congelado**: se registran, se proponen correcciones y se solicita autorización para una revisión de código (instrucción del titular §17). Verificados empíricamente con `audit/verify_requirements.py` (comprobaciones dinámicas que llaman a las funciones reales).

| ID | Gravedad | Componente | Hallazgo | Evidencia | Corrección propuesta | Requisito afectado |
|---|---|---|---|---|---|---|
| H07R-AUD-F01 | **ALTA** | `launch_authorization.authorize_stage_b` | **Fail-open**: un informe de pila con `checks: []` o con un único check PASS autoriza. No exige ids obligatorios. | `authorize_stage_b({"checks":[],...})` → `(True, [])` | Lista de ids obligatorios (puertos, PID, digest, modelo cargado, entorno, proxy, presupuesto); rechazar lista vacía | H07R-04-009 |
| H07R-AUD-F02 | **ALTA** | `authorize_stage_a` | **Fail-open**: secciones vacías (`NETWORK: []`) o sin la comprobación `aislamiento_de_red_del_SO` pasan; si `expected` no trae todas las claves de contexto, no se comparan. | `authorize_stage_a` con 5 secciones vacías → `(True, [])`; `expected={"fase":...}` → `(True, [])` | Ids obligatorios por sección; exigir `expected` completo (`REQUIRED_CTX ⊆ expected`) | H07R-04-002 |
| H07R-AUD-F03 | **ALTA** | `waiver_digest/waiver_valid` | La exención solo liga fase + ids + caducidad + nonce + frase. **No** liga config efectiva, modelo, perfil ni presupuesto; **no** es de un solo uso; **no** registra su utilización. Una exención de compat sirve para cualquier configuración durante su vigencia. | `inspect.getsource(waiver_digest)` sin `config_sha256`/`modelo` | Ligar `config_sha256`, `modelo`, `perfil`, `max_inference`, `deadline_s`; uso único; registro append-only en `local/waiver_use.jsonl`; texto de la condición aceptada | H07R-04-010 |
| H07R-AUD-F04 | MEDIA | `hma_launch_gate.run_preflight` | Lanza el preflight sin comprobar `returncode` y lee un archivo fijo (`PREFLIGHT_v2_ultimo.json`): si el subproceso falla, se reutiliza el informe anterior mientras tenga <300 s y mismo contexto. | lectura de código | Archivo de salida único por ejecución (`--out`), comprobar `returncode` y que `generado_epoch` sea posterior al lanzamiento | H07R-04-011 |
| H07R-AUD-F05 | MEDIA | `config_compose.validate_effective` | No comprueba `max_tasks_per_call ≤ 2`, ausencia de `mcp_servers`/toolsets, `reasoning_effort`, ni presencia de `run_budget_seconds`. La config efectiva actual **sí** cumple (verificado a mano), pero el validador no lo exige. | lectura + inspección de `local/effective_compat.yaml` | Añadir esas comprobaciones al validador y a `test_config_compose` | §11 |
| H07R-AUD-F06 | MEDIA | `inference_proxy` | **No hay cierre ordenado en ejecución normal**: el estado solo pasa a `cerrado` tras cancelación/plazo. Tras una ejecución correcta el lanzador termina el proxy con `terminate()` y el estado queda `activo`; la siguiente ejecución se **BLOQUEA** (`estado_previo_del_proxy_sin_cierre_ordenado`) hasta archivar a mano. Falla cerrado (seguro) pero impracticable. | lectura de `closer()`/`startup_checks()` y de `hma_real.py` | Que el lanzador pida cierre (archivo de cancelación) y espere `cerrado`; o endpoint/argumento `--close-when-idle` | §8 |
| H07R-AUD-F07 | BAJA-MEDIA | `inference_proxy` | `--digest`, `--upstream-pid` y `--allowed-tools` son **opcionales**: si el lanzador los omite, esos controles se saltan en silencio (fail-open por defecto). | `ap.add_argument(...default="")` | Hacerlos obligatorios (`required=True`) en la fase `pilot/compat` | §8 |
| H07R-AUD-T01 | MEDIA (pruebas) | `test_proxy.py` vs `test_proxy_hardening.py` | **Colisión de puertos** (11581/11582 usados por ambas): ejecutadas en la misma sesión, `test_proxy` 08 y 09 fallan por `TimeoutError`. Reproducido 2/2; aisladas pasan 3/3. No es un defecto del proxy. | `audit/TEST_INVENTORY_run_con_colision_de_puertos.json` | Rangos de puertos disjuntos o puertos efímeros | H07R-08-001 |
| H07R-AUD-G01 | **ALTA** (publicación) | `pilot_hma08/gen_caso.py` en `main` (2c15d55) | Mi publicación inicial incluyó el generador que contiene los errores sembrados y sus descripciones: **la referencia oculta de HMA-08 es reconstruible desde `main`**. Corrige mi afirmación anterior de que la referencia no estaba publicada. En la rama de revisión se retira del seguimiento. | `git show 2c15d55:...gen_caso.py` | Generar un caso **nuevo** (otra semilla/errores) antes de HMA-08B; decisión del titular sobre `main` | H07R-01-009 |

## Lo que no es un hallazgo (observado y descartado)
- `hma_real.py` no se ejecutó: sus atributos externos (`Sampler.ext/seen`, `MemGuard.min_avail`, `ConfigGuard.identical`, `ch.ALLOWED_ROOTS`) existen (comprobado por lectura); eso **no** sustituye a una ejecución (RUNTIME_NOT_TESTED).
- Las tres consultas `GET /v1/models/mock-model` rechazadas siguen clasificadas PROTECTION_WORKED/COMPATIBILITY_WARNING.

## Estado tras HMA-07R2 (2026-12-27) — ver `HMA07R2_HALLAZGOS.csv`
| ID | Estado | Corrección (commit `HMA-07R2: cierre de hallazgos…`) |
|---|---|---|
| F01 | CERRADO | ids obligatorios de la pila por puertos, run_id, rechazo de vacío/ajeno |
| F02 | CERRADO | `REQUIRED_CTX` completo + `REQUIRED_A` por sección + informe sellado |
| F03 | MITIGADO (alcance HMA-08A/B); rediseño DEFERRED | perfil experimental sin exenciones; red observada, no declarada |
| F04 | CERRADO | informe por run_id, código de salida, integridad, posterior al lanzamiento |
| F05 | CERRADO | `validate_effective` con lista blanca y 20 comprobaciones |
| F06 | CERRADO | `--close-file` + `finish_proxy` |
| F07 | CERRADO | `--strict` (exit 6) y controles exigidos en la etapa B |
| T01 | CERRADO | puertos efímeros; suites en paralelo y en orden inverso |
| D01 (nuevo) | CERRADO | guardado del estado con cerrojo y reintentos; lectura con reintentos (el defecto se encontró al repetir una prueba intermitente) |
| G01 | DECIDIDO | caso invalidado para evaluación ciega; nuevo caso obligatorio antes de HMA-08B |
| G02 | DECIDIDO | B11: `PUBLIC_HISTORICAL_BENCHMARK` / `NOT_VALID_FOR_FUTURE_BLIND_EVALUATION` |
Los cierres son `UNIT_TEST`/`MOCK_VERIFIED`. Siguen **RUNTIME_NOT_TESTED**: `hma_real.py` extremo a extremo, *tool calling* real de qwen3.5:9b, importación de plugins y comportamiento de Hermes sin red.
