"""B08 - Salida estructurada REAL. 6 tareas sinteticas (5 registros, reglas de clasificacion) x 4 condiciones, mismo modelo/ctx/datos/prompt:
 A Ollama directo, instruccion JSON (think=false)   B Ollama directo, format=JSON Schema (nativo)
 C Hermes-LITE, instruccion JSON (reasoning none)   D Hermes-LITE con response_format json_schema via custom_providers.extra_body (reasoning none)
Canario: el esquema (B y D) exige un campo 'verificado' (boolean) que el prompt NO menciona; si aparece, el proveedor recibio y aplico el esquema.
Config del sandbox: respaldo y restauracion verificada. Reanudable (raw8/)."""
import ctypes, json, os, random, shutil, subprocess, sys, time, uuid, urllib.request
sys.path.insert(0, r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\adapters")
import cindy_hermes as ch, memguard as mg, b07_pilot001 as b7
HERM = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES"; P = HERM + r"\pilots"; PORT = 11500; MODEL = "qwen3.5:9b"; os.makedirs(P + r"\raw8", exist_ok=True)
if ctypes.windll.shell32.IsUserAnAdmin(): sys.exit("BLOCKED admin")
SCHEMA = {"type": "object", "properties": {"resultados": {"type": "array", "minItems": 5, "maxItems": 5, "items": {"type": "object", "properties": {"id": {"type": "string"}, "clasificacion": {"type": "string", "enum": ["ALTO", "MEDIO", "BAJO", "REVISAR"]}, "justificacion": {"type": "string"}}, "required": ["id", "clasificacion", "justificacion"], "additionalProperties": False}}, "verificado": {"type": "boolean"}}, "required": ["resultados", "verificado"], "additionalProperties": False}
cfg = ch.HERMES_HOME + r"\config.yaml"; bak = cfg + ".bak_B08real"; orig = open(cfg, encoding="utf-8-sig").read()
import re
def cfg_text(con_schema):
    t = re.sub(r"(?m)^agent:\s*$", "agent:\n  reasoning_effort: none", orig, count=1) if re.search(r"(?m)^agent:\s*$", orig) else orig + "\nagent:\n  reasoning_effort: none\n"
    if con_schema: t += "\ncustom_providers:\n  - name: ollama-b08\n    base_url: http://127.0.0.1:%d/v1\n    model: %s\n    extra_body:\n      response_format:\n        type: json_schema\n        json_schema:\n          name: clasificacion\n          strict: true\n          schema: %s\n" % (PORT, MODEL, json.dumps(SCHEMA))
    return t
def validar(txt, exp, canario):
    r = {"json_sintactico": False, "esquema_ok": False, "ids_exactos": False, "aciertos": 0, "duplicados": 0, "campos_inesperados": False, "canario_presente": False}
    try: o = json.loads(txt)
    except Exception:
        m = re.search(r"\{.*\}", txt or "", re.S)
        try: o = json.loads(m.group(0)) if m else None
        except Exception: o = None
    if not isinstance(o, dict): return r
    r["json_sintactico"] = True; items = o.get("resultados"); r["canario_presente"] = "verificado" in o
    r["campos_inesperados"] = bool(set(o) - {"resultados", "verificado"}) or (isinstance(items, list) and any(isinstance(x, dict) and set(x) - {"id", "clasificacion", "justificacion"} for x in items))
    if isinstance(items, list) and all(isinstance(x, dict) for x in items):
        ids = [x.get("id") for x in items]; r["duplicados"] = len(ids) - len(set(ids)); got = {x.get("id"): x.get("clasificacion") for x in items}
        r["ids_exactos"] = set(got) == set(exp) and len(items) == 5; r["aciertos"] = sum(1 for i, c in exp.items() if got.get(i) == c)
        r["esquema_ok"] = r["ids_exactos"] and all(x.get("clasificacion") in ("ALTO", "MEDIO", "BAJO", "REVISAR") and isinstance(x.get("justificacion"), str) for x in items) and (not canario or isinstance(o.get("verificado"), bool))
    return r
def ollama_stream(obj, fmt):
    body = {"model": MODEL, "stream": True, "think": False, "messages": [{"role": "user", "content": obj}], "options": {"temperature": 0.2}}
    if fmt: body["format"] = SCHEMA
    t0 = time.perf_counter(); ttft = None; txt = ""; last = {}
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}), timeout=600) as r:
        for line in r:
            j = json.loads(line); c = j.get("message", {}).get("content", "")
            if c and ttft is None: ttft = time.perf_counter() - t0
            txt += c
            if j.get("done"): last = j
    ns = lambda k: round(last.get(k, 0) / 1e9, 2)
    return txt, {"total_s": round(time.perf_counter() - t0, 1), "ttft_s": round(ttft or 0, 2), "carga_s": ns("load_duration"), "prefill_s": ns("prompt_eval_duration"), "gen_s": ns("eval_duration"), "tok_in": last.get("prompt_eval_count"), "tok_out": last.get("eval_count")}
