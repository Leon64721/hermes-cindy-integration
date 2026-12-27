# 03 — Diagnóstico del puerto local 20128 y del proveedor efectivo
Fecha: 2026-12-26 · Solo diagnóstico pasivo; no se envió ninguna consulta al puerto; no se mostraron valores de variables.

## Puerto 20128
- `Get-NetTCPConnection -LocalPort 20128` y `netstat -ano`: **ningún proceso escucha en ese puerto ahora**.
- Procesos en escucha en puertos altos de loopback al medir: ollama (11434), Cindy (52653, 58280, 59278), daemon-node (58079), postgres (5432), Discord, EA Desktop. Ninguno es 20128.
- No hay procesos con nombre router/proxy/gateway/litellm.
- Búsqueda de "20128" en 741 archivos de configuración de Cindy (json/yaml/toml/md, 3 niveles): **sin coincidencias**.
- Resultado: **la aplicación propietaria NO está identificada.** Estado: BLOCKED por falta de evidencia (el servicio no está activo). No se puede afirmar que sea Cindy ni un gateway concreto.

## Variables globales (solo presencia y alcance)
- `OPENAI_API_KEY`, `GEMINI_API_KEY`, `OPENAI_BASE_URL`: presentes en el entorno del proceso y a nivel de **usuario**. No se modificaron.
- `OPENAI_BASE_URL` apunta a `http://localhost:20128/v1` (esta URL no es secreta; el valor de las claves no se leyó).
- `ANTHROPIC_*`/`OPENROUTER_*`: ausentes en el entorno. El `.env` de Hermes solo contiene variables de depuración/navegador (nombres revisados; sin claves).

## Proveedor: detectado ≠ configurado ≠ efectivo ≠ ejecutado
| Concepto | Evidencia |
|---|---|
| Detectado | `hermes status`: Providers = OpenAI API, Gemini API key, Anthropic |
| Configurado | `config.yaml`: `provider: "auto"`, `default: anthropic/claude-opus-4.6`, `base_url: https://openrouter.ai/api/v1` (valores de plantilla) |
| Efectivo (según status) | Model anthropic/claude-opus-4.6 · Provider "OpenAI API" |
| Ejecutado | **0 solicitudes de inferencia**: `sessions\` vacía; `agent.log` solo registra carga de plugins y una petición GET al catálogo de plugins de `hermes-assets.nousresearch.com` durante la instalación |

Conclusión: con `provider: auto` Hermes habría usado las variables OpenAI heredadas (destino local 20128, hoy caído). **No hay evidencia de que se haya consumido ninguna credencial ni enviado ningún dato.**

## Aislamiento (verificado en la ayuda de la CLI instalada)
Opciones oficiales de `hermes chat`: `--provider`, `--base-url`, `--ignore-user-config`, `--ignore-rules`, `--safe-mode`, `--oneshot`, `-Q`, `--max-turns`, `--run-budget`, `-t/--toolsets`; y `hermes profile create/use/...`. Diseño previsto (Fase 5): perfil propio + proceso lanzado con entorno limpio (sin las variables OPENAI/GEMINI) + `--provider custom --base-url http://127.0.0.1:11434/v1`. Pendiente de probar y de verificar con tráfico/registro.
