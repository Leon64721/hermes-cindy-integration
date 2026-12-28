"""Mision REAL de control funcional Python+Ollama directo (autorizada 2026-12-27, NO es HMA-09 definitivo ni usa Hermes).
qwen3.5:9b en el Ollama local principal (11434), caso SINTETICO de desarrollo, max 4 inferencias, max 10 min, guardian de memoria activo."""
import json, os, sys, time, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "adapters"))
import hma09_control as c9, mission_controller as mc, memguard
OUT = os.path.join(H, "results"); os.makedirs(OUT, exist_ok=True); TS = time.strftime("%Y%m%d_%H%M%S")
MP = os.path.join(OUT, f"HMA09C_mision_{TS}.json"); RP = os.path.join(OUT, f"HMA09C_real_{TS}.json")
CASE = c9.make_case(120, 80.0, 108.0, 41.0)   # caso de DESARROLLO distinto de HMA-08A/B; verdad independiente: 35 % (afirmado 41 %)
assert CASE["_truth"] == 35.0
def ps(): 
    try: return json.load(urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=5))
    except Exception as e: return {"error": repr(e)[:80]}
pre = ps(); assert not pre.get("models"), f"hay un modelo cargado: no se arranca ({[m['name'] for m in pre['models']]})"
ram0 = memguard.read_windows()[0]; assert ram0 >= 10.0, f"RAM libre {ram0:.1f} GiB < 10"
cancel = os.path.join(OUT, f"HMA09C_cancel_{TS}"); g = memguard.MemGuard(on_cancel=lambda: open(cancel, "w").write("ram"), interval=0.3, log_path=None).start()
real = c9.ollama_chat("qwen3.5:9b", "http://127.0.0.1:11434", num_ctx=4096, timeout=150); calls = []
def chat(msgs):
    t0 = time.time(); text, u = real(msgs); u = dict(u, s=round(time.time() - t0, 2)); calls.append(u); return text, u
t0 = time.time(); m, log = c9.run_control(MP, CASE, chat, mission_id="HMA09C-REAL", max_inf=4, max_s=600, resources=lambda: memguard.read_windows()[0], cancel_file=cancel)
dur = round(time.time() - t0, 1); post = ps()
try:   # descargar nuestro modelo para no dejarlo residente
    body = json.dumps({"model": "qwen3.5:9b", "keep_alive": 0, "messages": [], "stream": False}).encode(); urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/chat", body, {"Content-Type": "application/json"}), timeout=30).read()
except Exception as e: pass
rep = g.stop(); time.sleep(1.5); after = ps()
res = {"id": "HMA09C-REAL", "fecha": TS, "alcance": "control funcional preliminar Python+Ollama; NO HMA-09 definitivo; NO Hermes", "modelo": "qwen3.5:9b", "caso": "sintetico de desarrollo (no HMA-08B)", "estado": m["status"], "duracion_s": dur,
       "inferencias": m["used_inferences"], "tareas": [{k: t[k] for k in ("id", "state", "attempts", "error", "history")} for t in m["tasks"]], "llamadas": log, "tokens_y_tiempos": calls,
       "ram": rep, "modelo_residente_antes": [x["name"] for x in pre.get("models", [])], "modelo_residente_tras_descarga": [x["name"] for x in after.get("models", [])], "tamano_ps_durante": [(x["name"], x.get("size"), x.get("size_vram")) for x in post.get("models", [])],
       "resultados_validados": {t["id"]: t["result"] for t in m["tasks"]}, "verdad_independiente_pct": CASE["_truth"]}
json.dump(res, open(RP, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps({k: res[k] for k in ("estado", "duracion_s", "inferencias", "modelo_residente_tras_descarga")}, ensure_ascii=False)); print("tareas", [(t["id"], t["state"], t["attempts"]) for t in res["tareas"]]); print("ram min", rep.get("minimo_observado_gib"), "ini", rep.get("ram_inicial_gib")); print("llamadas", calls); print("informe", RP)
