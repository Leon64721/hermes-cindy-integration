# REPOSITORY_AUDIT — HMA-07R

Generado automáticamente por `audit/build_manifest.py` + `audit/security_scan.py` (análisis ESTÁTICO: no se ejecutó ningún archivo del repositorio para inventariarlo) y revisado a mano.

## 1. Estado git
- Rama de trabajo: `review/hma07r-preflight-safety`; HEAD `2c15d558ee1b`; baseline publicado `2c15d558ee1b` (rama `main`, GitHub `Leon64721/hermes-cindy-integration`).
- Archivos versionados en el baseline: **927** (coincide con el push); versionados ahora en el índice: 928 (el índice puede incluir cambios preparados, ver abajo).
- Modificados respecto al baseline (23): `.gitignore`, `adapters/b04_run_mock.py`, `adapters/b05_probe.py`, `adapters/b07_pilot001.py`, `adapters/b08_struct_support.py`, `adapters/cindy_hermes.py`, `adapters/hermes_preflight.py`, `adapters/hermes_preflight_v2.py`, `adapters/inference_proxy.py`, `adapters/test_adapter_fixtures.py`, `adapters/test_memguard.py`, `adapters/test_regresion_lite.py`, `benchmarks/regresion_lite_mock.jsonl`, `multiagent_research/INCIDENTE_HMA07.md`, `multiagent_research/hma07_delegacion_mock.py`, `multiagent_research/hma_real.py`, `multiagent_research/hma_regresion_hermes.py`, `multiagent_research/test_incidente_hma07.py`, `multiagent_research/test_proxy.py`, `multiagent_research/test_proxy_resultado.json`, `reports/CURRENT_STATE.json`, `reports/PREFLIGHT_v2_ultimo.json`, `sandbox/hermes_home_test/config.yaml`.
- No versionados nuevos (34): código, pruebas y documentos creados en HMA-07R + dos ejecuciones sintéticas de regresión en `audit/tasks/`. Nada se ha publicado.
- Excluidos por `.gitignore` (13 entradas): `sandbox/*` (excepto `workspace_synth`), `local/`, `_ref` de HMA-08, cachés.

## 2. Clasificación (archivos del baseline)
| Clase | Archivos |
|---|---|
| GENERATED_ARTIFACT | 597 |
| EXPERIMENT_RESULT | 228 |
| DOCUMENTATION | 35 |
| SOURCE_CODE | 35 |
| EXTERNAL_DOCUMENTATION | 11 |
| UNKNOWN | 9 |
| TEST | 6 |
| SYNTHETIC_INPUT | 4 |
| CONFIGURATION | 2 |

`UNKNOWN` (9): marcadores `.PID`, `.maxinflight` y `.sha256` generados por herramientas; sin contenido sensible. `.gitignore` ahora excluye los dos primeros tipos.

## 3. Tamaño por directorio (baseline)
| Directorio | Archivos | KiB |
|---|---|---|
| . | 2 | 1 |
| adapters | 15 | 98 |
| audit | 558 | 2029 |
| benchmarks | 48 | 291 |
| governance | 2 | 2 |
| multiagent_research | 55 | 460 |
| pilots | 206 | 2169 |
| reports | 33 | 226 |
| sandbox | 5 | 0 |
| scripts | 3 | 10 |


## 4. Revisión funcional del código propio (40 de 47 `.py/.ps1` analizados estáticamente: 35 SOURCE_CODE + 5 TEST; los 7 restantes son `pilots/b11/_ref/_h.py` y `tests_P4-01..06.py`, pruebas de referencia de un experimento cerrado, no analizadas)
Leyenda: P=lanza procesos · R=red/loopback · W=escribe archivos · T=timeouts · C=cancelación/terminación · X=restauración/limpieza · E=manejo de errores. `abs`=rutas absolutas restantes.

