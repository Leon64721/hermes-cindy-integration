# V2 — Procedimiento operativo de la ventana local desconectada y atendida (HMA-08A / HMA-08B)
Estado: **PREPARADO, NO EJECUTADO**. Nada de esto se ha realizado. Cindy no desconecta la red, no cambia el cortafuegos, no pide administrador y no lanza `hma_real.py` sin tu autorización expresa en el chat.
**Qué demuestra este procedimiento:** que durante la ventana el equipo *no tiene ruta por defecto* (observado, no declarado). **Qué no demuestra:** que Hermes/Ollama no *intentaron* conectar, ni que no hubo tráfico a la red local. Ninguna exención sustituye esta observación.

## Qué hace el software por sí solo (ya implementado y probado con simulados)
1. **Etapa A** (`hma_launch_gate`): preflight propio de *esta* ejecución (run_id); exige PASS en las 18 comprobaciones obligatorias (y en cualquier otra que emita el preflight), incluida `aislamiento_de_red_del_SO` = sin ruta por defecto IPv4/IPv6 en la tabla activa. Sin exenciones.
2. Compone la config en memoria (única sección `agent`, 4 plugins desactivados, 2 hijos, profundidad 1, sin MCP, sin instalaciones), la valida y la escribe con guardia de restauración.
3. Arranca **solo procesos propios**: Ollama temporal (127.0.0.1:11500) y proxy (127.0.0.1:11592, modo `--strict`: digest completo, PID del Ollama, solo `delegate_task`, máx. 4 inferencias, 420 s, una a la vez).
4. **Etapa B**: 16 comprobaciones obligatorias en PASS (PIDs propios, digest, un solo modelo, controles del proxy activos, **red sin ruta por defecto otra vez**). Si algo falla, no se lanza Hermes.
5. Vigilante: cada segundo el estado del proxy y el guardián de RAM (<4 GiB cancela); **cada 5 s la red**: si reaparece una ruta por defecto (o no puede observarse dos veces seguidas) **detiene a Hermes** (`red_reconectada_o_no_observable`).
6. Cierre: cierre ordenado del proxy, finalización de Ollama temporal por PID propio, restauración de la config, informe `multiagent_research/HMA_real_compat.json` con la red observada tras la ejecución.

## Lo que tienes que hacer tú (intervención directa)
| # | Quién | Acción | Comprobación |
|---|---|---|---|
| 0 | Tú | Dime en el chat «autorizo HMA-08A ahora». Sin esa frase Cindy no prepara la ventana. | — |
| 1 | Tú | Cierra o pausa lo que use Internet (transcripciones, descargas, sincronizaciones). Cindy queda en pausa: **no podrá ayudarte durante la ventana**. | — |
| 2 | Tú | En PowerShell **normal** (no administrador): `ollama ps`. Si hay un modelo cargado en el servidor principal, `ollama stop <modelo>` (un modelo residente da WARN y el perfil experimental no admite exenciones). | `ollama ps` vacío |
| 3 | Tú | Comprueba que no hay Hermes residual: `Get-Process hermes -ErrorAction SilentlyContinue` (debe estar vacío; si no, espera: se cierran solos). **No finalices procesos que no reconozcas.** | vacío |
| 4 | Tú | **Desconecta** Wi-Fi/Ethernet desde Windows (icono de red). Desactiva la reconexión automática si la tienes. | — |
| 5 | Tú | `python -c "import sys; sys.path.insert(0,r'adapters'); import netcheck; print(netcheck.observe()['estado'])"` desde la carpeta del repositorio. | **PASS** |
| 6 | Tú | **Ensayo sin modelo (recomendado, ≈1 min):** `python multiagent_research\hma_launch_gate.py compat` | `PERMITIDO`. Si `DENEGADO`, lee los motivos; no continúes. |
| 7 | Tú | `python multiagent_research\hma_real.py compat` (máx. ≈7 min más arranque; el límite de 420 s es duro). | imprime `estado COMPLETED_PENDING_EVALUATION` o `BLOCKED`/`ABORTED` con causa |
| 8 | Tú | **Antes de reconectar:** `Get-Process hermes,ollama -ErrorAction SilentlyContinue` (el `ollama` principal puede seguir si lo tenías) y `netstat -ano \| findstr "11500 11592"` → sin salida. Si queda algo con esos puertos, avísame; no lo finalices a ciegas. | sin residuales |
| 9 | Tú | Reconecta la red. Dime «ventana cerrada». | — |
| 10 | Cindy | Lee `HMA_real_compat.json`, `real_compat_proxy.jsonl` y `real_compat_memguard.json`; clasifica el resultado por componente (MODELO / HERMES / ADAPTADOR / PROXY / PROVEEDOR / CONFIGURACIÓN / ENTORNO / CONTRATO / BENCHMARK / EVALUADOR) y registra en `reports/`. | informe |

## Bloqueos concretos si no hay evidencia de aislamiento
- Si en el paso 5 sale `WARN` (hay ruta por defecto: VPN, otro adaptador, Wi-Fi reconectado) o `BLOCKED` (no se pudo analizar la tabla de rutas), **la prueba no se lanza**. No hay exención ni atajo. Solución: desconectar *todos* los adaptadores con salida (incluida VPN) y repetir.
- Si `ollama ps`/hermes residuales dan WARN: descargar el modelo del servidor principal / esperar al cierre automático.
## Tiempos estimados (a partir de B07, HMA-07 y las mediciones de la etapa 2)
HMA-08A: preflight 15–30 s + arranque de Ollama y carga del modelo 20–60 s + 4 inferencias (reasoning `none`, ≈21 tok/s) 2–5 min + cierre 10–20 s → **≈ 4–8 min, tope duro 7 min de proxy** (+ arranque). Ventana total con tus pasos manuales: **≈ 15 min**. HMA-08B: tope 20 min de proxy; ventana ≈ 30 min.
## Si pasa algo inesperado
Reconecta la red solo después de ver el paso 8. Si el lanzador no responde: cierra su ventana de PowerShell (los procesos propios son hijos; el estado del proxy quedará sin «cerrado» y la siguiente ejecución se bloqueará por diseño hasta que lo archives a mano). No uses «Cancel» sobre nada ajeno.
