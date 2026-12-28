# V2 — Ejecución local con ventana desconectada de Internet: estudio de viabilidad (SIN ejecución)
Alcance: análisis documental y por lectura de código. **No se desconectó ni reconfiguró nada**; no se ejecutó ningún paso. Etiquetas: [COD] por lectura de código, [REG] por registros, [NO OBS] no observado.

## 1. Arquitectura propuesta (la del titular) y su encaje
| Paso | Quién | ¿Viable? | Nota |
|---|---|---|---|
| 1. Cindy prepara el trabajo (config compuesta, caso, esquema) | Cindy | Sí | `hma_launch_gate.build()` ya compone **en memoria** sin arrancar nada |
| 2. El titular decide cuándo abrir la ventana | Titular | Sí | acción manual del usuario; Cindy no toca la red |
| 3. Cindy queda en pausa si necesita conectividad | Titular/Cindy | Sí, con coste | Cindy depende de Internet para su propia inferencia: **durante la ventana no puede coordinar ni informar** |
| 4. Lanzador local ejecuta solo la prueba prevista | Titular en PowerShell normal | Sí | como los B01–B07 de la opción B; requiere que el titular ejecute `python multiagent_research\hma_real.py compat` |
| 5. Ollama por loopback | Lanzador | Sí [COD] | `OLLAMA_HOST=127.0.0.1:11500` |
| 6. Proxy aplica presupuestos | Lanzador | Sí | solo loopback |
| 7. Guardián supervisa recursos | Lanzador | Sí | `MemGuard` local |
| 8. Evidencia local | Lanzador | **Sí, sin Cindy** [COD] | `hma_real.py` escribe JSON/logs locales (`HMA_real_<modo>.json`, `real_*`) |
| 9. Verificación de cierre completo | Lanzador + titular | **Parcial** | el lanzador mata solo PIDs propios; los **gateways residuales** de pruebas anteriores (`--idle-exit`) no se finalizan (regla del titular) |
| 10. Titular recupera la conectividad | Titular | Sí | **antes**, comprobar que no queda ningún proceso Hermes/Ollama temporal |
| 11. Cindy lee los resultados persistidos | Cindy | Sí | lectura de `reports/`/`multiagent_research/` |

## 2. Dependencias reales de conexión
| Componente | ¿Necesita Internet para el flujo previsto? | Qué ocurre si lo intenta sin red |
|---|---|---|
| Lanzador/guardián/proxy (Python estándar) | **No** [COD: solo `127.0.0.1`; `netstat`, `tasklist`, `ipconfig` son locales] | n/a |
| Ollama (`ollama serve` con el modelo en disco) | **No** para inferir [NO OBS] | comprobaciones de actualización/telemetría: **no observadas**; si las hubiera fallarían en silencio o con *timeout*; **NOT_TESTED** |
| Hermes `chat` | **No** para delegar con proveedor local | **Sí intenta mantenimiento** [REG: catálogo de plugins, `models.dev`, sincronización de dependencias]: sin red falla tras *timeouts* (httpx 3 s por sonda, plazo total 15 s [COD `model_metadata_http`]) y puede consumir parte del presupuesto de tiempo; comportamiento exacto **[NO OBS]** |
| `venv_sync`/instalaciones | No si el entorno ya existe | con `HERMES_DISABLE_LAZY_INSTALLS=1` y entorno existente no se lanza [REG/COD]; sin red, un intento fallaría (efecto positivo: no puede instalar) |
| Python | No | n/a |
| Windows (DNS, proxy del sistema) | No | el `HTTP(S)_PROXY` muerto del lanzador evita rutas de proxy |
## 3. Qué aporta y qué no la desconexión
**Aporta:** prevención real de tráfico saliente *durante la ventana* (lo que las opciones 1-3 no daban) **sin** administrador, sin cortafuegos y sin tocar el sistema; reversible; compatible con la evidencia local.
**No aporta:** protección contra procesos que sigan vivos y envíen al reconectar (TCP reintenta); contra escrituras locales; ni verificación de contenido de tráfico previo. Tampoco aísla de otros programas del equipo que usen la red durante la ventana (pausas de descargas, sincronizaciones, transcripciones que necesiten Internet).
## 4. Riesgos
| Riesgo | Mitigación |
|---|---|
| Procesos residuales (gateways `--idle-exit` desconocidos) reconectan | Listar `hermes.exe`/`ollama.exe` antes y después; el **titular** decide cerrarlos; no se finalizan procesos desconocidos |
| Reconexión automática de Wi-Fi/VPN durante la ventana | El titular verifica estado de adaptadores (solo lectura) antes y durante |
| El WARN de red seguiría sin ser PASS automático | **Nueva comprobación pasiva** `aislamiento_de_red_confirmado`: tabla de rutas sin ruta por defecto y adaptadores no conectados (solo lectura; **sin enviar paquetes**) → PASS/INFO solo con red desconectada; hoy no existe |
| Timeouts de mantenimiento comen presupuesto | Medir en un ensayo desconectado **sin modelo** antes de cualquier piloto real |
| Cindy no puede ayudar durante la ventana | Procedimiento por pasos escrito de antemano (runbook) |
## 5. Recomendación técnica (no ejecución)
**V2 es viable como ventana atendida y es la única vía que da prevención real bajo los permisos autorizados**, condicionada a: (1) cerrar F01–F04 y F06–F07 (revisión de código); (2) añadir la comprobación pasiva de desconexión y un modo `--require-offline` que **deniegue** si hay conectividad (en lugar de una exención de WARN); (3) ensayo desconectado **sin modelo ni Hermes** (solo lanzador+proxy+Ollama de prueba) para medir dependencias de Ollama; (4) runbook con comprobación previa/posterior de procesos; (5) autorización expresa del titular antes de HMA-08A. Estimación de ventana: compat ≤ 7 min de presupuesto + arranque ≈ 10–12 min; pilot ≤ 20 min + arranque.
No se prepara ningún mecanismo para eludir el bloqueo del modo automático: la ejecución sería **manual por el titular** y toda ejecución requeriría los controles y autorizaciones vigentes.
