# AUDITOR_HMA07R — Auditoría independiente de HMA-07R
Fecha: 2026-12-27 · Rama `review/hma07r-preflight-safety` · baseline `2c15d55` · Solo lectura (no se ejecutó Hermes, Ollama, `hma_real.py`; no se abrió `pilot_hma08\_ref`; no se mostraron secretos; sin push).
Pruebas ejecutadas por el auditor: `adapters\test_config_compose.py` → 11 OK · `adapters\test_launch_authorization.py` → 16 OK · `reports\test_state.py` → 7 OK. El resto de pruebas (proxy 16+12, adaptador, memguard, etc.) **no las ejecuté**: arrancan procesos. De ellas solo vi el código y `test_proxy_resultado.json`.

## Tabla R1–R17
| Req | Estado | Evidencia principal |
|---|---|---|
| R1 Auditoría del repo | **PARCIAL** | Ver R1 abajo |
| R2 Plugins | **CUMPLIDO** | `HMA_07R_PLUGINS_Y_PERFIL.md`, `adapters\config_compose.py`, `local\effective_*.yaml` |
| R3 Preflight ≠ autorización | **CUMPLIDO** (con una brecha de integridad de exenciones) | `adapters\launch_authorization.py`, `multiagent_research\hma_launch_gate.py`, `hma_real.py` |
| R4 YAML | **CUMPLIDO** | `config_compose.py` + 11 pruebas OK |
| R5 Presupuestos de tiempo | **CUMPLIDO** | `HMA_07R_PRESUPUESTOS_DE_TIEMPO.md` = `config_compose.TIEMPOS` |
| R6 3 violaciones del proxy | **CUMPLIDO** | `reg_base_proxy.jsonl`, `ANALISIS_VIOLACIONES_PROXY.md` |
| R7 Proxy / pruebas | **CUMPLIDO** (no ejecuté las pruebas del proxy) | `inference_proxy.py`, `test_proxy.py`, `test_proxy_hardening.py`, `test_proxy_resultado.json` |
| R8 Puertos / modelo efectivo | **CUMPLIDO** | `adapters\stack_verify.py` |
| R9 Incidente HMA-07 | **PARCIAL** | Ver R9 abajo |
| R10 Matriz de aislamiento de red | **CUMPLIDO** | `HMA_07R_AISLAMIENTO_RED.md` |
| R11 CURRENT_STATE | **CUMPLIDO** | `reports\CURRENT_STATE.json`, `HISTORY.jsonl`, `state_tools.validate` |
| R12 Higiene del repo público | **CUMPLIDO** | `audit\SECURITY_SCAN.md`, `.gitignore`, `examples\` |
| R13 Portabilidad | **PARCIAL** | Ver R13 abajo |
| R14 HMA-08A/B/09 y niveles | **CUMPLIDO** | `HMA_07R_ALCANCE_Y_NIVELES.md`, `governance\HMA08_REFERENCE_HASH.json` |
| R15 Control de cambios | **CUMPLIDO** | `git log/reflog/branch`, instalación de Hermes sin cambios |
| R16 Entregable integral | **PARCIAL** | Ver R16 abajo |
| R17 Restricciones | **CUMPLIDO** | no hay `HMA_real_*.json`; modelos sin cambios |

## Detalle por requisito

**R1 — PARCIAL.**
- Verificado: `git ls-tree -r --name-only 2c15d55 | wc -l` = **927**. `git ls-files` = 928, porque el índice incluye 2 `examples/` añadidos y 1 borrado (`sandbox/hermes_home_test/config.yaml`). `REPOSITORY_MANIFEST.json` tiene 927 entradas con ruta, clase, bytes y sha256. Las clases usadas son las pedidas (no hay PRIVATE_OR_EXCLUDED en archivos, solo la lista de excluidos). Rama, commit, modificados (23), no versionados nuevos, excluidos (13) y tamaño por directorio están en `REPOSITORY_AUDIT.md`.
- Falta o está flojo:
  - `REPOSITORY_AUDIT.md` dice "35 archivos .py/.ps1 analizados", pero la tabla tiene 40 filas y el baseline contiene **47** `.py/.ps1`. No se dice cuáles faltan (7 sin revisión funcional).
  - Las columnas de revisión funcional son banderas P/R/W/T/C/X/E. Casi todas las "Responsabilidad" son el texto genérico "script de experimento/benchmark de etapas 1-2". No hay dependencias ni entradas/salidas por archivo.
  - "No versionados nuevos (34)" cuenta 4 directorios `audit/tasks/REG_*` como entradas. El número real de archivos no se desglosa.
  - Los archivos `.py` nuevos de HMA-07R no están en el manifiesto; solo se remite al documento integral.
  - Acción: ampliar la tabla a los 47 archivos, con columnas de entradas/salidas/dependencias, y desglosar los no versionados por archivo.

**R2 — CUMPLIDO.**
- El documento distingue instalado / habilitado / importado / inicializado / herramientas / comunicación. Admite que "importado" e "inicializado" son **no demostrados**. Es honesto.
- `local\effective_compat.yaml` y `effective_pilot.yaml` tienen `plugins.enabled: []` y los 4 nombres en `disabled`. `_default_plugins_installed` se conserva y no se desinstala nada.
- Las configuraciones previas **no** desactivaban los plugins. Confirmado: en el `hma_real.py` del baseline, `DELEG` solo añadía bloques `delegation`/`security`/`model_catalog`.
- Perfil HERMES-ORCHESTRATOR: tabla de permisos con justificación (solo `delegation`; el proxy impone `--allowed-tools delegate_task`).
- Límite declarado: no está demostrado que los plugins no se importen en ejecución real.

**R3 — CUMPLIDO.**
- El `hma_real.py` del baseline solo bloqueaba si `"BLOCKED" in pfj["secciones"].values()`, así que WARN con exit 0 pasaba. Es el defecto que se corrigió.
- Ahora `main()` llama a `gate.evaluate(MODE)` antes de cualquier `Popen`. La prueba `test_el_lanzador_usa_la_politica` lo comprueba por posición en el código, y que no queda `"BLOCKED" in pfj`.
- `authorize_stage_a` exige contexto igual al esperado en fase, perfil, modelo, puerto del proxy, `max_inference`, `deadline_s` y sha256 de la config. Exige informe con menos de 300 s, secciones completas y todo PASS/INFO. WARN solo pasa con exención `titular` + misma fase + mismo id + sin caducar. BLOCKED/ERROR/desconocido no se pueden eximir.
- `authorize_stage_b` exige todo PASS; el único NOT_TESTED permitido es `contexto_efectivo`, diferido.
- La exención de compat no vale para pilot, porque la exención está ligada a la fase y el informe a la fase. Hay prueba.
- **Brecha:** `local\waivers.json` es un JSON cuyo `"autorizado_por": "titular"` es solo texto. Cualquier proceso con escritura en `local\` podría fabricar una exención. No hay firma, hash ni confirmación. Acción: exigir hash o firma de la exención, o que el lanzador pida confirmación interactiva en consola; registrar el sha256 de la exención usada en el informe.
- `waivers.json` no existe hoy, así que la puerta deniega. Coherente con lo que afirma el documento.

**R4 — CUMPLIDO.**
- `load_unique` rechaza claves duplicadas en cualquier nivel. `compose` fusiona en profundidad, vuelve a parsear la salida y verifica que no hay duplicados.
- `ConfigGuard` hace copia de respaldo `.hma_guard`, restaura con `atexit`, tras excepción y tras cierre brusco, y comprueba bytes idénticos.
- Pruebas en las 11 OK: duplicado detectado, la concatenación antigua duplica `agent`, una sola sección `agent` con valores conservados, restauración tras excepción, cancelación y cierre brusco.
- `local\effective_*.yaml` tienen exactamente 1 `^agent:`.

**R5 — CUMPLIDO.**
- `TIEMPOS`: compat deadline 420 s, 4 inferencias, `run_budget` 380, `child_timeout` 150, 6 turnos, 3 iteraciones. Pilot 1200 s, 8 inferencias, 1100, 300, 8 turnos, 4 iteraciones. `check_hierarchy` exige hijo < run_budget < proxy.
- Coincide con el documento de presupuestos. Los máximos no se han aumentado.
- Antes `child_timeout_seconds` era 400; ahora es menor.
- Concurrencia: el semáforo del proxy = 1.
- Matices de semántica ("blando", "por inactividad", "un timeout de hijo no cancela al coordinador") están marcados [COD]. Encontré que `run_budget_seconds` existe en `agent_init.py` de Hermes. No verifiqué el resto de la semántica en el código; sigue siendo inferencia.

**R6 — CUMPLIDO.**
- `reg_base_proxy.jsonl` tiene **exactamente 3** violaciones: req 3, 8 y 12, todas `GET /v1/models/mock-model` → `ruta_no_autorizada`/403. Coincide con el análisis. `reg_base_proxy_state.json`: violaciones 3, inferencias 4/8.
- Clasificación PROTECTION_WORKED + COMPATIBILITY_WARNING. La atribución a padre + 2 hijos está etiquetada INFERIDA. La lista de endpoints no se amplió: `META` no incluye la ruta.
- Observación: `reg_budget_proxy.jsonl` y `reg_schema_proxy.jsonl` tienen cada uno otras 3 violaciones idénticas. El análisis solo cubre `base`; no lo dice.

**R7 — CUMPLIDO (por lectura; no ejecuté).**
- `test_proxy_resultado.json` tiene las **16 pruebas originales con los mismos nombres** que el baseline, todas PASS. El diff de `test_proxy.py` es solo la ruta relativa.
- `test_proxy_hardening.py` tiene **12** pruebas: estado sucio sin reinicio de presupuesto, terminación inesperada, digest, PID ajeno, modelo de respuesta distinto, fallo al guardar estado, fallo al escribir evidencia, cancelación en cola y activa, cierre ordenado, sin salto directo a Ollama, herramienta no autorizada, sin destino variable.
- El código lo respalda: `startup_checks` (estado previo, PID por netstat, digest), `_failsafe`, `closer`, `allowed_tools`.
- Inferencia vs metadatos: cubierto por 14a/14b/14c originales.
- Nota: el digest solo se comprueba al arrancar el proxy, no por petición. Es razonable, porque la respuesta sí se compara por nombre de modelo.

**R8 — CUMPLIDO.**
- `stack_verify.verify_stack` comprueba: puerto 11434 rechazado como temporal o proxy; PID del listener = PID lanzado; imagen `ollama*`; digest completo de 64 hex contra `governance\approved_model.json` (verificado: 64 hex); solo el modelo aprobado cargado; contexto efectivo NOT_TESTED hasta cargar; entorno del lanzador; proxy responde; presupuesto intacto.
- `post_run_verify` cruza los POST del log de Ollama con las inferencias del proxy.
- El preflight v2 rotula el 11434 como "NO prueba la identidad del servidor temporal".
- No se ejecutó con modelo real: correcto y declarado.

**R9 — PARCIAL.**
- Cumplido:
  - `INCIDENTE_HMA07.md` ya no afirma ausencia de transferencia. Dice [NO DEM] y "no puede descartarse".
  - Distingue 336 (lockfile) / 115 (instaladas) / 391 MiB de entorno / caches.
  - `sandbox\hermes_home_hma07` existe, con `installs\fcb60678b13d544d` de ~430 MB y `cache\uv` de ~307 MB (293 MiB).
  - `reports\evidencia_HMA07/` está en `.gitignore` (`git check-ignore` lo confirma) y no está versionado.
- Brechas:
  1. La copia de evidencia contiene **solo 3 archivos (~1 KB en total)**: `latest.json` y 2 recibos `pm_*`. El propio §9 del incidente dice que habría que copiar recibos, `facts.json`, `uv.lock` y registros (~7 MB), y también que "no lo he hecho". El texto contradice la carpeta existente: ni `uv.lock` ni los logs (`default-plugins.log`, `gateway.log`) están copiados. Si se borra `hermes_home_hma07` (decisión D2) se perdería esa evidencia.
  2. §8b dice "Total ≈ 411 MB… la cifra incluye cachés; el entorno son 391 MiB". Es **incoherente**: 391 MiB = 410 MB, es decir, el entorno solo. Con cachés (`cache\uv` ≈ 307 MB + catálogo ~7 MB) el total es mucho mayor. Esta confusión entre MB/MiB y "con/sin cachés" es justo lo que el titular pidió separar.
  3. El tamaño actual de `installs` (429,8 MB) difiere del 410,25 MB del test; la prueba lo excluye por `__pycache__`. No se explica en el texto.
- Acción: copiar a `reports\evidencia_HMA07\` `uv.lock`, `facts.json` y los logs, con su sha256; reescribir §8b con cifras desglosadas y unidades; actualizar §9.

**R10 — CUMPLIDO.**
- La matriz de 8 opciones tiene requisitos, nivel de aislamiento, admin, impacto en Cindy/Ollama/otros, reversibilidad, riesgo residual y evidencia.
- No recomienda cambios administrativos: 5/6/7 aparecen "NO autorizada". Dice "vigilancia ≠ prevención" y marca HMA-08A/B BLOCKED.
- Matiz: la opción 4 (desconectar la red) "No probado". Está declarado.

**R11 — CUMPLIDO.**
- `state_tools.validate(CURRENT_STATE.json)` devuelve `[]`.
- Tiene todos los campos obligatorios; `updated_at` con zona (`-05:00`). `completed_stages` = ETAPA_1/2. `operations` marca B08–B11 y `VIDEOS_10` como COMPLETED; `videos.pendientes_confirmados` = 0. `HISTORY.jsonl` tiene 35 líneas.
- `local\backup_private\CURRENT_STATE_v1_*.json` existe y `local/` está ignorado. Las 7 pruebas de estado pasan, incluida la escritura atómica.
- Observación: `current_task` refleja HMA-07R en curso, correcto.

**R12 — CUMPLIDO.**
- `SECURITY_SCAN.md` no imprime valores y declara explícitamente que no es garantía.
- Mi grep sobre `git grep 2c15d55` y los archivos nuevos: `ghp_`, `sk-`, `-----BEGIN`, `AKIA`, `xox*`, `hf_` → **0 coincidencias**. `github_pat_` solo aparece en `audit\security_scan.py` (el propio patrón).
- `.gitignore` mejorado: `.env`, `*.key`, `*.pem`, `auth.json`, `*credentials*`, `*cookies*`, `*.db`, `local/`, `sandbox/*`, `_ref`.
- `examples\` separa la config de ejemplo de la real. `sandbox/hermes_home_test/config.yaml` figura como borrado del índice (`D`).
- `POLITICA_SANEAMIENTO.md` existe y es razonable.
- Reserva: 317 archivos con IDs de sesión y 34 con la ruta de usuario de Windows siguen públicos en el baseline. Está declarado como LOW.

**R13 — PARCIAL.**
- Cumplido: en `hma_real.py`, `hma_launch_gate.py`, `hermes_preflight_v2.py`, `inference_proxy.py`, `memguard.py`, `cindy_hermes.py`, `config_compose.py`, `stack_verify.py`, `launch_authorization.py` y `examples/` no hay `E:\PROYECTOS` ni `LEON6`. Las rutas se derivan en `hma_paths.py`.
- Residuos:
  - `hma_paths.OLLAMA_MODELS_DIR` por defecto es `E:\Ollama_Models`.
  - `cindy_hermes.py` usa `C:\Windows` como respaldo.
  - `adapters\hermes_clean.ps1` y `audit\watch_port_20128.ps1` conservan `E:\PROYECTOS\...`.
  - `REPRODUCIBILIDAD.md` dice que las rutas absolutas restantes están "solo en scripts históricos de benchmarks/pilotos". Eso no es exacto: `hermes_clean.ps1` y `watch_port_20128.ps1` no son benchmarks. `benchmarks/*` y `pilots/*` mantienen 1–3 rutas absolutas.
- `REPRODUCIBILIDAD.md` incluye SO, Python, Hermes+commit, Ollama, modelo+digest, contexto/FA/KV, y las pruebas con/sin modelo. **Faltan**: versión/driver de Vulkan, versión exacta de las dependencias de Hermes (solo "ninguna añadida") y cifras de recursos medidas.
- Acción: corregir la frase, parametrizar los 2 `.ps1`, y añadir Vulkan/driver y recursos.

**R14 — CUMPLIDO.**
- `HMA_07R_ALCANCE_Y_NIVELES.md` separa HMA-08A / 08B / 09 y los niveles 1–3. Dice que 08A no autoriza 08B.
- `pilot_hma08/_ref/` está en `.gitignore` (línea 20) y `git ls-files | grep pilot_hma08/_ref` = 0.
- `HMA08_REFERENCE_HASH.json` tiene hashes y `publicada_en_github: false`. `caso_publico_sha256` = `c808f288…`, que **coincide** con el sha256 real de `caso_hma08.txt`.
- No pude comprobar `referencia_sha256` (la carpeta `_ref` está vedada); es una afirmación **no verificada** por mí.
- Nota: `pilots/_ref_oculta` y `pilots/b11/_ref` sí están versionados. Son referencias de pilotos cerrados, y el scan lo declara.

**R15 — CUMPLIDO.**
- `git log --all`: un solo commit `2c15d55`. `reflog`: solo "commit (initial)" y "checkout main → review/…". `git branch -a`: `main`, `review/hma07r-preflight-safety`, `origin/main`.
- Sin push y sin reescritura visibles. La visibilidad del repo no es verificable desde local.
- Instalación de Hermes: los 5 archivos más recientes (excluyendo `__pycache__`) son del **26-dic 10:37 a. m.** (`hermes-acp.exe`, `hermes.exe`, `.bytecode-fingerprint`, `install-stamp.json`, `web_dist\.hermes-product`), anteriores a HMA-07R.

**R16 — PARCIAL.**
- El documento responde las 15 preguntas con matriz y separa V/I/N. Admite resultados negativos: P6 "FAIL corregido", P7 "FAIL corregido", P13 BLOCKED, `hma_real.py` NOT_TESTED, plugins no demostrado.
- Contraste con evidencia:
  - Los 927 → confirmado. "93 pruebas" = 17+5+3+(16+12)+6+11+16+7 = 93 (aritmética coherente; yo solo ejecuté 34 de ellas).
  - "PASS (explicado)" en P4 se apoya en lectura de código de Hermes, no en una observación de ejecución. Mejor sería WARN/I.
  - P10 "PASS" para el proxy es por lectura y por un resultado previo; yo no reejecuté.
- Incoherencias a corregir:
  - "35 archivos analizados" frente a 40 filas y 47 existentes (P2).
  - Cifra "411 MB incluye cachés" frente a 391 MiB (R9).
  - La afirmación de REPRODUCIBILIDAD sobre "solo históricos" (R13).
  - P14 tiene estado "—" en la matriz.
  - §Correcciones dice "rutas absolutas eliminadas de los 9 archivos prioritarios y de 12 más": la segunda cifra no la pude verificar; hay `.ps1` con rutas.
- No encontré afirmaciones de seguridad exageradas en el documento integral (no dice "sin red" ni "sin fuga").

**R17 — CUMPLIDO.**
- Búsqueda de `HMA_real_*.json` (excluyendo `_ref`): ninguno. No existen `real_*_proxy*`, `real_*_stdout*` ni similares en `multiagent_research`.
- Modelos: lo más reciente en `E:\Ollama_Models` es el manifiesto de `qwen3.5:9b` del 26-dic 21:36, anterior a HMA-07R. No hay modelos nuevos.
- Privilegios: `CURRENT_STATE` indica `admin: false`; no vi evidencia de cambios de privilegios.

## Brechas priorizadas
1. **(Alta) Integridad de las exenciones (R3):** `local\waivers.json` puede ser fabricado por cualquier proceso con escritura en `local\`. Añadir verificación (hash o firma del titular, o confirmación interactiva) y registrar el hash usado.
2. **(Alta) Evidencia HMA-07 incompleta (R9):** la copia en `reports\evidencia_HMA07\` es de ~1 KB. Copiar `uv.lock`, `facts.json`, `default-plugins.log`, `gateway.log` y los recibos con sha256 **antes** de decidir D2.
3. **(Media) Cifras de tamaño contradictorias (R9/R16):** corregir §8b de `INCIDENTE_HMA07.md` (391 MiB ≈ 410 MB solo entorno; caches ≈ 307 MB + 7 MB aparte; total medido ≈ 469 MB por `du`, que deduplica enlaces duros). Actualizar §9 para reflejar el estado real de la copia.
4. **(Media) Revisión funcional de código incompleta (R1):** ampliar a los 47 `.py/.ps1`, con responsabilidad real, entradas/salidas y dependencias; desglosar los no versionados por archivo; incluir los 9 archivos nuevos en el manifiesto o en una sección fija.
5. **(Media) Portabilidad (R13):** parametrizar `hermes_clean.ps1` y `watch_port_20128.ps1`; corregir la frase de `REPRODUCIBILIDAD.md`; añadir Vulkan/driver y recursos medidos.
6. **(Baja) Alcance del análisis de violaciones (R6):** mencionar que `reg_budget` y `reg_schema` tienen otras 3 violaciones idénticas cada una.
7. **(Baja) Marcado en la matriz integral (R16):** P4 como WARN/I; P14 con estado; indicar que las pruebas del proxy y de adaptador las ejecutó la propia rama, no una verificación independiente.
8. **(Baja) Estado de `_ref` (R14):** el hash de la referencia no puede ser verificado por un auditor que no la abre; el titular debe recomputarlo antes de HMA-08.

## Veredicto
El trabajo cumple lo esencial de forma verificable (927 reales, puerta estricta, YAML estructurado, proxy endurecido, 34 pruebas ejecutadas OK, sin ejecución real, sin push ni secretos), pero es **PARCIAL** por una brecha de integridad en las exenciones y por la evidencia HMA-07 copiada de forma insuficiente y con cifras contradictorias.
