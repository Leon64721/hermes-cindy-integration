# HMA-07R §6 — Jerarquía de límites de tiempo (semántica verificada en el código de Hermes 1.1.1)
| Límite | Valor | Qué es realmente [COD] | Alcance |
|---|---|---|---|
| `agent.run_budget_seconds` | 380 (compat) / 1100 (pilot) | **Blando**: a ~80 % inyecta un aviso de cierre y limita los *timeouts implícitos por obsolescencia* a max(60 s, mitad del restante). **No hay parada dura** en el bucle | agente padre; los hijos tienen su propio bucle |
| `delegation.child_timeout_seconds` | 150 / 300 | **Límite por INACTIVIDAD** de cada hijo (suelo 30 s), no un tope absoluto de su duración | cada hijo; su vencimiento devuelve `status` de error del hijo, **no cancela al coordinador** |
| `delegation.max_iterations` | 3 / 4 | tope de iteraciones **por hijo** | cada hijo |
| `--max-turns` | 6 / 8 | tope de turnos del **padre** | padre |
| `--deadline-s` del proxy | 420 / 1200 | **DURO**: a partir de ahí el proxy cancela y rechaza todo | todo el sistema (única barrera dura sobre inferencia) |
| Vigilante del lanzador | deadline + 20 s | **DURO**: mata el árbol de Hermes por PID | proceso completo |
| Tope de inferencias del proxy | 4 / 8 | **DURO**, consumido antes de enviar; los fallos y reintentos cuentan | todo el sistema |
Respuestas a las preguntas de §6:
- *Los hijos consumen el presupuesto temporal del padre:* sí en reloj de pared (comparten proceso y el padre espera), pero **no** comparten contador de `run_budget_seconds` [COD].
- *Un timeout de hijo cancela al coordinador:* **no**; el coordinador recibe el error del hijo y puede continuar.
- *Un proceso auxiliar puede sobrevivir al timeout global:* los hijos son hilos del mismo proceso (mueren con él); el **gateway residual** de arranques previos sí sobrevivió (`--idle-exit`) → por eso el vigilante mata el árbol por PID y el preflight vigila procesos.
- *Plazos compatibles:* se exige `child_timeout < run_budget < proxy_deadline` (`config_compose.check_hierarchy`, con prueba). Los máximos autorizados (compat 4/420 s, pilot 8/1200 s) **no se han aumentado**.
