# HMA-07R §15–16 — Alcance de HMA-08A/B/09 y niveles de capacidad de dirección

## Alcance experimental (separado; ninguno se ejecuta en HMA-07R)
| Fase | Objetivo | Presupuesto | Material | Estado |
|---|---|---|---|---|
| **HMA-08A** | compatibilidad de qwen3.5:9b con `delegate_task` (nivel 1: delegación dirigida) | ≤4 inferencias, ≤420 s, 2 subagentes | sintético | **BLOCKED** (NETWORK; ejecución no autorizada) |
| **HMA-08B** | primer equipo real: 1 coordinador + 2 especialistas, consolidación y calidad | ≤8 inferencias, ≤1200 s | documento científico sintético (`pilot_hma08/caso_hma08.txt`) | **BLOCKED** |
| **HMA-09** | comparación de arquitecturas (6 grupos) | independiente, **no** parte de las 8 inferencias | por diseñar | **NOT_TESTED**; requiere diseño y autorización independientes (generador independiente) |
Una autorización de HMA-08A **no autoriza** HMA-08B (la política de lanzamiento liga la autorización a la fase).
Referencia oculta de HMA-08: hash registrado en `governance/HMA08_REFERENCE_HASH.json`; no abierta; **comprometida públicamente** por `gen_caso.py` en `main` (ver `governance/HMA08_REFERENCE_HASH.json`): HMA-08B exige un caso nuevo.

## Niveles (no confundir)
| Nivel | Qué hace Cindy | Qué hace Hermes | Qué demuestra |
|---|---|---|---|
| **1 — Delegación dirigida** | especifica las dos tareas exactas | las distribuye correctamente | mecánica de delegación y permisos (HMA-08A) |
| **2 — Planificación supervisada** | da objetivo y máximo de especialistas | decide cómo repartir | calidad de la descomposición |
| **3 — Dirección de investigación** | da problema, presupuesto, restricciones y criterios de aceptación | diseña el plan, elige especialistas, delega, verifica y consolida | autonomía de coordinación (hipótesis estratégica) |
El éxito del Nivel 1 **no** demuestra capacidad de Nivel 3. HMA-08B se acerca al Nivel 2; el Nivel 3 queda sin evaluar.
