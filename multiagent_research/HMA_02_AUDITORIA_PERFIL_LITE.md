# HMA-02 — Auditoría de HERMES-LITE (estado: PASS, con hallazgos)
| Pregunta | Respuesta con evidencia |
|---|---|
|¿`delegate_task` estaba en DEFAULT?|**Sí.** Está en `benchmarks/b05_DEFAULT.json` y en `_HERMES_CORE_TOOLS` (`tools/toolsets.py:46`)|
|¿Quedó desactivada con `-t clarify`?|**Sí, por construcción.** `-t clarify` habilita solo el toolset `clarify`; `delegate_task` pertenece al toolset `delegation`. LITE midió 0 herramientas|
|¿LITE permite subagentes, skills, Kanban?|No: sin `delegate_task`, sin herramienta de skills, sin `kanban_*` (opt-in)|
|¿Nuestro adaptador impide la delegación?|**Sí, doblemente:** (1) `TOOL_TO_TOOLSET` no tiene `delegation`; con `allowed_tools=[]` fuerza `clarify`; (2) `allowed_tools` solo admite herramientas del mapa. Es una restricción deliberada de seguridad, no un fallo|
|¿Una sola llamada impide el ciclo multiagente?|**No** para el contrato de Hermes: en one-shot el ciclo completo (plan → hijos → consolidación) ocurre dentro de **una** invocación de la CLI (medido: 1 invocación de la CLI, 4 turnos de modelo reales + 3 peticiones sin mensajes). El contrato de nuestro adaptador (1 invocación = 1 resultado JSON validado) es compatible|
|¿Timeout actual adecuado?|Adaptador: 60–420 s por tarea. Un ciclo con 2 hijos reales con razonamiento *medium* (~80–170 s por turno) puede superar 420 s → **hace falta timeout propio de orquestación (≥ 20 min, tope impuesto por el adaptador con `taskkill` del árbol)**|
|¿El cierre de sesión impide continuidad?|Cada tarea usa sesión nueva; la continuidad entre fases requiere `--resume`/Kanban, no usada. Para el piloto no es necesaria|
|Funcionalidades perdidas con LITE|delegación, Kanban, skills, memoria, terminal, navegador, archivos|
|Recuperables sin ampliar permisos|**Solo la delegación**, con perfil nuevo `HERMES-ORCHESTRATOR` (toolset `delegation` únicamente): medido que el padre anuncia 1 herramienta y los hijos 0|
Perfil LITE validado: **no se modifica**. Todo lo nuevo va en perfil independiente.
