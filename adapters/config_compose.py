"""Composicion ESTRUCTURADA y verificable de config.yaml temporal (sustituye a la concatenacion de texto del lanzador anterior).
Usa PyYAML ya instalado (no se instala nada). Garantiza: sin claves duplicadas, una sola seccion `agent`, conservacion de propiedades existentes, restauracion byte a byte.
La config efectiva se valida releyendola con un cargador que RECHAZA claves duplicadas. Solo biblioteca estandar + yaml."""
import atexit, copy, os, sys
import yaml

class DuplicateKeyError(ValueError): pass
class _UniqueLoader(yaml.SafeLoader): pass
def _construct(loader, node, deep=False):
    seen = set()
    for k, _ in node.value:
        key = loader.construct_object(k, deep=deep)
        if key in seen: raise DuplicateKeyError(f"clave duplicada: {key!r} (linea {k.start_mark.line + 1})")
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep=deep)
_UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct)

def load_unique(text):
    """Parsea YAML rechazando claves duplicadas en cualquier nivel. Devuelve dict ({} si vacio)."""
    if text.startswith("\ufeff"): text = text[1:]
    d = yaml.load(text, Loader=_UniqueLoader)
    return {} if d is None else d
def find_duplicates(text):
    try: load_unique(text); return []
    except DuplicateKeyError as e: return [str(e)]
def deep_merge(base, over):
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict): out[k] = deep_merge(out[k], v)
        else: out[k] = copy.deepcopy(v)
    return out
def disable_plugins(cfg, names):
    """Mueve plugins de plugins.enabled a plugins.disabled (la desactivacion gana en gate_manifest). No toca _default_plugins_installed (evita reinstalacion)."""
    p = cfg.setdefault("plugins", {}); en = [x for x in (p.get("enabled") or []) if x not in names]
    dis = list(p.get("disabled") or [])
    for n in names:
        if n not in dis: dis.append(n)
    p["enabled"] = en; p["disabled"] = dis; return cfg
def compose(base_text, overlay, disable=()):
    base = load_unique(base_text); cfg = deep_merge(base, overlay)
    if disable: disable_plugins(cfg, list(disable))
    text = yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True, default_flow_style=False)
    assert not find_duplicates(text) and load_unique(text) == cfg
    return text, cfg

PLUGINS_A_DESACTIVAR = ("google", "hermes-mobile-app-connector", "qqbot", "weixin")
# Jerarquia de tiempos (segundos). Orden obligatorio: child_timeout < run_budget < proxy_deadline < kill del lanzador (deadline+20).
TIEMPOS = {"compat": {"proxy_deadline_s": 420, "max_inference": 4, "run_budget_seconds": 380, "child_timeout_seconds": 150, "max_turns": 6, "child_max_iterations": 3},
           "pilot": {"proxy_deadline_s": 1200, "max_inference": 8, "run_budget_seconds": 1100, "child_timeout_seconds": 300, "max_turns": 8, "child_max_iterations": 4}}
def check_hierarchy(t):
    errs = []
    if not (t["child_timeout_seconds"] < t["run_budget_seconds"] < t["proxy_deadline_s"]): errs.append("orden de plazos invalido")
    if t["proxy_deadline_s"] > {"compat": 420, "pilot": 1200}[("compat" if t["max_inference"] == 4 else "pilot")]: errs.append("supera el maximo autorizado")
    return errs
def overlay_for(phase, proxy_port, model="qwen3.5:9b", context_length=65536):
    t = TIEMPOS[phase]; assert not check_hierarchy(t)
    return {"plugins": {"auto_update_check_hours": 0, "auto_apply": False},
            "model": {"provider": "custom", "base_url": f"http://127.0.0.1:{proxy_port}/v1", "default": model, "context_length": context_length},
            "agent": {"run_budget_seconds": t["run_budget_seconds"], "reasoning_effort": "none"},
            "delegation": {"max_concurrent_children": 1, "max_tasks_per_call": 2, "max_spawn_depth": 1, "child_timeout_seconds": t["child_timeout_seconds"], "oneshot_max_children": 2,
                           "max_iterations": t["child_max_iterations"], "inherit_mcp_toolsets": False},
            "security": {"allow_lazy_installs": False}, "model_catalog": {"enabled": False}, "updates": {"check": False}}
