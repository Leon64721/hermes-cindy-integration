# HMA-08A — Preparación (NO ejecutado)
**Conclusión de este ciclo: `READY_FOR_USER_AUTHORIZATION_HMA08A`.** Significa que *podemos pedirte la autorización y preparar la ventana V2*. **No** significa que la ejecución esté autorizada, ni que el aislamiento en ejecución o el *tool calling* real de qwen3.5:9b estén demostrados.

## Configuración objetivo (fijada en código; ver `config_compose.TIEMPOS["compat"]`, `hma_launch_gate`)
| Elemento | Valor | Dónde se impone |
|---|---|---|
| Misión | Cindy (propietaria, aceptación) | humana |
| Coordinador | Hermes, solo `delegate_task` (`-t delegation`) | `hma_real` + proxy `--allowed-tools delegate_task` (otra herramienta ⇒ rechazo y cancelación) |
| Trabajadores | 2: documental y cuantitativo, **sin herramientas** | `delegation.max_tasks_per_call = 2`, `oneshot_max_children = 2`, `inherit_mcp_toolsets = false` |
| Modelo / servidor | qwen3.5:9b, Ollama temporal 127.0.0.1:11500 (digest completo verificado) | etapa B + proxy `--digest` |
| Proxy | 127.0.0.1:11592, `--strict`, destino fijo | proxy |
| Concurrencia / profundidad | 1 inferencia a la vez, 1 hijo a la vez, profundidad 1 | proxy (semáforo) + config |
| Presupuesto | **4 inferencias** (padre+hijos+reintentos), **420 s** totales | proxy (`--max-inference 4`, `--deadline-s 420`) |
| Tiempos internos | hijo 150 s < run_budget 380 s < proxy 420 s < watcher 440 s | `check_hierarchy` |
| Razonamiento | `reasoning_effort: none` | config efectiva validada |
| Material | 100 % sintético (mismo caso de HMA-07 «compat»: cifra 52 % vs 48/100) | `hma_real.query()` |
| Red | **sin ruta por defecto** (V2), observada en A, B y cada 5 s | `netcheck` |

## Recorrido esperado
1) el padre interpreta y llama a `delegate_task` con 2 tareas; 2) hijo documental; 3) hijo cuantitativo; 4) el padre consolida. Son exactamente 4 inferencias: **no hay margen para reintentos** (cualquier reintento de Hermes agota el presupuesto y se registra, sin ampliar límites).
## Reglas de honestidad del experimento
- No se simulan llamadas de herramientas ni se modifican respuestas. Si Qwen no emite una llamada válida a `delegate_task`, se registra tal cual y se clasifica el origen (MODELO/HERMES/ADAPTADOR/PROXY/PROVEEDOR/CONFIGURACIÓN/ENTORNO/CONTRATO DE HERRAMIENTAS/BENCHMARK/EVALUADOR).
- Si se agota el presupuesto o el tiempo, se registra la causa y **no se amplía** automáticamente.
- El resultado se evalúa después con Python independiente (cifras) y las pruebas de infraestructura (ver `hma_real.py` → `post_run`, `hijos`, `tool_use`).
## Qué está resuelto y qué NO (para la decisión)
| Condición crítica | Estado |
|---|---|
| F01/F02/F04 autorización A/B estricta, por ejecución, sellada | RESUELTO (UNIT_TEST + MOCK_VERIFIED) |
| F03 exenciones | MITIGADO: el perfil experimental no las admite; aislamiento observado; rediseño general DEFERRED |
| F05 config efectiva | RESUELTO (STATICALLY_VERIFIED) |
| F06/F07 proxy: cierre y controles obligatorios | RESUELTO (MOCK_VERIFIED con proxy real y Ollama falso) |
| T01 puertos de pruebas | RESUELTO |
| Defecto D01 (lector del estado ⇒ auto-cancelación) | RESUELTO, con regresión que falla con el comportamiento antiguo |
| Red durante la ejecución | **RUNTIME_NOT_TESTED**: la observación es de un instante/cada 5 s; no hay prevención; depende de tu desconexión |
| `hma_real.py` de extremo a extremo | **RUNTIME_NOT_TESTED**: nunca se ha ejecutado (su lógica se prueba por partes: puerta, proxy, etapa B, ciclo de vida) |
| Qwen3.5:9b emite `delegate_task` válido | **NO DEMOSTRADO** (es lo que mide HMA-08A) |
| Hermes sin red: intentos de mantenimiento que consuman tiempo | **NO OBSERVADO** (el ensayo del paso 6 no lo cubre; lo cubre la propia ejecución, con límites duros) |
| Plugins desactivados no se importan | **NOT_TESTED** (config verificada, ejecución no observada) |
| G01 caso ciego de HMA-08B | **ABIERTO para 08B** (nuevo caso obligatorio; no bloquea 08A) |
## Decisiones que necesito de ti
1. ¿Autorizas HMA-08A (4 inferencias, 420 s, material sintético) en una ventana V2 atendida? (ver `HMA_V2_PROCEDIMIENTO.md`)
2. ¿Cuándo? (necesitarás ≈15 min sin Internet; Cindy en pausa).
