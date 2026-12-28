# 06 — Checkpoint de reanudación (RECONSTRUIDO 2026-12-26 ~22:00)
El archivo 06 original no existía al reanudar; este se reconstruyó a partir de los informes 00, 03, 04, 05, B01–B07 y los registros de esta sesión. Etiquetas: MEDIDO / DOCUMENTADO / ESTIMADO / HIPÓTESIS.

## Cómo arrancar Cindy sin elevación (método que funcionó)
Desde una PowerShell estándar: `Start-Process "C:\Program Files\Cindy\Cindy.exe"`. Abrirla desde Inicio/icono dejó el proceso principal en integridad alta (elevado). Causa raíz **NO demostrada**. Comprobación: `scripts\B02_v2_privilegios_entorno.ps1` (debe dar PASS).
Nota: B02 v1 y las comprobaciones en línea usaron la clase 20 (TokenElevation) interpretada como TokenElevationType; sus valores "DEFAULT" no eran informativos. Las conclusiones por **nivel de integridad** (clase 25) eran correctas.

## Estado (MEDIDO hoy)
- Privilegios de este proceso: Admin=False, integridad media (B02 v2 PASS).
- Ollama 0.40.25. Modelos: qwen3.5:9b (nuevo, digest 56671c2ab938…, 6,1 GiB, Q4_K_M, arq. qwen35, ctx declarado 262144, capacidades completion/vision/tools/thinking), gemma4:31b (DEFERRED), mistral, qwen2.5:32b, qwen2.5-coder:14b, llama3.2-vision:11b. Modelo global predeterminado: SIN CAMBIOS.
- B03: 22/22 pruebas (17 adaptador + 5 guardián) con Admin=False. Log: `reports/B03_tests_20261226.log`.
- B04: Hermes real contra MOCK loopback, PASS 9/9 (ver `B04_resultado.json`). MOCK ≠ inferencia real.
- B05: `B05_PERFILES_PROMPT.md` (19→0 herramientas; −90 % de bytes).
- B06: `benchmarks/b06_*.json`. B07: `B07_resultado*.json`, `HERMES-PILOT-001`.

## Reglas de seguridad vigentes (sin cambios)
Sin inferencia externa, sin fallback, sin credenciales reales, sin acceso a proyectos reales, sin toolset `file` sobre originales (incluye write_file/patch), sin Gemma4:31b, sin servicios/tareas programadas, UAC/políticas intactos, no cambiar el inicio automático de Cindy, no reiniciar Cindy con trabajos activos.

## Hallazgos técnicos que no hay que redescubrir
1. Sin `-t`, Hermes envía 19 herramientas. `-t clarify` → 0 herramientas en la solicitud (LITE). `-t none` es rechazado.
2. La CLI gateway rechaza `--run-budget`; usar `agent.run_budget_seconds` en config.yaml del HERMES_HOME (el adaptador impone el límite duro con taskkill).
3. Hermes lanza un proceso `gateway run --quiet --idle-exit` (python, perfil del HERMES_HOME del sandbox) que sobrevive a la CLI y sale por inactividad; los controles de "procesos restantes" deben contarlo.
4. `hermes --help` / `chat --help` abren el TUI y fallan sin consola (inofensivo); leer opciones desde `hermes_cli/_parser.py`.
5. qwen3.5:9b en esta máquina (RX 6600 XT 8 GiB, Vulkan): ctx 4k → 100 % GPU, 31–41 tok/s; ctx 64k KV f16 → 8,18 GiB total, 64 % GPU, ~13 tok/s; 64k + FA + KV q8_0 → 7,0 GiB, 79 % GPU, ~21 tok/s (FA solo, sin q8: igual que f16). Config elegida para el piloto: FA=1, KV q8_0, ctx 65536, parallel=1 en un servidor temporal 127.0.0.1:11500 (servidor principal 11434 intacto).
6. Descarga de qwen3.5:9b: unos 8 min (≈13 MB/s), no 73–84 min.

## Videos y papers
- Canales: UC verificados de Kevin Davey, SQ Oficial Español y Trading Lógico en `youtube/CANALES.md` (copia previa `CANALES.md.bak_20261226`).
- Cola de videos pendientes confirmados: 10 (8 previos + p4zUwJm-J78 [SQ-ES, 12-21] + JhAYxDfM5gk [Trading Lógico, 12-23]); Kevin Davey sin publicaciones desde el 21-dic (último 12-14, ya procesado). 2 estrenos programados de Estrategias Ganadoras sin disponer aún.
- Las 5 transcripciones antiguas (14–18 dic) NO se marcan como perdidas.
- Papers sin cierre (REGISTRO_EDGES.csv): 16 de 25 filas en estados no terminales (8 RECHAZADA y 1 CERRADA son terminales); detalle en el informe.

