# HMA-07R — Auditoría integral, correcciones y preparación del piloto
Fecha 2026-12-27 · rama local `review/hma07r-preflight-safety` (baseline `main` = 2c15d55) · **No se ejecutó Hermes con el modelo real, ni `hma_real.py`, ni HMA-08A/B/09.** No se abrió la referencia oculta. **ERROR DETECTADO AL PUBLICAR (corrige afirmaciones previas):** el archivo de la referencia no está publicado, pero `pilot_hma08/gen_caso.py` — publicado en `main` (2c15d55) — contiene los errores sembrados y sus descripciones; el cegamiento público de ese caso está **comprometido**. En esta rama se retira del seguimiento (queda local e ignorado); en `main` sigue hasta que usted autorice otra cosa. Antes de HMA-08B hay que generar un caso nuevo. Nada se ha subido a GitHub.
Etiquetas: **V** verificado (prueba o registro) · **I** inferido (código/lectura) · **N** no probado.

## Matriz
| # | Pregunta | Estado | Resumen |
|---|---|---|---|
| 1 | ¿Se inventariaron todos los archivos versionados? | **PASS** | 927/927 en `audit/REPOSITORY_MANIFEST.json` (sha256, clase, tamaño); `REPOSITORY_AUDIT.md` |
| 2 | ¿Código propio revisado? | **PASS** (con brechas declaradas) | 35 archivos analizados estáticamente + código nuevo revisado; 95 pruebas; scripts de benchmark sin prueba propia (**NOT_TESTED** como código) |
| 3 | ¿Información sensible publicada? | **PASS con WARN** | 0 CRITICAL/HIGH; rutas con usuario de Windows (LOW) y un patrón tipo correo en documentación oficial (falso positivo) — `audit/SECURITY_SCAN.md`. No es garantía absoluta |
| 4 | ¿Por qué 4 plugins habilitados? | **WARN (explicado por lectura de código; no reproducido)** | Bootstrap de plugins por defecto de Hermes en el primer arranque del home de pruebas (I código; los recibos de 26-dic confirman la instalación, pero no la causa). `HMA_07R_PLUGINS_Y_PERFIL.md` |
| 5 | ¿Perfil sin plugins innecesarios? | **PASS (config) / N (runtime)** | `config_compose` los mueve a `disabled` y la validación efectiva lo comprueba; que no se importen en ejecución real **no está probado** |
| 6 | ¿Un preflight WARN podía permitir ejecución automática? | **FAIL corregido → PASS** | **Sí**: el lanzador antiguo solo bloqueaba con `BLOCKED` (exit 0 con WARN). Sustituido por `launch_authorization` (WARN sin exención = denegado; ligado a fase, perfil, modelo, proxy, presupuesto, hash de config y frescura). 16 pruebas |
| 7 | ¿Duplicación real de claves YAML? | **FAIL corregido → PASS** | **Confirmada**: el bloque DELEG añadía un segundo `agent:` y PyYAML conservaba el último, perdiendo `run_budget_seconds: 300`; un `plugins:` duplicado ya había generado un `.corrupt`. Ahora composición estructurada + detección de duplicados + `ConfigGuard`. 11 pruebas |
| 8 | ¿Cómo interactúan los límites de tiempo? | **PASS (documentado)** | `HMA_07R_PRESUPUESTOS_DE_TIEMPO.md`; solo el proxy y el vigilante son duros; jerarquía validada por prueba. Detalle "un timeout de hijo no cancela al coordinador": **I** (código), no probado en ejecución real |
| 9 | ¿Qué son las 3 violaciones del proxy? | **PASS** | `GET /v1/models/mock-model`, uno por agente (padre + 2 hijos), rechazado 403: **PROTECTION_WORKED + COMPATIBILITY_WARNING**; sin reintentos ni impacto. No se amplió la lista. `ANALISIS_VIOLACIONES_PROXY.md`. Con Ollama real se espera que no aparezcan (**I**) |
| 10 | ¿El proxy conserva garantías ante fallos? | **PASS** | 16 originales + 12 de robustez: estado sucio sin reinicio de presupuesto, digest, PID ajeno, modelo de respuesta distinto, fallo al guardar/escribir (fail-safe), cancelación en cola y activa, cierre ordenado, sin salto directo a Ollama si el proxy desaparece, herramientas no autorizadas |
| 11 | ¿Se verifica el modelo efectivo del servidor temporal? | **PASS (diseño y pruebas con falsos) / NOT_TESTED (real)** | `stack_verify`: puertos, PID propio, imagen `ollama.exe`, digest de 64 hex, único modelo cargado, entorno del lanzador, contexto (NOT_TESTED hasta cargar). El preflight ya no usa el 11434 como prueba del temporal |
| 12 | ¿CURRENT_STATE coherente y recuperable? | **PASS** | v2 vigente + `HISTORY.jsonl` (35 eventos) + respaldo privado v1; validador y escritura atómica; 7 pruebas |
| 13 | ¿Qué aislamiento real de red se puede conseguir? | **BLOCKED** | Sin prevención bajo permisos actuales: `HMA_07R_AISLAMIENTO_RED.md`. Vías: V1 exención por fase del titular, V2 ventana desconectada, V3 medidas de admin (no autorizadas) |
| 14 | ¿Riesgos pendientes? | **WARN** | 5 riesgos residuales listados abajo; ninguno bloquea las auditorías, el de red bloquea HMA-08A/B |
| 15 | ¿HMA-08A listo para solicitar autorización? | **Técnicamente preparado, NO autorizado** | Puerta devuelve DENEGADO por NETWORK. Faltan: decisión del titular sobre V1/V2/V3 y permiso para ejecutar `hma_real.py` |

