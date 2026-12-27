# Modelo de confianza de la autorización de lanzamiento
**Conclusión previa:** la exención de WARN **no es hoy una separación fuerte de autoridad** entre Cindy y el titular. Es un **control organizativo con detección de ediciones**.

## Qué protege y qué no
| Amenaza | ¿Protegida? | Mecanismo / límite |
|---|---|---|
| Edición manual accidental de `local/waivers.json` (caducidad, fase) | **Sí (detecta)** | sello sha256 de fase, ids, caducidad, nonce, frase |
| Un proceso local con escritura en `local/` fabrica una exención completa | **NO** | el sello no usa secreto; cualquier proceso del mismo usuario puede calcularlo |
| El agente (Cindy) ejecuta `make_waiver.py` | **Parcial** | exige consola interactiva (`isatty`) y la frase exacta; un agente con pseudo-terminal podría intentarlo. La regla "ningún agente lo ejecuta" es **organizativa** (esta instrucción del titular) |
| Reutilización de una exención para otra fase | **Sí** | `fase` en el sello y en `_waived` (prueba) |
| Reutilización para otra configuración/modelo/presupuesto de la misma fase | **NO (F03)** | el sello no incluye `config_sha256`/modelo/presupuesto |
| Exención sin caducidad o >24 h | **Sí** | `MAX_WAIVER_S` y `creado_epoch` |
| Reutilización repetida / uso no registrado | **NO (F03)** | sin uso único ni registro |
| Eximir BLOCKED/ERROR/NOT_TESTED | **Sí** | solo `WARN` es eximible (pruebas) |

## Comprobaciones pedidas (§10)
| Comprobación | Estado | Evidencia |
|---|---|---|
| Fase autorizada | PASS | `_waived(fase)`; prueba `exencion_de_compat_no_vale_para_pilot...` |
| Modelo / perfil / config / presupuesto (del **informe**) | PASS | `REQUIRED_CTX` comparado con `expected` — **pero** FAIL si `expected` viene incompleto (F02) |
| Modelo / config / presupuesto **de la exención** | **FAIL (F03)** | sello sin esos campos |
| Vigencia | PASS | `expira_epoch` y límite de 24 h |
| Condición concreta aceptada | PARCIAL | ids concretos (`checks`) sí; el **texto** de la condición no se guarda |
| Asociación con el estado del proyecto | NOT_TESTED | no existe |
| Registro de utilización | **FAIL (F03)** | no existe |
| Comportamiento ante cambios posteriores | PARCIAL | el informe va ligado al `config_sha256`; la exención no |
| Datos incompletos | **FAIL (F01/F02)** | fail-open demostrado |
| Estados no reconocidos | PASS | `ESTADO_DESCONOCIDO` deniega (prueba) |
| Compat y pilot independientes | PASS | prueba |
| Una exención no convierte todos los WARN en PASS | PASS | solo ids listados |
## Controles obligatorios que NO dependen de la exención
Modelo/proveedor (digest) y herramientas (proxy `--allowed-tools`), credenciales aisladas (entorno mínimo), presupuesto (proxy), guardián, integridad normal (`IsUserAnAdmin`), sin instalaciones (`HERMES_DISABLE_LAZY_INSTALLS`), proyectos restringidos fuera del `cwd`. **Límite:** los tres primeros dependen de que el lanzador pase los argumentos al proxy (F07).
## Reglas operativas vigentes (hasta una revisión de código)
1. Ningún agente crea ni ejecuta `make_waiver.py` ni escribe `local/waivers.json`. 2. `local/waivers.json` **no existe** hoy (verificado). 3. Cualquier exención real la crea el titular y se anota en `reports/HISTORY.jsonl`.
