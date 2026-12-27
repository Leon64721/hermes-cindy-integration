# HMA-03 — HERMES-ORCHESTRATOR (diseño; estado: DISEÑO + PASS mecánica en MOCK)
**Perfil:** CLI `-t delegation`, `HERMES_HOME` propio (`sandbox/hermes_home_hma07`), proveedor `custom` loopback, modelo `qwen3.5:9b`, `--ignore-rules`, `--max-turns` acotado, sin `-t` adicionales.
| Categoría | Herramientas |
|---|---|
|Coordinador (padre)|`delegate_task` (única). Justificación: es la única capacidad de coordinación necesaria; sin terminal, navegador, archivos, memoria, cron, MCP|
|Trabajadores|**ninguna** (medido: 0 herramientas anunciadas). Trabajan solo con el `context` que reciben y devuelven texto/JSON|
|Comunes|ninguna|
|Prohibidas|terminal, process, file/patch/write_file, browser, web, execute_code, memory, cronjob, send_message, kanban*, skills, MCP|
|Heredadas|proveedor, endpoint y modelo del padre; `reasoning_effort` (medium si no se fija)|
|Desactivables oficialmente|`delegation.orchestrator_enabled`, `max_spawn_depth`, `inherit_mcp_toolsets=false`|
## Permisos efectivos (demostrado y no demostrado)
- **Demostrado (MOCK):** padre `tool_names=[delegate_task]`; hijos `tool_names=[]`; 0 conexiones del tráfico de inferencia fuera de loopback.
- **Regla de seguridad de diseño:** los hijos HEREDAN los toolsets del padre. Si algún día el padre lleva `terminal` o `file`, los hijos también. Por eso el padre del orquestador **no puede** llevar más que `delegation`.
- **Aislamiento:** de contexto sí; de SO **no** (hilos en el mismo proceso: mismo token, mismo entorno, mismo sistema de archivos).
- **Incidente de primer arranque (ver HMA_07):** un `HERMES_HOME` nuevo dispara la creación de un entorno Python propio con descargas externas. Cualquier perfil nuevo debe prepararse **una sola vez, con autorización explícita**, y no volver a arrancarlo con red abierta sin medir.
Estado del piloto real: **BLOCKED** hasta (a) decisión del titular sobre el incidente y (b) comprobar que Qwen3.5:9b emite `tool_calls` válidos por streaming con Hermes.