## Correcciones de HMA-07R (código nuevo)
`adapters/hma_paths.py`, `config_compose.py`, `launch_authorization.py`, `stack_verify.py`, `multiagent_research/hma_launch_gate.py` y `hma_real.py` (reescrito), `adapters/inference_proxy.py` (endurecido), `hermes_preflight_v2.py` (contexto de fase, no autoriza), `reports/state_tools.py`, `migrate_state.py`, `audit/build_manifest.py`, `security_scan.py`. Rutas absolutas eliminadas de los 9 archivos prioritarios y de 12 scripts/pruebas más.

## Honestidad sobre lo que NO se ha probado
- `hma_real.py` **no se ha ejecutado**: su corrección en vivo (arranque del Ollama temporal, proxy, Hermes) es **NOT_TESTED**; solo se verificó sintaxis, orden de las puertas (prueba estática) y las piezas por separado.
- Compatibilidad de qwen3.5:9b con `delegate_task`, con esquema JSON en turnos de herramientas, memoria multiagente y Kanban: **NOT_TESTED**.
- Que los plugins desactivados no se importen en tiempo de ejecución: **NOT_TESTED**.

## Riesgos residuales
1. **Red**: no prevenida (ver matriz); tráfico de mantenimiento posible; contenido no observable.
2. Un componente de Hermes puede escribir en el HOME (p. ej. copias `.corrupt` ante config duplicada, ya ocurrido) aunque la config sea correcta.
3. Gateways residuales de pruebas anteriores (`--idle-exit`) siguen sin finalizarse (no se finalizan procesos desconocidos).
4. Rutas con el nombre de usuario de Windows en resultados históricos ya públicos (repositorio público; el historial no se reescribe).
5. La cobertura de pruebas del código de benchmarks de las etapas 1-2 es nula como librería.

## Compatibilidad con componentes anteriores
Adaptador 17/17, guardián 5/5, LITE 3/3, proxy 16/16 (+12), autorización 18, config 11, estado 7: **95 pruebas**, sin regresión. `hermes_preflight_v2` conserva `--phase` opcional; `hermes_preflight.py` (v1) intacto salvo ruta derivada.

## Revisión del auditor independiente (`audit/AUDITOR_HMA07R.md`) — brechas y su resolución
| # | Brecha | Resolución |
|---|---|---|
| 1 | Exenciones de WARN fabricables | **Mitigada, no eliminada**: `make_waiver.py` interactivo (frase, nonce, caducidad ≤24 h, sello sha256); `load_waivers` descarta lo no sellado; 2 pruebas nuevas (18 en total). El sello no es firma criptográfica: un proceso local con escritura en `local/` podría fabricar una exención → control **organizativo** (solo el titular la crea; ningún agente) |
| 2 | Copia de evidencia HMA-07 insuficiente | **Resuelta**: 11 archivos (uv.lock con 336 paquetes, facts, logs, recibos; 1,3 MB) en `reports/evidencia_HMA07/` con INDEX.json; no publicada; `INCIDENTE` §9 corregido. El borrado sigue pendiente (D2) |
| 3 | Incoherencia 411/391 MB | **Resuelta**: medido con Python: entorno 391 MiB; `installs` 411 MiB; `cache/uv` 293 MiB; total del home 737 MiB (la cifra "411 MB" era 411 MiB de `installs`) |
| 4 | 35 vs 47 archivos analizados | **Corregido el texto**: 40 de 47 analizados; los 7 restantes son pruebas de referencia de un experimento cerrado |
| 5 | Rutas absolutas en 2 .ps1; Vulkan/recursos | **Documentado** (no refactorizado); versión de Vulkan = NOT_TESTED |
| 6 | Violaciones de las otras 2 regresiones | **Resuelta**: mismas 3 `GET /v1/models/mock-model` en cada una |
| 7 | Q4 en PASS por lectura; Q14 sin estado | **Corregido** (Q4 = WARN, Q14 = WARN) |

## Para el titular (decisiones)
D1 aceptar/no el riesgo de red y por qué vía; D2 destino de `hermes_home_hma07`; D3 aprobar el push de esta rama (ver propuesta de commit en el informe de la conversación).
