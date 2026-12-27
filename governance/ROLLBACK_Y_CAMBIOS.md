# Registro de cambios y reversión — integración Hermes

## Cambios realizados hasta 2026-12-26
| # | Cambio | Reversión |
|---|---|---|
| 1 | Instalación de Hermes 1.1.1 en `%LOCALAPPDATA%\hermes` y entrada en PATH de usuario | Quitar `%LOCALAPPDATA%\hermes\bin` del PATH de usuario; borrar `%LOCALAPPDATA%\hermes` |
| 2 | Descarga de `gemma4:31b` con Ollama | `ollama rm gemma4:31b` |
| 3 | Carpeta `E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\` con 9 subcarpetas | Borrar la carpeta (solo contiene informes y plantillas) |

## No modificado (verificado por diseño)
Variables globales OPENAI_*/GEMINI_*, configuración de Cindy y de Claude Code, proyectos de producción, `config.yaml` de Hermes.

## Regla antes de tocar `config.yaml` de Hermes
Copiar a `E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\audit\private\` (carpeta con ACL solo para el usuario, excluida de Git y de informes). `config.yaml` no debe contener claves; `.env` NO se copia nunca.

- 2026-12-26 B04: sandbox/hermes_home_test/config.yaml + 'agent.run_budget_seconds: 300' (copia previa: config.yaml.bak_B04_20261226). adapters/cindy_hermes.py: eliminado '--run-budget' (la CLI gateway lo rechaza; el limite duro lo impone el adaptador con taskkill). Reversion: restaurar la copia .bak y el argumento.
