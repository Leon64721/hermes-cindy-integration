# Integración Cindy ↔ Hermes Agent (laboratorio experimental)

Evaluación profesional de Hermes Agent como colaborador de Cindy IA, con modelo local (Ollama, qwen3.5:9b), datos **exclusivamente sintéticos**.

- `adapters/` adaptador Python, guardián de memoria, proxy contador local, preflight y pruebas.
- `reports/` informes de la Etapa 1 y 2 (B01–B12) y `CURRENT_STATE.json`.
- `pilots/` pilotos 001–004, comparación ciega B11 y puntuadores.
- `multiagent_research/` Etapa 3 (HMA-01…13), incidente HMA-07 y regresiones.
- `benchmarks/`, `audit/`, `scripts/`, `profiles/`, `skills/`, `templates/`, `governance/`.

Puntos de entrada: `reports/06_CHECKPOINT_REANUDACION.md`, `reports/CURRENT_STATE.json`, `multiagent_research/INCIDENTE_HMA07.md`.

Notas: se omiten cachés, entornos instalados, bases de sesiones y la referencia oculta del piloto HMA-08 (para no invalidar el caso ciego). Las rutas contienen el nombre de usuario de Windows de la máquina de pruebas. No contiene credenciales.
