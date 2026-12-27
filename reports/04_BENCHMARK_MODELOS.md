# 04 — Benchmark de modelos locales (estado al 2026-12-26 ~20:15)
Etiquetas: MEDIDO · VERIFICADO EN CÓDIGO · DOCUMENTADO · ESTIMADO · HIPÓTESIS · BLOCKED · NOT TESTED.
Datos 100 % sintéticos; solo loopback; un modelo y una solicitud a la vez; guardián de memoria (no iniciar con <5 GiB; abortar con <3 GiB en 3 muestras de 2 s).

## Qwen2.5-Coder 14B (qwen2, Q4_K_M, 48 capas, 8 KV heads, ctx declarado 32768; blob ac9bc7a69dab…) — metadatos MEDIDOS = ficha oficial
| Escalón | Resultado | Notas |
|---|---|---|
| 8192 | **5/5 recuperaciones exactas**, JSON válido, sin truncado (MEDIDO) | ~7 000 tokens en ~155 s (45 tok/s de prefill) |
| 16384 | **4/5 completadas** (4/4 exactas); el 5.º **no se ejecutó: ABORTADO por el guardián** (MEDIDO) | ~14 500 tokens en ~610 s (24 tok/s). RAM disponible mínima 1,28 GiB |
| 32768 | **NOT TESTED** (restricción de seguridad/presupuesto de memoria; no es un fallo demostrado) | KV FP16 = 6,0 GiB (ESTIMADO, verificado con la fórmula 0,1875 MiB/token) |
| 64000 | **NOT TESTED** (idem) | KV FP16 = 11,72 GiB (ESTIMADO) |
La extrapolación "una hora por turno" en 64k es un ESCENARIO HIPOTÉTICO, no un resultado medido.

Prefill medido por longitud (misma máquina, mismo modelo): 102 tok/s con 2,3 k tokens · 45 tok/s con 7 k · 24 tok/s con 14,5 k → velocidad decreciente con la longitud (MEDIDO). Causas candidatas (HIPÓTESIS, sin aislar): coste de atención creciente, reparto CPU/GPU fijo (30 capas en GPU), presión de RAM, concurrencia con otras cargas.

## Diagnóstico de memoria (4B)
- MEDIDO: cargar Qwen 14B a 8k con prompt mínimo baja la RAM disponible **8,86 GiB** (de 18,9 a 10,0); tras `keep_alive=0` se recupera a 18,88 GiB en **2,4 s**. → El modelo anterior NO tardaba en liberarse.
- MEDIDO: el 16k empezó con 5,89 GiB disponibles. Causa **no determinada** (HIPÓTESIS: carga concurrente, p. ej. finalización/verificación de la descarga de gemma4 o páginas modificadas).
- MEDIDO: el guardián (muestreo 2 s, 3 muestras) permitió caer a 1,28 GiB antes de abortar → **margen insuficiente**; propuesta: muestreo 0,5 s, 2 muestras, abortar a 4 GiB.

## Flash Attention y KV cache (4D) — servidor temporal 127.0.0.1:11500, Qwen 14B, ctx 8192, ~2,3 k tokens, 1 repetición por configuración
| Config | Evidencia en el registro del servidor | Prefill | Gen | ps size | Capas en GPU |
|---|---|---|---|---|---|
| A referencia | `--flash-attn auto`; "Flash Attention enabled" | 102,5 tok/s | 6,59 tok/s | 10,09 GiB | 30 |
| B FA=1 | `--flash-attn on`; `flash_attn = enabled` | 102,2 | 6,41 | 10,09 | 30 |
| C FA + KV q8_0 | `--cache-type-k/v q8_0`; KV 1536→819 MiB | 102,8 | 6,75 | 9,40 | 32 |
Conclusiones (MEDIDO): Flash Attention **ya está activo por defecto** (modo auto) con el backend Vulkan; la variable `OLLAMA_FLASH_ATTENTION:false` del servidor principal no significa apagado. KV Q8_0 **sí se aplicó** (−0,69 GiB, +2 capas en GPU) sin cambio apreciable de velocidad a 2,3 k tokens. n=1 por configuración: la variabilidad no está medida; la calidad de recuperación (1/1 exacta) es insuficiente para concluir. KV Q4_0: NOT TESTED. El runner es `llama-server` (llama.cpp) con `--no-jinja --chat-template chatml`.

## Gemma 4 31B (descargado, NO cargado)
Metadatos MEDIDOS: 60 capas; 32 cabezas; ctx declarado 262 144; Q4_K_M; 50 capas locales (SWA, ventana 1024, 16 KV heads, key/value 256) + 10 capas globales (4 KV heads, key/value 512; capas 5,11,…,59); sin KV compartido; capacidades: tools, vision, thinking.
KV FP16 ESTIMADO (si el runtime trunca las capas SWA a la ventana): globales 10×4×(512+512)×2 B = 80 KiB/token → 8k 0,63 GiB · 16k 1,25 GiB · 64k 4,88 GiB; locales 50×16×(256+256)×2 B×1024 tokens ≈ 0,78 GiB constantes. Total KV ≈ 1,4 / 2,0 / 5,7 GiB (8k/16k/64k). Si el runtime NO trunca SWA, el valor es mayor (no verificado).
Admisión de memoria ESTIMADA: pesos ≈ 20 GiB; calibrando con Qwen (caída de RAM disponible ≈ 0,88 × tamaño en `ollama ps`) → caída ≈ 19 GiB frente a 18,9 GiB disponibles → **NO admitido** (incumple el margen de 5 GiB). No se carga. Decisión: NOT TESTED por presupuesto de memoria.

## Hermes: requisito de contexto (VERIFICADO EN CÓDIGO)
`MINIMUM_CONTEXT_LENGTH = 64_000` (agent/model_metadata.py); `_enforce_minimum_context` en agent/agent_init.py lanza ValueError al arrancar si la ventana < 64 000; excepción solo LM Studio con `context_length` explícito. En Ollama local cuenta `model.ollama_num_ctx`. Es un piso de capacidad declarada, no la cantidad de tokens enviada por turno (el coste real del prompt fijo se mide con `hermes prompt-size`, en curso).

## Coste del prompt fijo de Hermes (5) — hermes prompt-size --json, HERMES_HOME y entorno propios, cwd sintetico
MEDIDO (bytes, NO tokens): prompt de sistema 7 306 B + esquemas de 19 herramientas 36 064 B = ~43,4 KB; skills/memoria/perfil/contexto de proyecto = 0 (home vacio, cwd sintetico). Mayores toolsets: file 4,9 KB, skills 4,7 KB, delegation 4,5 KB, connections 4,2 KB, browser-use 3,2 KB, code_execution 2,9 KB, terminal 2,6 KB, memory 2,6 KB, web 1,9 KB, clarify 1,7 KB.
ESTIMADO: ~11-14 k tokens fijos por llamada (3-4 B/token en JSON); NO es 64 k. Con la velocidad de prefill medida en Qwen (45 tok/s a 7 k) el primer turno costaria ~4-5 min; el ahorro por reutilizacion de prefijo en turnos siguientes esta NOT TESTED (4E).
Desviacion registrada: usar un HERMES_HOME nuevo hizo que Hermes preparase un entorno Python propio ("Installing Python dependencies", 0,13 GB, en sandbox\hermes_home_test). Origen de los paquetes (cache local vs red) NO verificado. config.yaml real intacto (mtime 2026-12-26 10:37:29). Perfiles A-E: NOT TESTED.
