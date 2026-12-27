# HMA-05 — Distribución de modelos (conceptual; sin descargas). Inventario real (Ollama 11434):
| Modelo | Tamaño | Familia | Parámetros | Cuantización |
|---|---|---|---|---|
| qwen3.5:9b | 6.1 GiB | qwen35 | 9.0B | Q4_K_M |
| gemma4:31b | 19.0 GiB | gemma4 | 30.7B | Q4_K_M |
| mistral:latest | 4.1 GiB | llama | 7.2B | Q4_K_M |
| qwen2.5:32b | 18.5 GiB | qwen2 | 32.8B | Q4_K_M |
| llama3.2-vision:11b | 7.3 GiB | mllama | 10.7B | Q4_K_M |
| qwen2.5-coder:14b | 8.4 GiB | qwen2 | 14.8B | Q4_K_M |

**Restricción técnica decisiva:** con el backend `default` de delegación, **todos los hijos usan el mismo modelo** (`delegation.model/provider/base_url`; el modelo es el del padre si están vacíos). La selección de modelo **por tarea** exige el plugin oficial *advanced-delegation* (`model_map`/`profile_routes`), **no instalado**, o un *delegation provider* propio (código nuevo, requiere autorización). Además, una GPU de 8 GiB admite un modelo pesado residente: cambiar de modelo por trabajador implica descargar/cargar (≈13 s de carga medida para qwen3.5:9b; el de 14 B no cabe como residente junto al 9 B).
| Arquitectura | Viabilidad |
|---|---|
|Local completa (qwen3.5:9b coordina y ejecuta)|Viable mecánicamente; **necesita validar tool-calling real**|
|Local heterogénea|**Parcialmente viable:** un único modelo para los hijos con el backend actual; mezclar modelos requiere plugin/provider no presente o ejecución en **fases** (Hermes con 9B, luego adaptador con coder-14B)|
|Híbrida (Cindy planifica, Hermes ejecuta equipo local)|**La más realista:** Cindy entrega un plan estructurado (tareas, contextos, criterios); Hermes ejecuta con modelos locales. Hermes no necesita un modelo externo como director (medido: planifica con guion en MOCK; con Qwen real **NO probado**). Sin consumos de API|
Gemma4:31b y Qwen2.5:32b: DEFERRED.
