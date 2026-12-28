"""PUERTA DE LANZAMIENTO HMA (etapa A). NO arranca Hermes, ni Ollama, ni el proxy: solo compone la config EN MEMORIA, ejecuta el preflight ligado a la fase y aplica la politica estricta.
Uso de diagnostico: python hma_launch_gate.py compat|pilot  -> imprime PERMITIDO/DENEGADO y los motivos (codigo 0 si permitido, 2 si denegado)."""
import hashlib, json, os, subprocess, sys, time, uuid
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adapters"))
import config_compose as cc, hma_paths as hp, launch_authorization as la, cindy_hermes as ch
OLLAMA_PORT, PROXY_PORT, MODEL, PROFILE = 11500, 11592, "qwen3.5:9b", "HERMES-ORCHESTRATOR"
WAIVERS = os.path.join(hp.LOCAL, "waivers.json")     # NO versionado: solo el titular crea exenciones (fase + ids concretos + caducidad)
EFFECTIVE_TEXT = [""]
def build(phase, run_id=None):
    t = cc.TIEMPOS[phase]; base = open(os.path.join(ch.HERMES_HOME, "config.yaml"), encoding="utf-8", newline="").read()
    text, cfg = cc.compose(base, cc.overlay_for(phase, PROXY_PORT, MODEL), disable=cc.PLUGINS_A_DESACTIVAR)
    errs = cc.validate_effective(cfg, PROXY_PORT, phase, MODEL); EFFECTIVE_TEXT[0] = text
    expected = {"fase": phase, "perfil": PROFILE, "modelo": MODEL, "proxy_port": PROXY_PORT, "max_inference": t["max_inference"], "deadline_s": t["proxy_deadline_s"], "config_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "run_id": run_id or uuid.uuid4().hex, "endpoint": f"http://127.0.0.1:{PROXY_PORT}/v1"}
    return {"text": text, "cfg": cfg, "errors": errs, "expected": expected, "tiempos": t}
def run_preflight(expected, runner=None, now=None):
    """F04: un informe POR EJECUCION (archivo propio por run_id), subproceso con codigo de salida valido (0/1 del preflight), informe presente, integro, generado DESPUES del lanzamiento y con el run_id actual.
    `runner(cmd, timeout)->returncode` es inyectable para pruebas (nunca arranca Hermes). Devuelve el informe o un dict {"_error": ...}; jamas reutiliza un informe historico."""
    os.makedirs(hp.LOCAL, exist_ok=True); ef = os.path.join(hp.LOCAL, f"effective_{expected['fase']}.yaml"); open(ef, "w", encoding="utf-8").write(EFFECTIVE_TEXT[0])
    out = os.path.join(hp.LOCAL, f"preflight_{expected['run_id']}.json")
    if os.path.exists(out): os.remove(out)
    a = ["--effective-config", ef, "--phase", expected["fase"], "--profile", expected["perfil"], "--model", expected["modelo"], "--proxy-port", str(expected["proxy_port"]), "--max-inference", str(expected["max_inference"]),
         "--deadline-s", str(expected["deadline_s"]), "--config-sha256", expected["config_sha256"], "--run-id", expected["run_id"], "--endpoint", expected["endpoint"], "--out", out]
    cmd = [sys.executable, os.path.join(hp.ADAPTERS, "hermes_preflight_v2.py")] + a; t0 = time.time()
    try: rc = runner(cmd, 120) if runner else subprocess.run(cmd, capture_output=True, timeout=120).returncode
    except Exception as e: return {"_error": "subproceso del preflight fallido: " + type(e).__name__}
    if rc not in (0, 1): return {"_error": f"subproceso del preflight con codigo de salida {rc}"}
    if not os.path.exists(out): return {"_error": "el subproceso no genero el informe de esta ejecucion"}
    try: rep = json.load(open(out, encoding="utf-8"))
    except Exception as e: return {"_error": "informe ilegible: " + type(e).__name__}
    if not isinstance(rep.get("generado_epoch"), (int, float)) or rep["generado_epoch"] < t0 - 1: return {"_error": "informe anterior al lanzamiento de esta comprobacion"}
    return rep
def evaluate(phase, now=None, runner=None, run_id=None):
    try: b = build(phase, run_id)
    except Exception as e:      # base duplicada/ilegible, etc.: denegar con motivo, nunca propagar una excepcion al lanzador
        t = cc.TIEMPOS[phase]; return False, ["la config candidata no se pudo componer: " + type(e).__name__ + " " + str(e)[:100]], None, {"expected": {"config_sha256": "(no compuesta)", "max_inference": t["max_inference"], "deadline_s": t["proxy_deadline_s"]}, "errors": [str(e)], "text": ""}
    if b["errors"]: return False, ["config efectiva invalida: " + "; ".join(b["errors"])], None, b
    rep = run_preflight(b["expected"], runner); ok, why = la.authorize_stage_a(rep, b["expected"], la.load_waivers(WAIVERS), now=now)
    return ok, why, rep, b
if __name__ == "__main__":
    ph = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in cc.TIEMPOS else "compat"; ok, why, rep, b = evaluate(ph)
    print(f"FASE {ph}: {'PERMITIDO' if ok else 'DENEGADO'} | config sha256 {b['expected']['config_sha256'][:16]} | presupuesto {b['expected']['max_inference']} inferencias / {b['expected']['deadline_s']} s")
    for w in why: print("  -", w)
    sys.exit(0 if ok else 2)
