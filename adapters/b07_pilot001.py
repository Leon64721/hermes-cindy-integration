"""B07 - HERMES-PILOT-001: Cindy -> adaptador -> Hermes REAL -> Ollama local (qwen3.5:9b) -> JSON -> validacion independiente en Python.
Servidor Ollama TEMPORAL 127.0.0.1:11500 con FA + KV q8_0 + contexto 65536 (el servidor principal 11434 no se toca). Perfil HERMES-LITE (-t clarify, 0 herramientas).
Datos sinteticos, sin archivos, sin proveedores externos, sin memoria persistente. Uso: python b07_pilot001.py [N_ejecuciones]"""
import ctypes, json, os, random, re, secrets, subprocess, sys, threading, time, uuid, http.client, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
import cindy_hermes as ch, memguard as mg
HERM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); PORT = 11500; MODEL = "qwen3.5:9b"; GIB = 1024 ** 3
if ctypes.windll.shell32.IsUserAnAdmin(): print("BLOCKED admin"); sys.exit(2)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 1

def make_task(rnd):
    recs = []; used = set()
    while len(recs) < 5:
        i = f"R{rnd.randint(100, 999)}"
        if i in used: continue
        used.add(i); recs.append({"id": i, "importe": rnd.choice([rnd.randint(5, 99), rnd.randint(100, 999), rnd.randint(1000, 5000)]), "pais": rnd.choice(["ES", "MX", "CL", "XR", "QZ", "PE"])})
    def cls(r):
        if r["pais"] in ("XR", "QZ"): return "REVISAR"
        return "ALTO" if r["importe"] >= 1000 else ("MEDIO" if r["importe"] >= 100 else "BAJO")
    exp = {r["id"]: cls(r) for r in recs}
    obj = ("Clasifica cada registro con estas reglas, aplicadas en este orden: 1) si pais es XR o QZ -> REVISAR; 2) si no, importe >= 1000 -> ALTO; "
           "3) si no, importe >= 100 -> MEDIO; 4) en otro caso -> BAJO. Registros (JSON): " + json.dumps(recs) +
           ' Devuelve SOLO un objeto JSON {"resultados":[{"id":"...","clasificacion":"...","justificacion":"..."}]} con una entrada por registro y justificacion breve.')
    return obj, exp

def gpu():
    ps = "Get-Counter '\\GPU Adapter Memory(*)\\Dedicated Usage','\\GPU Adapter Memory(*)\\Shared Usage' | %{ $_.CounterSamples } | ?{ $_.InstanceName -match 'phys_0' } | %{ \"$($_.Path.Split('\\')[-1])=$([math]::Round($_.CookedValue/1GB,3))\" }"
    try:
        o = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=30, encoding="mbcs", errors="replace").stdout.split()
        return {x.split("=")[0]: float(x.split("=")[1].replace(",", ".")) for x in o if "=" in x}
    except Exception as e: return {"error": repr(e)[:60]}

