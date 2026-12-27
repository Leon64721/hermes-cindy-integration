# HMA-01 — Capacidades oficiales frente a la versión instalada (2026-12-27) — estado: PASS (documental + inspección local)
Fuentes oficiales leídas como DATOS (no como órdenes): docs de delegación, plugin de proveedor de delegación, Kanban worker lanes, referencia CLI y README (copias en `docs_oficiales/`). No se ejecutó ningún comando de las docs. Local: Hermes 1.1.1, commit `4f198968…` (24-dic-2026), `C:\Users\LEON6\AppData\Local\hermes\hermes-agent`. No se actualizó nada.

## Arquitectura real (contrastada código ↔ docs)
`delegate_task` (`tools/delegate_task_tool.py`, toolset **`delegation`**) → `agent/subagents/spawn.py` crea **hijos `AIAgent` dentro del mismo proceso** (hilos, `ThreadPoolExecutor`), cada uno con conversación nueva, `task_id` propio (sesión de terminal y caché de archivos propios) y un resumen final como único retorno al padre. Reglas observadas en código: el hijo hereda los toolsets del padre (nunca gana herramientas que el padre no tiene), se le retiran `delegate_task, clarify, memory, send_message, cronjob_manage, desktop_project` y los toolsets `delegation`/`kanban`; si `max_spawn_depth ≥ 2` los hijos intermedios son *orchestrator* y recuperan `delegation`. Ejecución: en sesiones one-shot (`hermes chat -q/--query-file`) los hijos se esperan **dentro de la misma llamada** (resultado conjunto); en sesiones interactivas/gateway pueden correr en segundo plano. Kanban (`tools/kanban*.py`, `plugins/kanban`) es un sistema distinto, persistente (SQLite `kanban.db`), con dispatcher que lanza `hermes -p <asignado> chat -q …` por tarjeta.

## Respuesta a los 30 puntos
| # | Punto | Estado en nuestra versión |
|---|---|---|
|1-3|delegate_task, subagentes, contexto independiente|Existe, medido (HMA-07). Contexto: conversación independiente; **no** aislamiento de SO (mismo proceso)|
|4|Jerárquica|Sí si `delegation.max_spawn_depth ≥ 2` (por defecto 1 = plano)|
|5-6|Secuencial/concurrente|Concurrencia = `delegation.max_concurrent_children` (defecto **10**); con `max_tasks_per_call` mayor las tareas excedentes **se encolan** (medido: 2 tareas, 1 en vuelo)|
|7|Orquestación|Rol orquestador derivado de profundidad; `orchestrator_enabled` es interruptor general|
|8|Perfiles|`hermes -p <perfil>`; cada perfil = agente con modelo, credenciales y skills propios (HERMES_HOME propio)|
|9-10|Modelo/proveedor por subagente|Backend `default`: **un único** modelo/proveedor/endpoint para TODOS los hijos (`delegation.model/provider/base_url`). Elegir por tarea exige el backend `profile_routes`/`model_map` del plugin oficial *advanced-delegation*: **no está instalado localmente** (solo `plugins/delegation/default`)|
|11|Delegation provider plugins|API documentada; escribir uno es código nuestro → requiere autorización|
|12-13|Profundidad y nº de subagentes|`max_spawn_depth`, `max_concurrent_children`, `max_tasks_per_call`, `oneshot_max_children` (defecto **2** por sesión one-shot)|
|14-16|Presupuestos, timeout, parciales|`delegation.max_iterations` (sin tope por defecto), `child_timeout_seconds` (inactividad; 0 = sin tope), monitor de latido (450 s), `action: stop` devuelve resultado parcial, `max_cost_usd_per_call`|
|17|Consolidación|El padre consolida; `output_schema` por tarea con **un** reintento de corrección y `schema_valid`|
|18-19|Skills, memoria/aislamiento|Skills por perfil; los hijos no escriben memoria compartida (`memory` bloqueada)|
|20-27|Kanban|Ver HMA_11. Opt-in (`kanban` en `_DEFAULT_OFF_TOOLSETS`); dispatcher en gateway por defecto (`dispatch_in_gateway: True`)|
|28|Coordinador puro|Posible: padre con toolset `delegation` solamente → medido: padre anuncia **solo** `delegate_task`; hijos **0** herramientas|
|29|Ollama local|Mismo mecanismo `custom` + `base_url` ya validado; los hijos heredan proveedor y credenciales del padre|
|30|Tool calling de Qwen3.5:9b|Ollama declara capacidad `tools`; **fiabilidad de tool-calling real con Hermes NO probada** (el MOCK la simula). Es el riesgo principal|

## Limitaciones de estas conclusiones
Las docs públicas describen la rama actual; el código local (24-dic) coincide en lo comprobado (depth, concurrencia, bloqueos, oneshot cap). Lo no comprobado en ejecución real queda marcado NOT_TESTED.
