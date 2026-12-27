# 00 — Inventario del sistema y de la instalación de Hermes
Fecha: 2026-12-26 · Sanitizado: sin claves, sin valores de variables, sin contenido de `.env`.

## Hardware (medido con CIM/PowerShell)
| Elemento | Valor |
|---|---|
| SO | Windows 11 Pro N for Workstations 10.0.26300 |
| CPU | AMD Ryzen 9 5900XT, 16 núcleos físicos / 32 lógicos |
| RAM | 31,9 GB instalados (4 × 8 GB @ 2667 MT/s); libres al medir: 16,2 GB |
| Memoria comprometida | 22,4 GB en uso / límite 55,9 GB |
| Paginación | `C:\pagefile.sys` 24 576 MB; uso 137 MB; pico 2 958 MB |
| GPU | AMD Radeon RX 6600 XT, 8 GiB (según Ollama; el CIM reporta 4 095 MB por tope de 32 bits) + adaptador virtual Parsec (sin memoria) |
| Aceleración Ollama | **Vulkan** sobre la RX 6600 XT (log del servidor: `library=Vulkan ... total="8.0 GiB"`). No hay CUDA. |
| Disco libre | C: 313 GB · D: 725 GB · E: 309 GB |
| PowerShell | 5.1.26100.10248 |
| Ollama | 0.40.25 |

Modelos de Ollama instalados: mistral:latest (4,4 GB), qwen2.5:32b (19 GB), llama3.2-vision:11b (7,8 GB), qwen2.5-coder:14b (9,0 GB). En descarga: gemma4:31b. Cuantización y digest: pendientes de leer con `ollama show` (Fase 4).

## Hermes
| Elemento | Valor |
|---|---|
| Versión | Hermes Agent 1.1.1 (2026.9.24), `hermes --version` |
| Ejecutable | `C:\Users\LEON6\AppData\Local\hermes\bin\hermes.exe` (único en PATH) |
| Repositorio | `https://github.com/NousResearch/hermes-agent.git`, instalado por git |
| Commit | `4f19896848cf7d09d934ec99c12f1c2e6c7de6ec` (2026-12-24) |
| Etiqueta | `canary.20261224T205128Z-v1.1.1` → **es un build canary, no una versión estable** (aunque `hermes --version` diga "stable") |
| Cambios locales | 0 archivos (`git status --porcelain`) |
| Datos/config | `C:\Users\LEON6\AppData\Local\hermes\` (`config.yaml`, `.env`, `skills`, `memories`, `sessions`, `logs`, `telemetry`, `plugins`) |
| Instalaciones duplicadas | No se encontraron otras (`~/.hermes`, `%APPDATA%\hermes`, Program Files) |
| Python | 3.14.9 en el entorno propio de Hermes (`installs\...\venv`); existe además `C:\Python314` del sistema |
| Integridad | Árbol git limpio y mismo commit en `install-stamp.json`; el instalador verifica SHA256 de uv y Git portable. No se verificó firma de commits. |

## Estado (escala solicitada)
Instalado: SÍ · Configurado: NO (config por defecto, sin proveedor elegido) · Disponible: SÍ (`hermes` responde) · Ejecutado: SOLO diagnóstico (0 sesiones de inferencia) · Probado/Validado/Integrado/Producción: NO.
