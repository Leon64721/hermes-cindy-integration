# 13 — Documentos largos sintéticos (escalones 2k-16k) — 2026-12-27 · estado: PASS hasta 16k · 32k/64k NO PROBADOS

**Config:** qwen3.5:9b Q4_K_M, ctx configurado 65536, FA + KV q8_0, Ollama directo (`think=false`, `format` JSON Schema, temperatura 0), guardián activo, servidor temporal 11500. Por escalón 2 documentos (uno con contradicción de totales, otro sin ella); hechos de referencia al principio, mitad y final; relleno de párrafos similares con cifras distractoras. Referencia calculada por Python.
**Nota de diseño:** la primera pasada (esquema con campos numéricos como texto) fue DESCARTADA por fallo mío: el modelo dejó vacías las 3 cifras en 8/8 (archivada en `pilots/raw12_v1_descartado_esquema_string`). Se corrigió el esquema (tipo `number`) y se repitió: otro experimento, documentado.

| Tokens de entrada (reales) | Prefill | Tiempo total | Principio | Mitad | Final | Contradicción (detectada / sin falsa alarma) | RAM libre tras la llamada |
|---|---|---|---|---|---|---|---|
| 2.030 / 2.025 | 6,1 / 4,7 s | 23,8* / 10,2 s | 2/2 | 2/2 | 2/2 | 2/2 | 8,9 / 8,5 GiB |
| 3.915 | 10,6 s | 16,1 / 15,4 s | 2/2 | 2/2 | 2/2 | 2/2 | 8,6 / 8,2 GiB |
| 7.592 | 26,5 s | 32,2 / 32,0 s | 2/2 | 2/2 | 2/2 | 2/2 | 7,9 / 7,6 GiB |
| 14.954 | 76,5 s | 82,4 / 81,8 s | 2/2 | 2/2 | 2/2 | 2/2 | 7,2 / 6,8 GiB |
\*incluye carga del modelo.
- Exactitud 8/8 en todos los hechos y posiciones; 0 falsas alarmas de contradicción; la evidencia citada contenía ambas frases.
- Prefill: ≈ 330 tok/s a 2k y ≈ 195 tok/s a 15k (degradación con la longitud).
- Memoria: modelo 7,0 GiB (5,54 GiB en VRAM, resto en RAM), ctx 65536; RAM libre mínima del guardián **6,48 GiB** (por encima del umbral de aviso de 6 GiB; no hubo WARN, HOLD ni CANCEL). Comprometida máx. 36,7 de 55,9 GiB.
- **No se avanzó a 32k ni a 64k:** la RAM libre ya se acerca al umbral de aviso a 15k y el prefill tardaría ≈ 3 min y ≈ 10+ min. Requiere decidir antes si compensa.
- Limitación: tarea de recuperación literal en texto sintético repetitivo; no demuestra comprensión de documentos reales complejos, ni razonamiento multi-salto, ni funcionamiento a través de Hermes (no se probó con Hermes).
