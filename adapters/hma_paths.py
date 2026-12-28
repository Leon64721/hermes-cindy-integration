"""Rutas del laboratorio derivadas de la ubicacion del propio repositorio (portabilidad). Solo biblioteca estandar.
Sobrescribibles con variables de entorno AUTORIZADAS: HMA_LAB_ROOT (raiz del repo) y HMA_HERMES_INSTALL (instalacion de Hermes).
No lee credenciales. La configuracion local real (no versionada) vive en local/ (ver .gitignore)."""
import os
LAB_ROOT = os.path.abspath(os.environ.get("HMA_LAB_ROOT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
_LA = os.environ.get("LOCALAPPDATA", "")
HERMES_INSTALL = os.environ.get("HMA_HERMES_INSTALL") or os.path.join(_LA, "hermes")
OLLAMA_EXE = os.path.join(_LA, "Programs", "Ollama", "ollama.exe")
OLLAMA_MODELS_DIR = os.environ.get("HMA_OLLAMA_MODELS", r"E:\Ollama_Models")
def lab(*p): return os.path.join(LAB_ROOT, *p)
SANDBOX = lab("sandbox"); WORKSPACE_SYNTH = lab("sandbox", "workspace_synth"); HERMES_HOME_TEST = lab("sandbox", "hermes_home_test"); HERMES_HOME_HMA07 = lab("sandbox", "hermes_home_hma07")
ADAPTERS = lab("adapters"); REPORTS = lab("reports"); RESEARCH = lab("multiagent_research"); GOVERNANCE = lab("governance"); AUDIT = lab("audit"); LOCAL = lab("local")
