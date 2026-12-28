# Política de saneamiento antes de publicar (repositorio público)
1. **Nunca publicar**: credenciales, tokens, claves, cookies, cabeceras de autorización, bases de sesiones (`state.db`), archivos `.env`, certificados, identificadores de cuentas financieras, datos de proyectos restringidos (holdouts, MT5 Live, VPS, PAPER SQX) ni referencias ocultas de experimentos pendientes.
2. **Antes de cada push**: `git add` selectivo → `python audit/security_scan.py --staged` (debe terminar con código 0: sin CRITICAL/HIGH) → revisar LOW/MEDIUM (rutas con nombre de usuario, correos de ejemplo).
3. **Configuración**: la real es local y no versionada (`sandbox/hermes_home_test/config.yaml`, `local/`); el repositorio solo contiene `examples/`.
4. **Informes y resultados**: sustituir rutas absolutas del usuario por rutas relativas o `%LOCALAPPDATA%`; no incluir cuerpos de prompts ni razonamiento interno; las referencias de experimentos se publican **después** de congelar las respuestas.
5. **Evidencia administrativa** (p. ej. incidente HMA-07): copia mínima en `reports/evidencia_HMA07/` o `evidencia_privada/` (ignoradas); solo se publica tras revisión manual.
6. **`.gitignore` no elimina** lo ya versionado ni el historial. Si algo sensible llegó a publicarse: detener publicación, avisar al titular, rotar el secreto; reescribir historial o cambiar visibilidad solo con autorización expresa.
7. **Rastreo**: cada publicación queda registrada (commit, rama, hash del manifiesto) en `reports/HISTORY.jsonl`.
