# 09 — Desglose de latencia de Hermes (B10) — 2026-12-27 · estado: PASS

**Método:** Hermes-LITE real (`-t clarify`) contra el proveedor MOCK en loopback (sin modelo: aísla la sobrecarga de Hermes + adaptador), relojes de pared sin solapes. Toma FRÍA: se esperó 580 s a que el gateway autoiniciado del sandbox saliera solo por inactividad (no se finalizó ningún proceso). Después 6 tomas calientes. Prompt ≈ 1,5 KB (similar a las tareas reales).
- `pre` = primera solicitud al proveedor − inicio del adaptador (preparación + arranque de la CLI + carga de config + contrato + gateway hasta la 1.ª petición).
- `post` = fin del adaptador − petición (procesado de la respuesta por Hermes + cierre + parseo y validación del adaptador).

| Toma | pre | post | Total |
|---|---|---|---|
| FRÍA (gateway nuevo) | 15,49 s | 0,38 s | 15,88 s |
| Caliente (mediana de 6) | 1,90 s | 0,23 s | 2,13 s (rango 2,04-2,16) |

**Resultado:** la sobrecarga fija de Hermes + adaptador es **≈ 2,1 s en caliente** y **≈ 15,9 s solo una vez** cuando el gateway no está activo (arranca solo y se reutiliza 600 s después de la última tarea). **La hipótesis de 45-50 s de sobrecarga fija queda REFUTADA.**

## Atribución del tiempo (tareas reales, mediana)
| Tarea | Total | Hermes + adaptador | Ollama (carga + prefill + generación) |
|---|---|---|---|
| B09 D (Hermes, esquema, reasoning none) | 12,8 s | ≈ 2,1 s (≈ 16 %) | ≈ 10,7 s (≈ 84 %) |
| B09 B (Ollama directo) | 9,3 s | 0 | 9,3 s (100 %) |
| PILOT-002/003/004 C (Hermes, medium) | 81 s | ≈ 2,1 s (≈ 3 %) | ≈ 79 s (≈ 97 %) |
- Los 49-84 s de PILOT-001 y los picos de 219-435 s (incluidos los 2 TIMEOUT) son **inferencia**: `reasoning_effort=medium` genera 1.100-1.500 tokens de salida a ~21 tok/s. No es arranque de Hermes.
- La diferencia Hermes − Ollama directo en B09 (12,8 − 9,3 = 3,5 s) = 2,1 s de infraestructura + ≈ 1,4 s de prompt de sistema/entrada adicional (≈ 1.500 tokens de entrada frente a menos de 400, con caché de prefijo parcial).
- Carga fría del modelo (primera llamada tras arrancar el servidor): ≈ 13 s adicionales (B08 A-0: 23,3 s frente a ≈ 10 s).

## No observable / estimado
Carga de config, inicialización de CLI y gateway no se separan sin modificar Hermes: se miden juntas dentro de `pre`. Tiempo hasta el primer token de Hermes no es observable desde fuera (sí en Ollama directo: `ttft_s`). Tiempo de razonamiento se infiere por tokens de salida, no se mide directamente.

## Optimizaciones oficiales evaluadas
| Opción | Efecto medido | Estado |
|---|---|---|
| `reasoning_effort: none` | 3× menos tokens de salida, máx 435 → 117 s | Candidata para extracción/clasificación |
| Reutilizar el gateway (idle-exit 600 s, ya activo por defecto) | evita 13,6 s por tarea si hay tareas seguidas | Ya es el comportamiento; sin servicio persistente |
| Agrupar registros en una sola solicitud | amortiza ≈ 2,1 s por tarea (5 solicitudes individuales ≈ 10,5 s de infraestructura frente a 2,1 s) | Recomendado cuando las tareas son independientes y pequeñas |
| Esquema estructurado | elimina BAD_JSON y reintentos | Recomendado |
| Modelo residente | evita ≈ 13 s de carga | Mantener `keep_alive` mientras se trabaja |
Sin cambios en código de Hermes, sin servicios nuevos, sin gateway persistente.
Datos: `reports/B10_latencia_mock.json`, `pilots/b10_latencia.py`.