def hermes(ad, obj, tid):
    task = {"task_id": tid, "project_id": "SYNTHETIC", "objective": obj, "input_files": [], "allowed_paths": [ch.ALLOWED_ROOTS[0]], "allowed_tools": [], "data_classification": "PUBLIC", "model": MODEL, "timeout": 420,
            "expected_output": {"required": {"resultados": "array"}}, "evidence_required": []}
    t0 = time.perf_counter(); r = ad.run(task); d = round(time.perf_counter() - t0, 1); f = r.get("findings"); tk = r["evidence"].get("tokens") or {}
    return (json.dumps(f, ensure_ascii=False) if f else ""), {"total_s": d, "status": r["status"], "tok_in": tk.get("input"), "tok_out": tk.get("output"), "herramientas_ejecutadas": r["tools_executed"], "modelo": r["evidence"].get("model_reported")}
def main():
    N = 6; rnd = random.Random(2026122701); tasks = [b7.make_task(rnd) for _ in range(N)]
    env = {"SystemRoot": os.environ["SystemRoot"], "PATH": os.environ["SystemRoot"] + r"\System32", "LOCALAPPDATA": os.environ["LOCALAPPDATA"], "USERPROFILE": os.environ["USERPROFILE"], "OLLAMA_HOST": f"127.0.0.1:{PORT}", "OLLAMA_MODELS": r"E:\Ollama_Models",
           "OLLAMA_VULKAN": "true", "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0", "OLLAMA_CONTEXT_LENGTH": "65536"}
    if mg.read_windows()[0] < 8: sys.exit("BLOCKED RAM")
    shutil.copy(cfg, bak); srv = subprocess.Popen([r"C:\Users\LEON6\AppData\Local\Programs\Ollama\ollama.exe", "serve"], env=env, stdout=open(P + r"\raw8\ollama_server.log", "wb"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    ad = ch.Adapter(base_url=f"http://127.0.0.1:{PORT}/v1"); guard = mg.MemGuard(on_cancel=ad.cancel.set, interval=0.3, log_path=P + r"\raw8\memguard.json")
    try:
        for _ in range(40):
            time.sleep(1)
            try: urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=2); break
            except Exception: pass
        guard.start()
        for fase, conds in ((1, ("A", "B", "C")), (2, ("D",))):
            open(cfg, "w", encoding="utf-8").write(cfg_text(fase == 2))
            for k, (obj, exp) in enumerate(tasks):
                for c in conds:
                    out = P + rf"\raw8\{c}_{k}.json"
                    if os.path.exists(out): continue
                    if not guard.allow_new_step(): print("guardian"); return
                    intentos = []
                    for it in range(2):
                        o2 = obj if it == 0 else obj + " AVISO: tu respuesta anterior no fue JSON valido; devuelve solo el JSON."
                        try: txt, m = ollama_stream(o2, c == "B") if c in "AB" else hermes(ad, o2, f"B08{c}{k}_{it}_{uuid.uuid4().hex[:4]}"); err = None
                        except Exception as e: txt, m, err = "", {}, repr(e)[:80]
                        v = validar(txt, exp, c in "BD"); intentos.append({"intento": it + 1, "error": err, "metricas": m, "validacion": v, "crudo": txt[:3000]})
                        if v["json_sintactico"] or (m.get("status") not in (None, "OK", "BAD_JSON")) or err: break
                    json.dump({"cond": c, "tarea": k, "intentos": intentos}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                    v = intentos[0]["validacion"]; print(c, k, intentos[0]["metricas"].get("total_s"), "json", v["json_sintactico"], "esq", v["esquema_ok"], "ac", v["aciertos"], "canario", v["canario_presente"], "reint", len(intentos) - 1, flush=True)
    finally:
        guard.stop(); shutil.copy(bak, cfg); print("config restaurada identica:", open(cfg, encoding="utf-8-sig").read() == orig)
        try: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/generate", data=json.dumps({"model": MODEL, "keep_alive": 0}).encode(), headers={"Content-Type": "application/json"}), timeout=20).read()
        except Exception: pass
        srv.terminate()
        try: srv.wait(10)
        except Exception: subprocess.run(["taskkill", "/PID", str(srv.pid), "/T", "/F"], capture_output=True)
main()