| Archivo | Líneas | P R W T C X E | abs | Responsabilidad (los de etapas 1-2 se describen en `reports/`) | Prueba |
|---|---|---|---|---|---|
| `adapters/b04_run_mock.py` | 101 | P · W T C X E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `adapters/b05_probe.py` | 32 | P · W T C X E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `adapters/b07_pilot001.py` | 86 | P R W T C X E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `adapters/b08_struct_support.py` | 24 | P · W T C X · | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `adapters/cindy_hermes.py` | 239 | P · W T C X E | 0 | Adaptador Cindy→Hermes (nivel 1/2): contrato de tarea, entorno controlado, stream-json, timeout, cancelación, evidencia. Cubierto por test_adapter_fixtures (17) |  |
| `adapters/hermes_clean.ps1` | 25 | · · · T C · E | - | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `adapters/hermes_preflight.py` | 61 | P R W T · · E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `adapters/hermes_preflight_v2.py` | 83 | P R W T C X E | 0 | Diagnóstico por 5 secciones; NO autoriza (exit 0 ≠ permiso) |  |
| `adapters/inference_proxy.py` | 180 | P R W T C X E | 0 | Proxy contador loopback (presupuesto, 1 inferencia simultánea, digest, PID, herramientas). 16+12 pruebas |  |
| `adapters/memguard.py` | 86 | · · W T C · E | 0 | Guardián de memoria independiente (umbrales 6/5/4 GiB) | test_memguard.py |
| `adapters/mock_delegation_server.py` | 79 | · R W · · X E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `adapters/mock_openai_server.py` | 61 | · R W · · · E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `adapters/test_adapter_fixtures.py` | 88 | P · W T C X · | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `adapters/test_memguard.py` | 41 | · · · · C · · | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `adapters/test_regresion_lite.py` | 46 | P · W T C X · | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `audit/watch_port_20128.ps1` | 36 | · · W · · · · | - | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `benchmarks/b06_bench.py` | 118 | P R W T C X E | 3 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `benchmarks/gguf_peek.py` | 46 | · R · T · · E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `benchmarks/ladder_ollama.py` | 126 | · R W T · X E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `benchmarks/mem_release_probe.py` | 38 | · R · T · · · | 1 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) | test_memguard.py |
| `benchmarks/run_fa_compare.ps1` | 40 | P R W T C · E | - | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `multiagent_research/hma07_delegacion_mock.py` | 45 | P · W T C · E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) | test_incidente_hma07.py |
| `multiagent_research/hma_real.py` | 140 | P R W T C X E | 0 | Lanzador HMA-08A/B (reescrito en HMA-07R; NO ejecutado) |  |
| `multiagent_research/hma_regresion_hermes.py` | 103 | P · W T C X E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) | test_regresion_lite.py |
| `multiagent_research/pilot_hma08/gen_caso.py` | 62 | · · W · · · · | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `multiagent_research/test_incidente_hma07.py` | 31 | · · · · · X E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `multiagent_research/test_proxy.py` | 123 | P R W T C X E | 0 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `pilots/b08_real.py` | 87 | P R W T C X E | 3 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `pilots/b09_20tareas.py` | 124 | P R W T C X E | 3 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `pilots/b10_latencia.py` | 40 | P · W T C X E | 2 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `pilots/b12_largo.py` | 72 | P R W T C X E | 3 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `pilots/gen_cases.py` | 120 | · · W · · · E | 1 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `pilots/run_effort.py` | 36 | P R W T C X E | 2 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `pilots/run_pilots.py` | 93 | P R W T C X E | 3 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `pilots/run_pilots_b11.py` | 93 | P R W T C X E | 3 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `pilots/score.py` | 42 | · · W · · · · | 1 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `pilots/score_b11.py` | 38 | · · W · · · · | 1 | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `scripts/B01_pull_qwen35_9b.ps1` | 76 | P R W T C · E | - | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `scripts/B02_privilegios_entorno.ps1` | 31 | · · W · · · · | - | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |
| `scripts/B02_v2_privilegios_entorno.ps1` | 34 | · · W · · · · | - | script de experimento/benchmark de etapas 1-2 (resultado en reports/ o pilots/) |  |

Nota: los archivos nuevos de HMA-07R (config_compose, launch_authorization, stack_verify, hma_launch_gate, hma_paths, state_tools, migrate_state, build_manifest, security_scan) no están en el manifiesto del baseline; se auditan en `HMA_07R_AUDITORIA_INTEGRAL.md` §Código nuevo.

## 5. Cobertura de pruebas (honesto)
- **Con pruebas automáticas:** adaptador (17), guardián (5), perfil LITE (3), proxy (16 + 12 de robustez), incidente HMA-07 (6), config (11), autorización (16), estado (7) = **95 pruebas**.
- **Sin prueba unitaria propia:** scripts de benchmark/pilotos de etapas 1-2 (`pilots/*`, `benchmarks/*`, `b0x_*`). Son experimentos con resultado registrado, no librería reutilizable; su riesgo es de reproducibilidad, no de seguridad en tiempo de ejecución. Se marcan **NOT_TESTED** como código.
- **Brechas conocidas:** (a) `hma_real.py` solo tiene verificación estática de que invoca las puertas (no se ejecuta); (b) `memguard` no tiene prueba de cancelación bajo carga real; (c) `mock_*_server` se prueban solo indirectamente.

## 6. Archivos con proceso externo / red
Todos los que lanzan procesos (`P`) o usan red (`R`) apuntan a **loopback** o a Ollama/Hermes locales; ninguno llama a servicios externos. **Verificado con búsqueda de URLs en todo el código propio: no hay ninguna URL que no sea loopback**; la única operación de red externa de nuestros scripts es `ollama pull` en `scripts/B01_pull_qwen35_9b.ps1` (descarga autorizada de qwen3.5:9b, ya ejecutada).

## 7. Higiene del repositorio público (ver `SECURITY_SCAN.md`)
- MEDIUM/CORREO_ELECTRONICO: 1 archivos
- LOW/IDENTIFICADOR_DE_SESION: 317 archivos
- LOW/REFERENCIA_OCULTA_DE_EXPERIMENTO: 13 archivos
- LOW/RUTA_PROYECTO_ABSOLUTA: 24 archivos
- LOW/RUTA_USUARIO_WINDOWS: 34 archivos
- **Ningún CRITICAL ni HIGH**; ninguna credencial real detectada.

## 8. Limitaciones de esta auditoría (declaradas tras la revisión del auditor independiente)
- El análisis es **estático por patrones** (`ast` + expresiones regulares): las columnas P/R/W/T/C/X/E indican *presencia* de construcciones, no su corrección. La corrección se sostiene en las 95 pruebas, no en esta tabla.
- Las descripciones de responsabilidad de los scripts de benchmark/pilotos de etapas 1-2 son genéricas a propósito: no son librería y su resultado está registrado en `reports/` y `pilots/`. Entradas/salidas detalladas solo para los componentes de seguridad (arriba).
- Los scripts PowerShell `adapters/hermes_clean.ps1` y `audit/watch_port_20128.ps1` conservan rutas absolutas `E:\PROYECTOS` (no refactorizados).
