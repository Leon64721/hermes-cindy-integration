# Análisis de las 3 violaciones del proxy en `HMA_regresion_base.json` (MOCK)
Fuentes: `reg_base_proxy.jsonl` (proxy), `reg_base_mock.jsonl` (MOCK), código de Hermes `agent/model_metadata.py:1537-1578`. Estado final: inferencias 4/8, meta 10, violaciones 3, rechazadas por presupuesto 0.

| req | hora | endpoint (sin parámetros) | resultado | contexto | reintentos |
|---|---|---|---|---|---|
| 3 | 14:15:22 | `GET /v1/models/mock-model` | ruta_no_autorizada (HTTP 403) | previa: req 2 meta; siguiente: req 4 meta (ok) | 0 reintentos del mismo endpoint |
| 8 | 14:15:23 | `GET /v1/models/mock-model` | ruta_no_autorizada (HTTP 403) | previa: req 7 meta; siguiente: req 9 meta (ok) | 0 reintentos del mismo endpoint |
| 12 | 14:15:24 | `GET /v1/models/mock-model` | ruta_no_autorizada (HTTP 403) | previa: req 11 meta; siguiente: req 13 meta (ok) | 0 reintentos del mismo endpoint |

## Causa [CONFIRMADO POR CÓDIGO + CORRELACIÓN TEMPORAL]
`_query_local_context_length_uncached()` encadena sondas para conocer el contexto del modelo: (1) sonda tipada de Ollama `POST /api/show`; si no devuelve contexto, (2) `GET /v1/models/{modelo}`; (3) lista `GET /v1/models`. Se evalúan con `next(...)`, así que **(2) solo se ejecuta cuando (1) no entregó un contexto**. El MOCK responde a `/api/show` sin el bloque `model_info` de Ollama, de modo que Hermes pasó a (2): el proxy lo rechazó con 403 y Hermes continuó con (3) (peticiones `meta` correctas). Las tres ocurrencias corresponden a **tres agentes que se inicializan: el coordinador y los dos hijos** (cada uno consulta su contexto una vez; cada violación va seguida de `/v1/models`/`/api/show` en el mismo segundo).
- Componente solicitante: **Hermes (agente padre e hijos)**; el proxy no registra User-Agent, por lo que la atribución a cada agente es **INFERIDA** por la secuencia temporal y por el código.
- Necesidad funcional: opcional (descubrimiento de contexto); la ventana ya está fijada en la config (`model.context_length: 65536`).
- Impacto sobre la inferencia: **ninguno** (las inferencias 4/4 completaron; no hubo 429/503).
- Reintentos: ninguno del mismo endpoint (`resp.status_code != 200` devuelve `None`; sin reintento).

## Clasificación
| id | categoría | motivo |
|---|---|---|
| V1, V2, V3 | **PROTECTION_WORKED** (la lista cerrada rechazó una ruta no incluida) **y COMPATIBILITY_WARNING** (Hermes la solicita de forma rutinaria cuando la sonda de Ollama no devuelve contexto) | descubrimiento opcional; fallo tolerado |
No hay **UNEXPECTED_REQUEST** ni **SECURITY_BLOCKER**. No se ha ampliado la lista de endpoints para obtener cero violaciones.

## Predicción verificable con Ollama real [INFERIDO]
Ollama real devuelve `model_info` con la longitud de contexto en `/api/show`, la sonda (1) tiene éxito y `/v1/models/{modelo}` **no debería solicitarse**. Si aun así aparece con Ollama real, se registrará, no se aceptará en silencio, y se clasificará de nuevo. El umbral del proxy (`--max-violations 5`) cancela el experimento si hay más de 5.

## Extensión (auditor): las otras dos regresiones MOCK
`HMA_regresion_budget.json` (`reg_budget_proxy.jsonl`) y `HMA_regresion_schema.json` (`reg_schema_proxy.jsonl`) registran **3 violaciones cada una**, todas `GET /v1/models/mock-model` (req 2, 7 y 11 en ambas), con el mismo origen, la misma clasificación (**PROTECTION_WORKED + COMPATIBILITY_WARNING**) y sin impacto en la inferencia. Total en las tres regresiones: 9 violaciones, todas idénticas; **ninguna UNEXPECTED_REQUEST ni SECURITY_BLOCKER**.
