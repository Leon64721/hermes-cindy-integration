# Auditoría de configuración y plugins; impacto retrospectivo de la duplicación de `agent`
Niveles: **CONFIGURED** (escrito en la config) · **STATICALLY_VERIFIED** (validado leyendo la config efectiva interpretada) · **MOCK_VERIFIED** (observado con el MOCK) · **RUNTIME_VERIFIED** (observado en ejecución real de Hermes+modelo) · **NOT_TESTED**.

## 1. Estado por propiedad (config efectiva `local/effective_compat.yaml`, no publicada)
| Propiedad | Valor | Nivel |
|---|---|---|
| Una única sección `agent` | sí (`load_unique` no detecta duplicados) | STATICALLY_VERIFIED |
| `agent.run_budget_seconds` conservado | 380 (compat) / 1100 (pilot) | STATICALLY_VERIFIED |
| `agent.reasoning_effort` | `none` (decisión documentada del titular en tareas de extracción/clasificación; reduce razonamiento) | CONFIGURED; efecto sobre qwen3.5:9b medido en etapa 2 (RUNTIME histórico), no en esta config |
| Bloque `delegation` sin duplicados | sí | STATICALLY_VERIFIED |
| Máximo de dos trabajadores (`max_tasks_per_call: 2`, `oneshot_max_children: 2`) | sí | STATICALLY_VERIFIED; `validate_effective` **no lo exige** (F05) |
| Profundidad 1 / concurrencia 1 | `max_spawn_depth: 1`, `max_concurrent_children: 1` | STATICALLY_VERIFIED; MOCK_VERIFIED en HMA-07 (2 hijos reales, máx. 1 en vuelo) |
| Sin herramientas heredadas innecesarias | `-t delegation`; proxy rechaza otras (`--allowed-tools`) | MOCK_VERIFIED (HMA-07/regresión) ; RUNTIME_NOT_TESTED |
| Sin MCP adicional | sin claves `mcp*`; `inherit_mcp_toolsets: false` | STATICALLY_VERIFIED; `validate_effective` no lo exige (F05) |
| 4 plugins desactivados | en `plugins.disabled`, fuera de `enabled` | STATICALLY_VERIFIED |
| Que los plugins desactivados **no se importen** | — | **NOT_TESTED** (no se declara RUNTIME_VERIFIED) |
| Sin instalación automática | `security.allow_lazy_installs: false` + `HERMES_DISABLE_LAZY_INSTALLS=1` | CONFIGURED; MOCK_VERIFIED (4 regresiones sin instalaciones) ; no prueba de ausencia total |
| Sin actualización de catálogos | `model_catalog.enabled: false`, `plugins.auto_update_check_hours: 0`, `auto_apply: false` | CONFIGURED; el catálogo/`models.dev` se refrescó el 27-dic 10:03 en el home de pruebas (antes de estas medidas) |
| Restauración exacta tras fallos | `ConfigGuard` | MOCK_VERIFIED (4 pruebas); no probado sobre el home real durante una ejecución |

## 2. Matriz de impacto retrospectivo: ¿la duplicación de `agent` afectó a los experimentos históricos?
Reconstrucción: configuración base del baseline (`agent: run_budget_seconds: 300`) + el texto que cada script añadía; análisis con `find_duplicates` (detector que rechaza claves repetidas). Hipótesis: el `config.yaml` base era el mismo en cada experimento.
| Experimento / script | Cómo modificaba la config | ¿Claves duplicadas? | Impacto |
|---|---|---|---|
| B08, B09, `run_effort` (`reasoning_effort: none`) | `re.sub("^agent:\s*$", "agent:\n  reasoning_effort: none", count=1)`, o añade `agent:` si no existe | **No** (se inserta *dentro* del `agent:` existente; `run_budget_seconds` se conserva) | **Ninguno** |
| HMA-07 (`hma07_delegacion_mock.py`) | `cfg + DELEG` (delegation/security/model_catalog; sin `agent`) en un home **nuevo** | **No** para `agent` | Ninguno por esta causa (el impacto del incidente fue el `venv_sync`) |
| Regresiones `base/schema/budget` (`hma_regresion_hermes.py`) | plugins (inserta 2 claves) + `DELEG` (+ `custom_providers` en `schema`) | **No** (verificado por reconstrucción) | Ninguno |
| `hma_real.py` antiguo (compat/pilot) | base + bloque con segunda sección `agent:` | **Sí** (`agent` duplicada: gana la última, se perdía `run_budget_seconds: 300`) | **Nunca se ejecutó** (bloqueado por el modo automático): impacto cero |
| Intento de desarrollo del 27-dic ~13:58 | duplicación de `plugins:` (causa INFERIDA por el nombre y la hora del respaldo) | **Sí** → Hermes guardó `config.yaml.corrupt.20261227-135838` | Prueba descartada y repetida corregida; **no** produjo resultados registrados |
**Conclusión:** no hay evidencia de que la duplicación de `agent` haya contaminado ningún resultado histórico B01–B12 ni HMA-07. Limitaciones: la reconstrucción asume que el config base no cambió entre experimentos y no se conservaron los archivos efectivos de cada ejecución (por eso el `ConfigGuard` nuevo guarda el sha256 de la config efectiva en cada informe).
