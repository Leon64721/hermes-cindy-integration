# HMA-07R §3 — Plugins habilitados y perfil HERMES-ORCHESTRATOR
Etiquetas: [REG] registros/archivos · [COD] código de Hermes 1.1.1 (`hermes_cli/plugins_discovery.py`, `gate_manifest`) · [NO OBS] no observable.

## 1. Por qué aparecían cuatro plugins habilitados
- **[REG]** `sandbox/hermes_home_test/config.yaml` (publicado en el baseline) tenía `plugins.enabled: [google, hermes-mobile-app-connector, qqbot, weixin]` y `_default_plugins_installed` con los mismos.
- **[REG]** Origen: el **primer arranque** de ese HERMES_HOME el 26-dic 20:11–20:12 ejecutó el bootstrap de plugins por defecto de Hermes (recibos en `logs/update_receipts`), que **instala desde el catálogo** y **habilita** los plugins por defecto y anota `_default_plugins_installed` para no reinstalarlos. No fue decisión nuestra [COD: `default_plugins` boot-bootstrap]. Es el mismo mecanismo del incidente HMA-07 (sección distinta: allí fue entorno Python; aquí, plugins).

## 2. Distinciones pedidas
| Estado | Qué significa aquí | ¿Los 4 plugins? | Evidencia |
|---|---|---|---|
| Instalado | Código presente en disco | **Sí** (4) | [REG] directorios de plugins del home de pruebas |
| Habilitado | En `plugins.enabled` | **Sí** (config publicada, y config de las pruebas anteriores) | [REG] config.yaml |
| Importado | Módulo cargado en el proceso | **NO DEMOSTRADO**: son plugins de *plataforma/canal* (`google`, `qqbot`, `weixin`, `hermes-mobile-app-connector`); el gating los trata como "bundled platforms deferred": se activan por la puerta `plugins.enabled`, pero solo se inicializan al arrancar el **gateway** de mensajería [COD] | análisis de `gate_manifest` |
| Inicializado | `register()` ejecutado / conexión de canal abierta | **No observado en `chat`**; sí cabe en el gateway residual (`--idle-exit`) [NO OBS el interior] | gateways documentados en el incidente |
| Herramientas anunciadas | Esquemas enviados al modelo | **0** con `-t clarify`/`-t delegation` (medido en payload) [REG] | B05, HMA-07 |
| Comunicación externa | Tráfico saliente | **Sí** de mantenimiento (catálogo, GitHub, PyPI) en arranques iniciales [REG]; contenido no observable [NO OBS] | INCIDENTE_HMA07 |
**Conclusión:** "cero herramientas anunciadas" NO implica "cero plugins activos". Las pruebas anteriores (B04–B12, HMA-07) corrieron con los cuatro **habilitados** en la config; no hay evidencia de que enviaran tráfico de canal, pero tampoco puede afirmarse que sus módulos no se importaran.

## 3. Configuración mínima oficial (sin desinstalar, sin descargar, sin tocar el código de Hermes)
Orden de precedencia [COD `gate_manifest`]: `plugins.disabled` **gana** a `plugins.enabled`. `config_compose.disable_plugins()` mueve los 4 nombres a `plugins.disabled`, los quita de `enabled` y **conserva `_default_plugins_installed`** (así Hermes no los "reinstala"). Más: `plugins.auto_update_check_hours: 0`, `plugins.auto_apply: false`, `security.allow_lazy_installs: false`, `model_catalog.enabled: false`. Además `HERMES_DISABLE_LAZY_INSTALLS=1` (entorno).
- **[REG]** Las configuraciones temporales **anteriores NO desactivaban** los plugins (solo añadían bloques `delegation`/`agent`/`model`). **Corregido** en `config_compose.overlay_for()`; `validate_effective()` falla si alguno sigue habilitado (prueba `test_config_compose`).
- **Límite [NO DEM]:** "disabled" evita habilitar el plugin, pero Hermes puede seguir *descubriendo* su manifiesto; no se demostró (ni se puede sin ejecutar Hermes) que no se importe nada. Se verificará en HMA-08A observando procesos y conexiones.

## 4. HERMES-ORCHESTRATOR (diseño, sin ejecutar)
| Capacidad | Decisión | Justificación |
|---|---|---|
| `delegate_task` (toolset `delegation`) | **Sí, solo coordinador** | única herramienta necesaria; los hijos la tienen bloqueada por profundidad (`max_spawn_depth=1`) |
| terminal, shell, browser, file, code_execution, mcp, memory, skills de sistema, cron, kanban | **No** | no necesarias; `-t delegation` anuncia solo delegación |
| Herramientas de los hijos | **0** | `allowed_tools` del proxy (`--allowed-tools delegate_task`) rechaza y cancela cualquier otra en el payload |
| Plugins | los 4 desactivados; ningún plugin adicional | §3 |
| Memoria persistente | no | HMA-13 diferido |
| Variables heredadas | entorno mínimo + `HTTP(S)_PROXY` muerto + `HERMES_DISABLE_LAZY_INSTALLS=1` | `cindy_hermes.build_env()` |
**Heredado por los hijos [COD]:** los hijos son **hilos del mismo proceso**: heredan entorno y credenciales del padre; el aislamiento es de contexto, **no del sistema operativo**. Por eso los permisos mínimos se imponen (a) con config (`delegation`), (b) con el proxy por payload y (c) con el entorno sin credenciales.