ALLOWED_TOP = frozenset({"_config_version", "plugins", "_default_plugins_installed", "model", "agent", "delegation", "security", "model_catalog", "updates"})
def _walk_keys(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield f"{path}.{k}" if path else str(k); yield from _walk_keys(v, f"{path}.{k}" if path else str(k))
    elif isinstance(o, list):
        for x in o: yield from _walk_keys(x, path)
def validate_effective(cfg, proxy_port, phase=None, model="qwen3.5:9b"):
    """Comprobaciones sobre la config EFECTIVA interpretada (no sobre el texto). F05: lista blanca de claves raiz y propiedades obligatorias. Devuelve la lista de defectos (vacia = valida)."""
    e = []; g = lambda *ks: _dig(cfg, ks)
    unknown = sorted(set(cfg) - ALLOWED_TOP)
    if unknown: e.append(f"claves raiz no previstas: {', '.join(unknown)}")
    for n in PLUGINS_A_DESACTIVAR:
        if n in (cfg.get("plugins", {}).get("enabled") or []): e.append(f"plugin habilitado: {n}")
        if n not in (cfg.get("plugins", {}).get("disabled") or []): e.append(f"plugin no desactivado: {n}")
    if cfg.get("plugins", {}).get("enabled"): e.append(f"plugins habilitados no previstos: {cfg['plugins']['enabled']}")
    if g("plugins", "auto_update_check_hours") != 0 or g("plugins", "auto_apply") is not False: e.append("actualizacion automatica de plugins no desactivada")
    if g("model", "base_url") != f"http://127.0.0.1:{proxy_port}/v1": e.append("model.base_url no apunta al proxy")
    if g("model", "provider") != "custom": e.append("model.provider no es el proveedor local explicito (custom)")
    if g("model", "default") != model: e.append(f"modelo efectivo distinto de {model}")
    if "11434" in repr(cfg): e.append("referencia al Ollama principal (11434)")
    if g("security", "allow_lazy_installs") is not False: e.append("allow_lazy_installs no es false")
    if g("updates", "check") is not False: e.append("updates.check (comprobacion pasiva de actualizaciones, red/git) no es false")
    if g("model_catalog", "enabled") is not False: e.append("model_catalog.enabled no es false (actualizacion de catalogos)")
    d = cfg.get("delegation", {})
    if d.get("max_concurrent_children") != 1 or d.get("max_spawn_depth") != 1: e.append("delegacion no limitada a 1/1")
    if not isinstance(d.get("max_tasks_per_call"), int) or d.get("max_tasks_per_call") > 2 or not isinstance(d.get("oneshot_max_children"), int) or d.get("oneshot_max_children") > 2: e.append("mas de dos trabajadores permitidos")
    if d.get("inherit_mcp_toolsets") is not False: e.append("delegation.inherit_mcp_toolsets no es false")
    if not isinstance(d.get("child_timeout_seconds"), int) or not isinstance(d.get("max_iterations"), int): e.append("delegation sin child_timeout_seconds/max_iterations")
    keys = list(_walk_keys(cfg))
    if [k for k in keys if "mcp" in k.lower() and not k.endswith("inherit_mcp_toolsets")]: e.append("servidores MCP presentes")
    if [k for k in keys if k.lower().split(".")[-1] in ("toolsets", "platform_toolsets", "tools", "enabled_toolsets")]: e.append("herramientas/toolsets generales heredables en la config")
    if "fallback_model" in cfg or "fallback" in repr(cfg).lower(): e.append("fallback presente")
    if not isinstance(g("agent", "run_budget_seconds"), int): e.append("agent.run_budget_seconds ausente (se perderia el presupuesto base)")
    if g("agent", "reasoning_effort") != "none": e.append("agent.reasoning_effort no es 'none' (valor esperado de las fases HMA-08)")
    if phase in TIEMPOS:
        t = TIEMPOS[phase]
        if g("agent", "run_budget_seconds") != t["run_budget_seconds"]: e.append(f"run_budget_seconds distinto del de la fase {phase}")
        if d.get("child_timeout_seconds") != t["child_timeout_seconds"] or d.get("max_iterations") != t["child_max_iterations"]: e.append(f"limites de hijos distintos de la fase {phase}")
    return e
def _dig(o, ks):
    for k in ks:
        if not isinstance(o, dict) or k not in o: return None
        o = o[k]
    return o

class ConfigGuard:
    """Escribe una config temporal y la RESTAURA siempre (excepcion, cancelacion, salida del proceso). Copia de respaldo en disco para recuperar tras un cierre brusco."""
    def __init__(self, path): self.path = path; self.bak = path + ".hma_guard"; self.orig = None; self.active = False
    def recover_stale(self):
        if os.path.exists(self.bak):
            data = open(self.bak, "rb").read(); open(self.path, "wb").write(data); os.remove(self.bak); return "restaurada_tras_cierre_brusco"
        return "limpio"
    def __enter__(self):
        self.status = self.recover_stale(); self.orig = open(self.path, "rb").read(); open(self.bak, "wb").write(self.orig); self.active = True; atexit.register(self.restore); return self
    def write_text(self, text): open(self.path, "w", encoding="utf-8", newline="").write(text)
    def restore(self):
        if not self.active: return True
        open(self.path, "wb").write(self.orig); ok = open(self.path, "rb").read() == self.orig
        if ok:
            try: os.remove(self.bak)
            except OSError: pass
        self.active = False; return ok
    def __exit__(self, *a): self.identical = self.restore(); return False