## Resultado del piloto real (2026-12-26 ~22:05)
- HERMES-PILOT-001 con qwen3.5:9b real (Ollama temporal 11500): 4 ejecuciones con datos distintos -> 3 PASS (5/5 validados con Python independiente) y 1 FAIL (BAD_JSON: el modelo devolvió JSON mal formado y escribió "Error en formato"; el adaptador lo detectó). Duraciones 49-84 s; entrada ~1 245 tokens; salida 371-659. Ollama recibió 1 solicitud de chat por ejecución. No es base para declarar fiabilidad general.
- HERMES_PREFLIGHT: `adapters\hermes_preflight.py` (solo lectura). Último resultado: `reports\PREFLIGHT_ultimo.json`. Estado estructurado: `reports\CURRENT_STATE.json`.

## Etapa 2 (2026-12-26 noche) - hitos
- **Arranque de Cindy que funciona:** `Start-Process "C:\Program Files\Cindy\Cindy.exe"` desde PowerShell estandar (integridad media). Arranques desde Inicio/icono salieron elevados; causa raiz NO demostrada.
- **Gateway residual (A):** proceso `hermes gateway run --quiet --idle-exit` autoarrancado por el cliente Hermes; HERMES_HOME del sandbox; se reutiliza entre ejecuciones; sale solo tras 600 s de inactividad (observado 22:05, `gateway.exit_clean`); ~31 MiB; solo loopback. Clasificado INFO (justificado y acotado), no PASS artificial.
- **Variables (B):** claves de proveedor presentes en el entorno de Cindy y en el de usuario (no se tocan). `build_env()` del adaptador entrega 0 variables de proveedor al hijo (prueba de regresion). Solo presencia/ausencia, sin valores.
- **Incidente de herramientas (C):** `allowed_tools=[]` enviaba 19 herramientas; corregido con `-t clarify`; `adapters/test_regresion_lite.py` (3 pruebas) verifica payload real = 0 herramientas.
- **Salida estructurada (B08, MOCK):** Hermes SI transmite `response_format` (json_schema) al endpoint cuando se declara en `custom_providers[].extra_body` del config (coincide por base_url y modelo). Por defecto NO lo envia. Falta comprobar que Ollama (Vulkan, qwen3.5) lo respeta de verdad (restringe tokens) -> pendiente de ventana sin competencia. Reporte: `reports/B08_soporte_salida_estructurada.json`. Config restaurada y verificada identica.
- **Parametros que Hermes envia:** reasoning_effort=medium (sin override), stream=true, sin temperature ni max_tokens.
- **Casos sinteticos PILOT-002/003/004:** `pilots/gen_cases.py` (6 casos c/u, semilla 20261226); publico en `pilots/casos/`, referencia en `pilots/_ref_oculta/` (no leer hasta cerrar respuestas). P4 autoverificado con pruebas Python. Grupo A (Cindy) ya respondido en `pilots/respuestas/A.json` ANTES de abrir la referencia.
- **Cola de videos:** `youtube/COLA_VIDEOS.csv`, conductor `_herramientas/procesar_cola_videos.py` en marcha (Ollama coder); ~7 min/video. Benchmarks pesados de Hermes esperan a que termine.
- **Papers:** `plans/MATRIZ_PAPERS_NO_TERMINALES_20261226.csv` (16 filas). Solo PAPER-008-v2 puede avanzar (revalidar con costes OANDA, sin holdout), sujeto a confirmar alcance. Trabajo realmente interrumpido: linea MFI2 (T9 PASS 2026-12-23, siguientes pasos en plans/PLAN-20261223) y MFI1 s00352 en VPS (bloqueado por falta de pegado en RDP, reanudar desde APLICAR.md paso 1). `plans/PAUSA` existe.
- **Videos (23:50):** los 10 de la cola quedaron COMPLETED (transcripcion, analisis Ollama por trozos, validacion automatica, 10 fichas en `youtube/fichas/20261226-*`, 10 filas nuevas en `PROCESADOS.md`, cola en `COLA_VIDEOS.csv`). Las cifras que el validador marco como ausentes eran artefactos (pie del borrador, "2.5" de qwen2.5); las fichas usan cifras del texto. Un borrador Ollama atribuyo 1.010 % en lugar de 1.001 % a un dato: corregido en la ficha. Ninguna estrategia es replicable con la infraestructura actual (reglas ocultas, futuros agricolas, acciones o TQQQ sin CFD en OANDA); candidata a pre-registro: efecto fix-yen dias 5/10 (USDJPY), pendiente de decision del titular.
- **Pilotos B/C (en curso):** `pilots/run_pilots.py` (servidor temporal 11500, guardian, reanudable, resultados en `pilots/raw/`). Luego `score.py` con A,B,C y combinacion D = A U C validado por evidencia literal.