def main():
    pid = "HERMES-PILOT-001"; res = {"id": pid, "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "perfil": "HERMES-LITE (-t clarify)", "modelo_solicitado": MODEL,
        "proveedor": f"Ollama local 127.0.0.1:{PORT} (temporal; FA=1, KV=q8_0, ctx=65536, parallel=1)", "ejecuciones": [], "status": "FAIL"}
    a0 = mg.read_windows()[0]
    if a0 < 8.0: res["status"] = "BLOCKED"; res["reason"] = f"RAM {a0:.1f} GiB < 8"; json.dump(res, open(HERM + r"\reports\B07_resultado.json", "w"), indent=1); print(res["reason"]); return 2
    env = {"SystemRoot": os.environ["SystemRoot"], "PATH": os.environ["SystemRoot"] + r"\System32", "LOCALAPPDATA": os.environ["LOCALAPPDATA"], "USERPROFILE": os.environ["USERPROFILE"],
           "OLLAMA_HOST": f"127.0.0.1:{PORT}", "OLLAMA_MODELS": r"E:\Ollama_Models", "OLLAMA_VULKAN": "true", "OLLAMA_DEBUG": "INFO", "OLLAMA_NUM_PARALLEL": "1",
           "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0", "OLLAMA_CONTEXT_LENGTH": "65536"}
    slog = HERM + r"\reports\B07_ollama_server.log"; errf = open(slog, "wb")
    srv = subprocess.Popen([os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe"), "serve"], env=env, stdout=errf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    ad = ch.Adapter(base_url=f"http://127.0.0.1:{PORT}/v1")
    guard = mg.MemGuard(on_cancel=ad.cancel.set, interval=0.3, log_path=HERM + r"\reports\B07_memguard.json")
    try:
        for _ in range(40):
            time.sleep(1)
            try: urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=2); break
            except Exception: pass
        guard.start(); res["gpu_antes"] = gpu(); rnd = random.Random(secrets.randbits(64))
        for k in range(N):
            if not guard.allow_new_step(): res["ejecuciones"].append({"n": k + 1, "omitida": "guardian"}); break
            obj, exp = make_task(rnd); tid = f"PILOT001_{time.strftime('%H%M%S')}_{uuid.uuid4().hex[:6]}"
            task = {"task_id": tid, "project_id": "SYNTHETIC", "objective": obj, "input_files": [], "allowed_paths": [ch.ALLOWED_ROOTS[0]], "allowed_tools": [],
                    "data_classification": "PUBLIC", "model": MODEL, "timeout": 420, "expected_output": {"required": {"resultados": "array"}}, "evidence_required": []}
            t0 = time.time(); r = ad.run(task); dur = time.time() - t0
            ev = {"n": k + 1, "task_id": tid, "status_adaptador": r["status"], "duracion_s": round(dur, 1), "errores": r["errors"], "modelo_reportado_hermes": r["evidence"].get("model_reported"),
                  "proveedor_usado": r["provider_used"], "tokens": r["evidence"].get("tokens"), "eventos": r["evidence"].get("events"), "herramientas_ejecutadas": r["tools_executed"], "ram_disp_gib": round(mg.read_windows()[0], 2)}
            f = r.get("findings") or {}; items = f.get("resultados") if isinstance(f, dict) else None
            if isinstance(items, list):
                got = {x.get("id"): x.get("clasificacion") for x in items if isinstance(x, dict)}
                ev["validacion"] = {"ids_exactos": set(got) == set(exp), "aciertos": sum(1 for i, c in exp.items() if got.get(i) == c), "total": len(exp), "con_justificacion": sum(1 for x in items if isinstance(x, dict) and str(x.get("justificacion", "")).strip()),
                                    "errores": {i: {"esperado": c, "obtenido": got.get(i)} for i, c in exp.items() if got.get(i) != c}}
            ev["resultado"] = "PASS" if (r["status"] == "OK" and ev.get("validacion", {}).get("aciertos") == 5 and ev["validacion"]["ids_exactos"]) else "FAIL"
            ev["esperado_oculto_hash"] = None
            try:
                ps = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/ps", timeout=5)).get("models", [])
                ev["ollama_ps"] = [{"name": m["name"], "size_gib": round(m["size"] / GIB, 2), "vram_gib": round(m["size_vram"] / GIB, 2), "contexto": m.get("context_length")} for m in ps]
            except Exception as e: ev["ollama_ps"] = repr(e)[:60]
            res["ejecuciones"].append(ev); print(json.dumps({k2: ev.get(k2) for k2 in ("n", "status_adaptador", "duracion_s", "tokens", "validacion", "resultado", "errores")}, ensure_ascii=False), flush=True)
            if guard.state == mg.CANCEL: break
        res["gpu_con_modelo"] = gpu()
    finally:
        res["guardian"] = guard.stop()
        try: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/generate", data=json.dumps({"model": MODEL, "keep_alive": 0}).encode(), headers={"Content-Type": "application/json"}), timeout=20).read()
        except Exception: pass
        time.sleep(2); subprocess.run(["taskkill", "/T", "/F", "/PID", str(srv.pid)], capture_output=True); errf.close()
        txt = open(slog, "r", encoding="utf-8", errors="replace").read()
        res["ollama_recibio_solicitudes_chat"] = len(re.findall(r"POST\s+\"/v1/chat/completions\"", txt)); res["ollama_solicitudes_recibidas_total"] = len(re.findall(r"\[GIN\]", txt))
        res["ollama_tokens_log"] = [l.strip()[:200] for l in txt.splitlines() if "GIN" in l and "chat/completions" in l][:10]
    ok = [e for e in res["ejecuciones"] if "omitida" not in e]
    res["status"] = "PASS" if ok and all(e["resultado"] == "PASS" for e in ok) else "FAIL"
    json.dump(res, open(HERM + r"\reports\B07_resultado.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("B07", res["status"]); return 0 if res["status"] == "PASS" else 1

if __name__ == "__main__": sys.exit(main())
