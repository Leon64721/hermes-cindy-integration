# HMA-07 — Delegación real contra MOCK (2026-12-27 13:05) — estado: PASS_MECANICA + INCIDENTE DE SEGURIDAD
Escenario sintético: padre recibe objetivo → crea 2 tareas ([ROL:EVIDENCIA], [ROL:CIFRAS]) → recibe resultados separados → detecta la contradicción 52 % vs 48 % → consolida. Script `hma07_delegacion_mock.py`, MOCK `adapters/mock_delegation_server.py` (puerto 11558, loopback), datos sintéticos, sin credenciales. Sin administrador. Datos: `HMA_07_resultado.json`, `hma07_mock_requests.jsonl`.
## Mecánica (tipo: **subagentes reales creados por Hermes**, no simulación textual ni adaptador)
- Peticiones al modelo (MOCK): 7 = 3 peticiones sin mensajes ni herramientas (naturaleza no determinada, probablemente comprobaciones de Hermes) + padre-plan + hijo-evidencia + hijo-cifras + padre-consolidación. Turnos de modelo reales: **4**.
- Padre: herramientas anunciadas `[delegate_task]`. Hijos: **`[]`** (0). Hijos con `system_prompt` distinto al del padre (hash distinto) y 2 mensajes cada uno: **contexto independiente**.
- Delegaciones reales: 2. **Concurrencia máxima en vuelo: 1** (con `max_concurrent_children=1`, `max_tasks_per_call=2`): ejecución secuencial verificada.
- Salida final con consolidación y ambas cifras: sí. Returncode 0; sin timeout; 99,5 s totales (la mayor parte, preparación del entorno, ver abajo).
- Hijos heredan `reasoning_effort=medium`: con Qwen real el coste por turno sería alto; fijar `delegation.reasoning_effort`/`agent.reasoning_effort` es una palanca oficial.
- Cancelación/timeout de delegación: configurados (`child_timeout_seconds=60`); **no se forzó** su disparo → NOT_TESTED.
## INCIDENTE (regla del titular: parar la etapa y documentar el componente)
Al usar un `HERMES_HOME` **nuevo**, Hermes (`hermes_cli/venv_sync.py::_sync_source_dependencies`, función `prepare_launch` del gestor de paquetes `pm`) imprimió *"preparing dependencies for this data root"* y **instaló dependencias de Python en un entorno propio de ese directorio** (`sandbox/hermes_home_hma07/installs`, 411 MB; caché 300 MB), usando `uv` (PyPI) y `git` (GitHub). El muestreador de red detectó conexiones externas de `uv.exe`, `git-remote-https.exe` y `python.exe` (GitHub, PyPI/Fastly, Cloudflare) y, en los logs, una consulta a `hermes-assets.nousresearch.com/api/plugin-catalog.json`. **No** fue tráfico de inferencia y no se enviaron datos nuestros, pero sí **instalación y comunicaciones externas no previstas**.
- Alcance: solo el directorio del sandbox nuevo; la instalación global (`...\AppData\Local\hermes`) no se modificó (últimas escrituras del 26-dic). `hermes_home_test` y su entorno no se tocaron.
- Medidas: etapa detenida; no se repite la ejecución; no se borra nada (evidencia). Los gateways residuales (hma07 y el de la prueba de regresión) tienen `--idle-exit` y se dejan salir solos.
- **Decisión pendiente del titular:** (a) aceptar el entorno ya creado y reutilizarlo vigilando red, o (b) borrarlo y no usar perfiles nuevos, o (c) rediseñar con `hermes_home_test` (ya preparado) añadiendo solo el bloque `delegation`.


## Corrección 2026-12-27 (tras revisar el incidente)
- Las 3 solicitudes del MOCK sin mensajes eran **POST /api/show** (consulta de metadatos de Hermes), confirmado con el proxy (`meta`), no inferencias.
- La prueba original se hizo en un HERMES_HOME nuevo y provocó el incidente: ver `INCIDENTE_HMA07.md`. La regresión válida (home aprobado, proxy, mitigaciones) está en `HMA_regresion_base/schema/budget.json`: 4 inferencias con 2 hijos reales, padre `[delegate_task]`, hijos `[]`, 1 inferencia simultánea, huellas sin cambios.