## Actualizacion 2026-12-27 (Etapa 2): ver CURRENT_STATE.json (clave etapa2) e informes 07-13.
- Arranque diagnostico 10:02: Admin=False, integridad Media, HERMES_PREFLIGHT PASS. Hechos: B08 (07), B09 (08), B10 (09), B11 contrato (10, BLOCKED), valor anadido (11), recomendacion provisional (12), documentos largos (13). Pendiente: B11 ciega (subagentes) y PILOT-004 v2. Sin procesos temporales ni configuraciones sin restaurar tras cada experimento.

## 2026-12-27 tarde - Etapa 2 cerrada y Etapa 3 (multiagente) iniciada
- Auditoria de cierre de Etapa 2: multiagent_research/AUDITORIA_ETAPA_2.md. Conclusion acotada: revisor individual HERMES-LITE sin valor demostrado; Hermes como plataforma multiagente NO evaluado en Etapa 2.
- Etapa 3: informes multiagent_research/HMA_01..12. HMA-07 PASS mecanica (MOCK). INCIDENTE: HERMES_HOME nuevo => instalacion de dependencias + conexiones externas; etapa detenida (ver HMA_07). HMA-08 BLOCKED.
- Proximo paso: decision del titular (ver CURRENT_STATE.json etapa3.bloqueos_decision_titular).


## 2026-12-27 tarde (Etapa 3)
Incidente HMA-07 documentado; proxy 16/16; regresion Hermes+proxy+MOCK PASS; preflight v2 (5 secciones) WARN; caso HMA-08 generado (referencia oculta). **BLOQUEADO**: lanzar Hermes con Qwen real (`multiagent_research\hma_real.py compat|pilot`) hasta que el titular acepte el riesgo de red residual.


---
## ACTUALIZACIÓN 2026-12-27 (HMA-07R) — recuperación humana
- Estado vigente: `reports/CURRENT_STATE.json` (v2, solo vigente) · cronología: `reports/HISTORY.jsonl`.
- Etapas 1 y 2 cerradas. Etapa 3 en curso: **HMA-07R** (auditoría integral y correcciones) hecha en la rama local `review/hma07r-preflight-safety` (sin push).
- Informe: `multiagent_research/HMA_07R_AUDITORIA_INTEGRAL.md`. Auditor independiente: `audit/AUDITOR_HMA07R.md`.
- **No ejecutado**: `hma_real.py` (compat/pilot), HMA-08A/B, HMA-09. Bloqueo vigente: NETWORK (sin aislamiento de red del SO) + falta de autorización del titular. `python multiagent_research/hma_launch_gate.py compat` → DENEGADO.
- Arranque de Cindy sin elevación: `Start-Process "C:\Program Files\Cindy\Cindy.exe"` desde PowerShell estándar (causa raíz de la elevación: no demostrada).
- Pendiente del titular: D1 riesgo de red (V1/V2/V3), D2 destino de `hermes_home_hma07`, D3 aprobar push.

---
## Actualización 2026-12-27 (noche) — HMA-07R2
- Rama `review/hma07r-preflight-safety` (PR #1 borrador); código HMA-07R2: `809d02e` y `72cf30a`; main intacta `2c15d55`.
- F01/F02/F04/F05/F06/F07/T01/D01 cerrados; F03 mitigado para HMA-08A/B (sin exenciones, red observada); G01/G02 decididos. Pruebas locales 146/146; matriz 148 requisitos (114 PASS, 30 PARTIAL, 2 BLOCKED, 2 DEFERRED, 0 FAIL), verificador NO independiente.
- Estado: `READY_FOR_USER_AUTHORIZATION_HMA08A`. **No ejecutado**: hma_real.py, HMA-08A/B, HMA-09. Procedimiento: `multiagent_research/HMA_V2_PROCEDIMIENTO.md`; preparación: `HMA_08A_PREPARACION.md`.
- Arranque de Cindy que funcionó: `Start-Process "C:\Program Files\Cindy\Cindy.exe"` desde PowerShell estándar (causa raíz de la elevación no demostrada).

## 2026-12-27 (noche) — HMA-10 autonomía
- Ventana V2 manual SUSPENDIDA por el titular; HMA-08A autorizado pero BLOQUEADO por aislamiento (puerta DENEGADO). Propuesta: `multiagent_research/HMA_AUTONOMIA_PROPUESTA.md` (E recomendada; R alternativa). Nada de red/cortafuegos/admin tocado.
- Hecho local: `updates.check=false`; `adapters/mission_controller.py`; `multiagent_research/hma09_control.py` + 15 pruebas MOCK. Sin publicar.

## 2026-12-27 (noche) — Opcion E preparada
- Titular eligio E. Scripts candidatos en `sandbox_e/` (plan probado; nada aplicado). Verificador `adapters/isolation_e.py`, lanzador `adapters/sandbox_launch.py` (NO probados en ejecucion: el usuario no existe). Mision real Python+Ollama COMPLETED (3 inferencias, 18,4 s).
- Siguiente: el titular ejecuta E_SETUP_ADMIN.ps1 -Apply y dice 'E aplicada'. HMA-08A sigue sin ejecutar; puerta DENEGADO.
