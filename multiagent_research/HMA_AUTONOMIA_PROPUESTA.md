# HMA-10 — Propuesta de autonomía: Hermes con Qwen local mientras Cindy sigue conectada
Fecha 2026-12-27. Estado: **propuesta; nada instalado, nada de red/cortafuegos/administrador tocado, HMA-08A NO ejecutado (puerta = DENEGADO).** La ventana V2 manual queda SUSPENDIDA.

## Hechos medidos en esta máquina (solo lectura)
- Windows 11 Pro N (26300), hipervisor presente. Funciones opcionales (Sandbox, Hyper-V, WSL, VM Platform): **no legibles sin administrador**. WSL: *no instalado*. Docker/Podman/VirtualBox/QEMU: *no están*.
- Cortafuegos activo en los 3 perfiles, salida por defecto "no configurada" (permitida). Ruta por defecto única por Wi-Fi; hay además Tailscale y un segundo Wi-Fi activos.
- **Precedente local:** existen las cuentas estándar `CodexSandboxOffline/Online` y 3 reglas de salida *bloqueantes limitadas por usuario* (SID) creadas por otro programa. Demuestra que *regla de cortafuegos por usuario* funciona aquí. **No se han usado ni modificado.**
- Hermes tiene una **comprobación pasiva de actualizaciones al arrancar** (`git ls-remote`, red). Nuestras configuraciones anteriores no la desactivaban. **Corregido ahora** con el ajuste oficial `updates.check: false` (validado y con prueba de mutación). Nuestro lanzador ya fijaba `HTTP(S)_PROXY=127.0.0.1:9`, `HERMES_DISABLE_LAZY_INSTALLS=1`, plugins desactivados y catálogo apagado.

## Alternativas (A–F de tu mensaje)
| Alt. | Qué es | Viable aquí | Aislamiento efectivo | Intervención inicial | Habitual | Riesgo residual |
|---|---|---|---|---|---|---|
| **E (recomendada)** = A+D+F | Usuario estándar local `HermesSandbox` + **una regla de salida de Windows Defender Firewall limitada a ese usuario** (bloquea todo salvo loopback) + permisos NTFS solo a su carpeta de trabajo y lectura de la instalación de Hermes | Probable; precedente real en el equipo. **No verificado** aún: arranque de Hermes bajo otro usuario y servicio *Secondary Logon* | **Red: efectiva para todo proceso hijo (git, uv, pip…). Archivos: sin acceso a proyectos.** Verificable sin admin leyendo la regla + una sonda de conexión ejecutada como ese usuario (debe fallar) | **Una vez, como administrador (≈10 min):** crear usuario, regla y permisos. Alcance exacto abajo | Ninguna: Cindy permanece conectada y lanza equipos sola | Contraseña de un usuario sin privilegios guardada cifrada (DPAPI) para tu cuenta; si alguien controla tu cuenta puede usarla; reversible (borrar usuario y regla) |
| A' (solo por programa) | Reglas de salida por ejecutable (`hermes`, `python` del venv, `uv`, `git`) | Sí, misma intervención de admin | **Parcial:** solo los ejecutables listados; un hijo no listado escapa (el incidente HMA-07 fue justo `uv`) | Una vez (admin) | Ninguna | Medio: lista incompleta |
| B Sandbox / VM / WSL / Docker | Aislamiento fuerte | **No ahora:** no instalado; instalar = admin + reinstalación/reinicio + más RAM; Ollama está en el host | Alto | Alta | Media | Alto coste, no autorizado |
| C Config oficial de Hermes | `updates.check=false`, lazy installs off, plugins/catálogo off, proxy "muerto" | **Hecho** | **No es aislamiento**: reduce intentos, no los impide | Ninguna | Ninguna | Detección, no prevención |
| R (sin admin, conectado) | C + sinkhole/vigilancia por conexiones de los PID de Hermes + datos 100 % sintéticos + sin credenciales | Sí, ~1 ciclo de código | **Ninguno a nivel SO**; detección <1 s y parada | Ninguna | Ninguna | **Riesgo nuevo que debes aceptar expresamente**: un intento externo puede ocurrir antes de ser detectado (con material sintético y sin credenciales: bajo, no nulo) |

### Alcance exacto de la intervención única de E (borrador; NO ejecutada, se revisará contigo antes)
1. Crear usuario local estándar `HermesSandbox` (no administrador, contraseña aleatoria larga).
2. Una regla de salida *Block* con `LocalUser` = ese usuario, RemoteAddress = todo excepto 127.0.0.0/8 y ::1.
3. Permisos: `HermesSandbox` lectura+ejecución en la instalación de Hermes y Python; modificar solo en `…\HERMES\sandbox_run\`; sin acceso a `E:\PROYECTOS\PAPER SQX` ni otros proyectos.
4. No toca UAC, políticas, servicios ni el inicio de Cindy. Reversible con 2 comandos. Sin reinicio.
5. Después Cindy lanza Hermes como ese usuario con `Start-Process -Credential` (no requiere admin) y la puerta cambia `red_sin_ruta_por_defecto` por **«regla de bloqueo verificada + sonda externa fallida como HermesSandbox»**.

## Lo que ya avancé (sin tocar red ni permisos)
- `updates.check=false` en la configuración efectiva + validación + mutación (**regresión: 33+18+16+11 pruebas OK**). La puerta sigue DENEGADO por red, como corresponde.
- **Controlador de misiones** `adapters/mission_controller.py` (extensión simple, sin servicio): estados PENDING/READY/RUNNING/VALIDATING/COMPLETED/FAILED/BLOCKED/WAITING_FOR_USER_DECISION; dependencias, presupuesto de inferencias y tiempo (no se amplía solo), una tarea pesada a la vez, timeouts, cancelación, máx. 2 intentos, validación del entregable, persistencia atómica, recuperación tras interrupción, recursos (RAM).
- **Grupo de control HMA-09** `multiagent_research/hma09_control.py`: Python reparte *documental* y *cuantitativo*, Qwen responde, consolidación separada, verificación determinista contra una verdad calculada por Python y **no entregada al modelo**. `ollama_chat()` real existe pero NO se ha usado.
- **15 pruebas MOCK nuevas** (`test_mission_control.py`) OK. Corregí 1 defecto propio en el primer intento (formato `52.0` vs `52`), dentro del límite de 2 ciclos.

## Flujo habitual futuro (con E)
Tú: objetivo + presupuesto → Cindy: crea la misión (cola, presupuesto, modelo) → controlador: preflight de *esa* misión (puerta, recursos, regla verificada) → lanza Hermes+proxy+Ollama temporal → vigila y cierra → valida con Python → Cindy audita contra la matriz y te entrega **un informe**. Solo te llama (`WAITING_FOR_USER_DECISION`) por: instalar, gastar, ampliar permisos/presupuesto, datos restringidos, publicar, producción.
