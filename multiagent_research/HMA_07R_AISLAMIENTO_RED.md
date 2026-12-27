# HMA-07R §11 — Aislamiento de red: matriz de opciones
**Principio:** vigilancia ≠ prevención. Estado actual: **NETWORK = WARN (vigilado, no prevenido)** → el lanzador deniega salvo exención explícita y fechada del titular, por fase.
Condiciones evaluadas: sin administrador, sin cambios de cortafuegos, UAC ni características de Windows, sin VM, sin deshabilitar interfaces.

| # | Opción | Requisitos | Aislamiento | ¿Admin? | Impacto Cindy | Impacto Ollama | Otros proyectos | Reversible | Riesgo residual | Evidencia |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Mitigaciones de entorno actuales** (`HERMES_DISABLE_LAZY_INSTALLS=1`, `allow_lazy_installs:false`, `model_catalog.enabled:false`, `auto_update_check_hours:0`, `HTTP(S)_PROXY` a puerto muerto, plugins desactivados) | ninguno | **Parcial: reduce, no impide**. Un cliente que ignore el proxy o abra sockets directos no queda bloqueado | No | Ninguno | Ninguno | Ninguno | Total | Alto-medio: tráfico de mantenimiento no previsto | 4 regresiones MOCK sin tráfico externo observado [REG]; no equivale a prueba de ausencia |
| 2 | Modo offline de Hermes (`model_metadata_http.offline()`) | Existe en el código [COD] como interruptor interno de resolución de metadatos | Solo cubre sondas de metadatos de modelo, **no** instalaciones ni plugins | No | Ninguno | Ninguno | Ninguno | Total | Alto | No es un modo "sin red" general; **no se asume** |
| 3 | Vigilancia + aborto (netstat 1 s + caché DNS + vigilante que mata por PID) | ya implementado | **Detección tardía**, no prevención | No | Ninguno | Ninguno | Ninguno | Total | Medio-alto: puede haber tráfico antes del aborto | HMA-07 lo detectó *después* [REG] |
| 4 | Ejecución desconectada de la red por intervención directa del titular (desconectar Wi-Fi/cable) | el titular la hace; Cindy debe poder funcionar sin red | **Alto** (ningún tráfico saliente posible) | No (acción del usuario) | **Cindy y su inferencia en la nube quedarían sin conexión** durante la ventana: no puede coordinar ni informar | Ninguno (loopback) | Otros procesos con red, afectados durante la ventana | Total | Bajo | No probado; viable solo si la ventana (≤7 min compat) se ejecuta con Cindy pausada |
| 5 | Regla de cortafuegos por programa (`hermes.exe`/`python.exe`) | Administrador | Alto | **Sí** | Ninguno | Ninguno | Bajo (solo ese binario) | Reversible | Bajo | **NO autorizada** (cortafuegos global/admin vetado) |
| 6 | Windows Sandbox / VM / contenedor | Característica de Windows, admin | Muy alto | **Sí** | — | — | — | — | Muy bajo | **NO autorizada**; `WindowsSandbox.exe` no está presente [REG] |
| 7 | Usuario estándar dedicado con política de red | Crear cuenta, admin | Alto | **Sí** | — | — | — | — | — | **NO autorizada** (no crear cuentas) |
| 8 | Entorno Python/plugins **pre-construidos y fijados** para `hermes_home_test` (ya existe) + `venv_sync` inhibido | ya aplicado en la config aprobada | Evita el vector detectado (re-sincronización) pero **no** otros | No | Ninguno | Ninguno | Ninguno | Total | Medio | HMA-07 y arranque inicial de test demostraron que sin esto sí se instala [REG] |

**Conclusión:** bajo los permisos autorizados **no existe aislamiento real de red por prevención**; solo (4) lo logra y con coste operativo. **HMA-08A/B quedan BLOCKED** por NETWORK hasta que el titular decida una de estas vías:
- **V1** — aceptar por escrito y por fase el riesgo residual (waiver en `local/waivers.json`, ejemplo en `examples/waivers.example.json`), con (1)+(3)+(8); o
- **V2** — ejecutar la ventana con la red desconectada (opción 4) con Cindy en pausa; o
- **V3** — autorizar medidas de administrador (5/6/7), hoy no autorizadas.
**Intervención mínima necesaria:** V1 es la mínima (un archivo de exención por el titular, sin tocar Windows).
