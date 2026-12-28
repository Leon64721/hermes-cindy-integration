# Opción E — resumen para revisión antes de ejecutar (HERMES-PROJECT-E v1)
**Estado: candidato. NADA de esto se ha ejecutado con privilegios.** `E_SETUP_ADMIN.ps1` sin `-Apply` solo muestra el plan (ya se probó: no creó nada).

## Qué cambia (exacto)
| # | Cambio | Recurso |
|---|---|---|
| 1 | Usuario local **estándar** `HermesSandbox`, contraseña aleatoria de 32 caracteres, grupo *Usuarios*, nunca administrador, sin inicio de sesión automático | cuenta local, descripción `HERMES-PROJECT-E v1` |
| 2 | Credencial **cifrada con DPAPI** solo para tu cuenta (`Export-Clixml`); la contraseña no se imprime ni se guarda en claro | `%LOCALAPPDATA%\HermesSandbox\credential.clixml` (ACL solo tú) |
| 3 | Carpeta de trabajo con *Modificar* solo para HermesSandbox | `C:\ProgramData\HermesSandbox\{run,home}` |
| 4 | Lectura+ejecución en 4 subcarpetas de la instalación de Hermes (**no** config, sesiones ni memorias) | `…\hermes\{bin,hermes-agent,installs,runtime}` |
| 5 | **3 reglas de Firewall** de salida *Block* limitadas a ese usuario: (a) todo salvo loopback, IPv4 e IPv6; (b) loopback TCP salvo 11592 y salvo el rango efímero ≥49152; (c) loopback UDP | grupo `HERMES_SANDBOX_E` |
| 6 | **ACE de denegación** heredable para HermesSandbox en `E:\` (y `D:\` solo con `-ProtectD`) | metadatos de permisos de la unidad |

**Por qué el punto 6:** `E:\` concede *Usuarios autentificados: Modificar* a cualquier usuario nuevo. Sin la denegación, HermesSandbox leería y escribiría en `E:\PROYECTOS`, `PAPER SQX`, `MT5_DEMO_*`, etc. La denegación solo afecta a ese usuario, añade una ACE heredada a cada objeto (≈ medio millón solo en `PROYECTOS`; puede tardar decenas de minutos) y se revierte con `/remove:d`.
**No toca:** UAC, Defender, cortafuegos global, cuentas/reglas `CodexSandbox*`, servicios, tareas, inicio de Cindy, Telegram/MT5/VPS, proyectos, conectividad.

## Limitaciones (documentadas antes de cualquier PASS)
- **E-L1 (importante):** el Firewall de Windows no permite dejar abierto *solo* el puerto del proxy en loopback sin romper Python/asyncio (usa `socketpair` en loopback efímero). Se bloquea todo el loopback TCP salvo 11592 y salvo ≥49152. Servicios locales que escuchen en ≥49152 (p. ej. puertos aleatorios de otras aplicaciones) **son alcanzables** por HermesSandbox. Mitigación: ningún dato privado en su alcance, lista de oyentes en la evidencia. *Requiere tu aceptación expresa.*
- **E-L2:** la denegación de archivos es por unidad; objetos con herencia desactivada o unidades no cubiertas conservan sus permisos (C:\Users\* ya es privado por defecto).
- **E-L3:** ICMP a loopback no se bloquea. **E-L4:** la credencial DPAPI es recuperable por cualquier proceso de tu cuenta (protege a un usuario sin privilegios; evitarla exigiría un servicio o tarea programada, no autorizados).
- Alternativa **sin contraseña**: *AppContainer* (aislamiento de archivos sin tocar ACL de E:, sin red por defecto) — **no probada** con Hermes/Python; no se propone ahora.

## Tu única intervención
1. Abre **Terminal (Administrador)** con **tu cuenta de siempre** (el script comprueba que sea la misma que lanza Cindy).
2. `cd E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\sandbox_e`
3. `powershell -ExecutionPolicy Bypass -File .\E_SETUP_ADMIN.ps1` → lee el plan. Luego `… -File .\E_SETUP_ADMIN.ps1 -Apply` (añade `-ProtectD` si quieres proteger también `D:\`). Espera «LISTO».
4. Dime **«E aplicada»**. Reversión: `…\E_ROLLBACK_ADMIN.ps1 -Apply` (archiva la carpeta con `-ArchiveWork`, no borra).

## Qué haré después, solo (sin administrador)
`python adapters\isolation_e.py` → 3 evidencias exigidas a la vez: (1) reglas leídas y **cobertura demostrada** (IPv4/IPv6, puertos), (2) sondas lanzadas **como HermesSandbox** (externo v4/v6, LAN propia, loopback no autorizado, Ollama 11434, archivos canario en E:\, config privada de Hermes) y (3) **controles positivos** desde tu cuenta para atribuir cada fallo a la regla. Si falta cualquiera ⇒ BLOCKED. Después: ejecutar Hermes como HermesSandbox con el lanzador (`sandbox_launch.py`, Job Object que cierra todo el árbol) y la única ejecución HMA-08A autorizada.
