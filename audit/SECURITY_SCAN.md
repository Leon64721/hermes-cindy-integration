# SECURITY_SCAN — repositorio público (baseline --worktree)

Escaneo local, sin servicios externos; **no se imprimen valores**. Archivos escaneados: 962.

| Gravedad | Categoría | Archivos | Acción recomendada |
|---|---|---|---|
| MEDIUM | CORREO_ELECTRONICO | 1 | comprobar si es dato personal (ignorar noreply/ejemplos) |
| LOW | IDENTIFICADOR_DE_SESION | 317 | sintetico; revisar si identifica una sesion real |
| LOW | REFERENCIA_OCULTA_DE_EXPERIMENTO | 13 | correcta solo si el experimento ya esta congelado (HMA-08 pendiente: NO debe publicarse) |
| LOW | RUTA_PROYECTO_ABSOLUTA | 24 | sustituir por rutas relativas en codigo (portabilidad) |
| LOW | RUTA_USUARIO_WINDOWS | 34 | sustituir por variables/rutas relativas en documentos publicos (revela nombre de usuario) |

## Interpretación (revisada a mano)
- **CORREO_ELECTRONICO (1 archivo, MEDIUM)**: `multiagent_research/docs_oficiales/cli_commands.txt` línea ~209: patrón tipo `xxxxx@g.us` de la documentación oficial de Hermes (ejemplo de identificador de grupo de mensajería), no un correo personal. Sin acción.
- **IDENTIFICADOR_DE_SESION (LOW)**: IDs `local-…` sintéticos de las tareas de prueba del adaptador (`audit/tasks/*`). Sin acción; no corresponden a sesiones reales de proveedores.
- **RUTA_USUARIO_WINDOWS / RUTA_PROYECTO_ABSOLUTA (LOW)**: revelan el nombre de usuario de Windows y la estructura local en resultados/informes ya publicados. El código ahora deriva las rutas de su ubicación (HMA-07R). Los resultados históricos no se reescriben: **no se reescribe el historial ni se cambia la visibilidad sin autorización**.
- **REFERENCIA_OCULTA_DE_EXPERIMENTO (LOW)**: `pilots/b11/_ref` y `_ref_oculta` pertenecen a experimentos **ya cerrados** y publicados a propósito; la referencia de **HMA-08 no está publicada** (verificado: ausente del commit y en `.gitignore`).
- **No se encontraron** tokens, claves privadas, cookies, cabeceras de autorización, `.env`, certificados ni identificadores financieros. Esto es **ausencia de coincidencias con patrones conocidos, no una garantía** de ausencia total.
- Documentación `sandbox/hermes_home_test/config.yaml` (publicada en el baseline) no contenía credenciales, pero habilitaba 4 plugins innecesarios; se **retiró del índice** en esta rama y se sustituye por `examples/` (el archivo real queda local).
- El **historial git** tiene un solo commit (el baseline), ya escaneado en esta pasada.
