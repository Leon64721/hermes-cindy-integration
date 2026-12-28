# Reproducibilidad (HMA-07R §14)
| Elemento | Valor |
|---|---|
| Sistema operativo | Windows 11 Pro N for Workstations, compilación 26300 |
| Hardware | Ryzen 9 5900XT (16c/32t), 32 GB DDR4, Radeon RX 6600 XT 8 GiB, backend Vulkan |
| Python | 3.14.6 (solo biblioteca estándar en nuestro código; PyYAML 6.0.3 en user-site para la composición de config) |
| Hermes Agent | 1.1.1, commit `4f198968…` (24-dic-2026), instalación en `%LOCALAPPDATA%\hermes` (no modificada) |
| Ollama | 0.40.25; modelos en `E:\Ollama_Models` (variable `HMA_OLLAMA_MODELS`) |
| Modelo | `qwen3.5:9b`, digest completo `56671c2ab9385f9cfcb404638e32cd62d88e3501d44822208363c010179a3c90`, 6550825550 bytes, Q4_K_M, arquitectura qwen35 (`governance/approved_model.json`) |
| Configuración experimental | contexto 65536, Flash Attention, KV cache q8_0, 1 solicitud, 1 modelo residente |
| Backend gráfico | Vulkan (`OLLAMA_VULKAN=true`); versión del controlador/Vulkan **no registrada** [NOT_TESTED: no se consultó] |
| Recursos medidos (qwen3.5:9b, 64K, FA+KV q8_0) | modelo ≈ 7,0 GiB, 79 % en GPU, ≈ 21 tok/s, RAM libre mínima ≈ 10,1 GiB (etapa 2) |
| Dependencias de terceros añadidas | ninguna por nosotros |

## Rutas
Todo el código nuevo deriva la raíz de su propia ubicación (`adapters/hma_paths.py`); variables opcionales: `HMA_LAB_ROOT`, `HMA_HERMES_INSTALL`, `HMA_OLLAMA_MODELS`. Quedan rutas absolutas en scripts históricos de benchmarks/pilotos de etapas 1-2 **y en dos scripts PowerShell** (`adapters/hermes_clean.ps1`, `audit/watch_port_20128.ps1`) además de `scripts/B0x*.ps1` (ver `audit/REPOSITORY_AUDIT.md`); no se han refactorizado.

## Pruebas que NO necesitan modelo ni Hermes (reproducibles ahora)
`python adapters/test_adapter_fixtures.py` (17) · `test_memguard.py` (5) · `test_regresion_lite.py` (3) · `test_config_compose.py` (11) · `test_launch_authorization.py` (16) · `python multiagent_research/test_proxy.py` (16) · `test_proxy_hardening.py` (12) · `test_incidente_hma07.py` (6) · `python reports/test_state.py` (7). Usan servidores simulados loopback y no arrancan Hermes con un modelo.
`python multiagent_research/hma_launch_gate.py compat|pilot` evalúa la autorización sin arrancar nada (hoy: DENEGADO por NETWORK).

## Pruebas que REQUIEREN autorización expresa
`hma_regresion_hermes.py` (arranca Hermes real contra MOCK: puede producir tráfico de mantenimiento; se hizo antes de HMA-07R), `hma_real.py compat|pilot` (Ollama temporal + Hermes + qwen3.5:9b) y todo `pilots/`/`benchmarks/` que cargue el modelo.

## Entrada oculta
`multiagent_research/pilot_hma08/_ref/` no se versiona; su hash se registra en `governance/HMA08_REFERENCE_HASH.json` antes de ejecutar.
