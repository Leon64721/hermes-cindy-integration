"""PUERTA DE LANZAMIENTO HMA (etapa A). NO arranca Hermes, ni Ollama, ni el proxy: solo compone la config EN MEMORIA, ejecuta el preflight ligado a la fase y aplica la politica estricta.
Uso de diagnostico: python hma_launch_gate.py compat|pilot  -> imprime PERMITIDO/DENEGADO y los motivos (codigo 0 si permitido, 2 si denegado)."""
import hashlib, json, os, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adapters"))
import config_compose as cc, hma_paths as hp, launch_authorization as la, cindy_hermes as ch
OLLAMA_PORT, PROXY_PORT, MODEL, PROFILE = 11500, 11592, "qwen3.5:9b", "HERMES-ORCHESTRATOR"
WAIVERS = os.path.join(hp.LOCAL, "waivers.json")     # NO versionado: solo el titular crea exenciones (fase + ids concretos + caducidad)
EFFECTIVE_TEXT = [""]
def build(phase):
    t = cc.TIEMPOS[phase]; base = open(os.path.join(ch.HERMES_HOME, "config.yaml"), encoding="utf-8", newline="").read()
    text, cfg = cc.compose(base, cc.overlay_for(phase, PROXY_PORT, MODEL), disable=cc.PLUGINS_A_DESACTIVAR)
    errs = cc.validate_effective(cfg, PROXY_PORT); EFFECTIVE_TEXT[0] = text
    expected = {"fase": phase, "perfil": PROFILE, "modelo": MODEL, "proxy_port": PROXY_PORT, "max_inference": t["max_inference"], "deadline_s": t["proxy_deadline_s"], "config_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}
    return {"text": text, "cfg": cfg, "errors": errs, "expected": expected, "tiempos": t}
def run_preflight(expected):
    os.makedirs(hp.LOCAL, exist_ok=True); ef = os.path.join(hp.LOCAL, f"effective_{expected['fase']}.yaml"); open(ef, "w", encoding="utf-8").write(EFFECTIVE_TEXT[0])
    a = ["--effective-config", ef, "--phase", expected["fase"], "--profile", expected["perfil"], "--model", expected["modelo"], "--proxy-port", str(expected["proxy_port"]), "--max-inference", str(expected["max_inference"]), "--deadline-s", str(expected["deadline_s"]), "--config-sha256", expected["config_sha256"]]
    subprocess.run([sys.executable, os.path.join(hp.ADAPTERS, "hermes_preflight_v2.py")] + a, capture_output=True, timeout=120)
    return json.load(open(os.path.join(hp.REPORTS, "PREFLIGHT_v2_ultimo.json"), encoding="utf-8"))
def evaluate(phase, now=None):
    b = build(phase)
    if b["errors"]: return False, ["config efectiva invalida: " + "; ".join(b["errors"])], None, b
    rep = run_preflight(b["expected"]); ok, why = la.authorize_stage_a(rep, b["expected"], la.load_waivers(WAIVERS), now=now)
    return ok, why, rep, b
if __name__ == "__main__":
    ph = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in cc.TIEMPOS else "compat"; ok, why, rep, b = evaluate(ph)
    print(f"FASE {ph}: {'PERMITIDO' if ok else 'DENEGADO'} | config sha256 {b['expected']['config_sha256'][:16]} | presupuesto {b['expected']['max_inference']} inferencias / {b['expected']['deadline_s']} s")
    for w in why: print("  -", w)
    sys.exit(0 if ok else 2)
