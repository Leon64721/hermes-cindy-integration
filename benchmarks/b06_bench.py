"""B06 - Benchmark controlado de qwen3.5:9b en un servidor Ollama TEMPORAL (127.0.0.1:11500), una solicitud a la vez.
Uso: python b06_bench.py <etiqueta> <num_ctx> [--fa] [--kv q8_0] [--reps 2] [--think]
Datos sinteticos. Guardian de memoria independiente (adapters/memguard.py): WARN<6, HOLD<5, CANCEL<4 GiB; muestreo 0,3 s.
No toca el servidor principal (11434) ni variables globales. Solo termina el proceso de servidor que lanza este script."""
import ctypes, http.client, json, os, random, secrets, subprocess, sys, threading, time
sys.path.insert(0, r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\adapters")
import memguard as mg

HERM = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES"; PORT = 11500; MODEL = "qwen3.5:9b"
if ctypes.windll.shell32.IsUserAnAdmin(): print("BLOCKED admin"); sys.exit(2)
a = sys.argv[1:]; label, num_ctx = a[0], int(a[1]); FA = "--fa" in a; THINK = "--think" in a
KV = a[a.index("--kv") + 1] if "--kv" in a else None; REPS = int(a[a.index("--reps") + 1]) if "--reps" in a else 2
GIB = 1024 ** 3

def gpu_counters():
    ps = "Get-Counter '\\GPU Adapter Memory(*)\\Dedicated Usage','\\GPU Adapter Memory(*)\\Shared Usage' | %{ $_.CounterSamples } | ?{ $_.InstanceName -match 'phys_0' } | %{ \"$($_.Path.Split('\\')[-1])=$([math]::Round($_.CookedValue/1GB,3))\" }"
    try:
        o = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=30, encoding="mbcs", errors="replace").stdout.split()
        return {x.split("=")[0]: float(x.split("=")[1].replace(",", ".")) for x in o if "=" in x}
    except Exception as e: return {"error": repr(e)[:80]}

def make_task(rnd):
    blocked = ["XR", "QZ"]; recs = []
    for i in range(5):
        recs.append({"id": f"R{rnd.randint(100,999)}", "importe": rnd.choice([rnd.randint(5, 99), rnd.randint(100, 999), rnd.randint(1000, 5000)]), "pais": rnd.choice(["ES", "MX", "CL", "XR", "QZ", "PE"])})
    ids = set()
    for r in recs:
        while r["id"] in ids: r["id"] = f"R{rnd.randint(100,999)}"
        ids.add(r["id"])
    def cls(r):
        if r["pais"] in blocked: return "REVISAR"
        return "ALTO" if r["importe"] >= 1000 else ("MEDIO" if r["importe"] >= 100 else "BAJO")
    expected = {r["id"]: cls(r) for r in recs}
    prompt = ("Clasifica cada registro con estas reglas, en este orden: 1) si pais es XR o QZ -> REVISAR; 2) si no, importe >= 1000 -> ALTO; "
              "3) si no, importe >= 100 -> MEDIO; 4) en otro caso BAJO.\nRegistros:\n" + "\n".join(json.dumps(r) for r in recs) +
              '\nDevuelve SOLO un objeto JSON {"resultados":[{"id":"...","clasificacion":"...","justificacion":"..."}]} con una entrada por registro.')
    return prompt, expected

def score(text, expected):
    try:
        i, j = text.find("{"), text.rfind("}"); obj = json.loads(text[i:j + 1]); items = obj["resultados"]
        got = {x["id"]: x["clasificacion"] for x in items}
        return {"json_valido": True, "aciertos": sum(1 for k, v in expected.items() if got.get(k) == v), "total": len(expected), "ids_ok": set(got) == set(expected)}
    except Exception as e: return {"json_valido": False, "aciertos": 0, "total": len(expected), "error": repr(e)[:80]}

def main():
    env = {"SystemRoot": os.environ["SystemRoot"], "PATH": os.environ["SystemRoot"] + r"\System32", "LOCALAPPDATA": os.environ["LOCALAPPDATA"], "USERPROFILE": os.environ["USERPROFILE"],
           "OLLAMA_HOST": f"127.0.0.1:{PORT}", "OLLAMA_MODELS": r"E:\Ollama_Models", "OLLAMA_VULKAN": "true", "OLLAMA_DEBUG": "INFO",
           "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1"}
    if FA: env["OLLAMA_FLASH_ATTENTION"] = "1"
    if KV: env["OLLAMA_KV_CACHE_TYPE"] = KV
    rec = {"id": "B06", "etiqueta": label, "modelo": MODEL, "num_ctx": num_ctx, "flash_attention": FA, "kv_cache": KV or "f16(defecto)", "num_parallel": 1, "think": THINK,
           "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "status": "FAIL", "repeticiones": []}
    out = HERM + rf"\benchmarks\b06_{label}.json"; slog = HERM + rf"\benchmarks\b06_{label}_server.log"
    a0 = mg.read_windows()[0]; rec["ram_inicial_gib"] = round(a0, 2)
    if a0 < 7.0: rec["status"] = "BLOCKED"; rec["reason"] = f"RAM disponible {a0:.1f} GiB < 7 para cargar 6,1 GiB de pesos"; json.dump(rec, open(out, "w"), indent=1); print(rec["reason"]); return 2
    try: ps = json.load(__import__("urllib.request").request.urlopen("http://127.0.0.1:11434/api/ps", timeout=5)).get("models", [])
    except Exception: ps = []
    if ps: rec["status"] = "BLOCKED"; rec["reason"] = "hay un modelo cargado en el servidor principal: " + ",".join(m["name"] for m in ps); json.dump(rec, open(out, "w"), indent=1); print(rec["reason"]); return 2
    errf = open(slog, "wb"); srv = subprocess.Popen([r"C:\Users\LEON6\AppData\Local\Programs\Ollama\ollama.exe", "serve"], env=env, stdout=errf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    conn = {"c": None}
    def cancel():
        try: conn["c"].close()
        except Exception: pass
    guard = mg.MemGuard(on_cancel=cancel, interval=0.3, log_path=HERM + rf"\benchmarks\b06_{label}_memguard.json")
    try:
        for _ in range(40):
            time.sleep(1)
            try: http.client.HTTPConnection("127.0.0.1", PORT, timeout=2).request("GET", "/api/version"); break
            except Exception: pass
        rec["gpu_antes"] = gpu_counters(); guard.start(); rnd = random.Random(secrets.randbits(64))
        for rep in range(REPS):
            if not guard.allow_new_step(): rec["repeticiones"].append({"rep": rep, "omitida": "guardian: memoria baja"}); break
            prompt, expected = make_task(rnd) if rep == 0 else (prompt, expected)   # 2a repeticion: MISMO prompt para observar la cache
            body = {"model": MODEL, "stream": True, "think": THINK, "keep_alive": "5m", "messages": [{"role": "user", "content": prompt}],
                    "options": {"num_ctx": num_ctx, "temperature": 0, "seed": 1, "num_predict": 600}}
            t0 = time.time(); item = {"rep": rep, "mismo_prompt_que_anterior": rep > 0}; text = ""; first = None; last = {}
            try:
                c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=1800); conn["c"] = c
                c.request("POST", "/api/chat", json.dumps(body), {"Content-Type": "application/json"}); r = c.getresponse()
                for line in r:
                    if not line.strip(): continue
                    d = json.loads(line); m = d.get("message", {})
                    if first is None and (m.get("content") or m.get("thinking")): first = time.time() - t0
                    text += m.get("content", "");
                    if d.get("done"): last = d
                c.close()
            except Exception as e: item["error"] = repr(e)[:160]
            item["tiempo_total_s"] = round(time.time() - t0, 2); item["ttft_s"] = round(first, 2) if first else None
            for k in ("load_duration", "prompt_eval_duration", "eval_duration", "total_duration"): item[k + "_s"] = round(last.get(k, 0) / 1e9, 2)
            item["tokens_entrada"] = last.get("prompt_eval_count"); item["tokens_salida"] = last.get("eval_count")
            if last.get("prompt_eval_duration") and last.get("prompt_eval_count"): item["prefill_tok_s"] = round(last["prompt_eval_count"] / (last["prompt_eval_duration"] / 1e9), 1)
            if last.get("eval_duration") and last.get("eval_count"): item["gen_tok_s"] = round(last["eval_count"] / (last["eval_duration"] / 1e9), 2)
            item["calidad"] = score(text, expected); item["respuesta_inicio"] = text[:160]
            try:
                pj = json.load(__import__("urllib.request").request.urlopen(f"http://127.0.0.1:{PORT}/api/ps", timeout=5))
                for m in pj.get("models", []):
                    if m["name"] == MODEL: item["modelo_ps"] = {"size_gib": round(m["size"] / GIB, 2), "size_vram_gib": round(m["size_vram"] / GIB, 2), "contexto": m.get("context_length"),
                                                                "fraccion_gpu": round(m["size_vram"] / m["size"], 3) if m["size"] else None}
            except Exception as e: item["ps_error"] = repr(e)[:80]
            item["ram_disponible_gib"] = round(mg.read_windows()[0], 2); item["gpu_tras_respuesta"] = gpu_counters()
            rec["repeticiones"].append(item); print(json.dumps({k: item.get(k) for k in ("rep", "ttft_s", "tiempo_total_s", "tokens_entrada", "tokens_salida", "prefill_tok_s", "gen_tok_s", "calidad", "modelo_ps")}, ensure_ascii=False), flush=True)
            if guard.state == mg.CANCEL: break
        rec["status"] = "ABORTADO_POR_GUARDIAN" if guard.t_cancel else ("PASS" if all(("error" not in r and r.get("calidad", {}).get("json_valido")) for r in rec["repeticiones"] if "omitida" not in r) and rec["repeticiones"] else "FAIL")
    finally:
        rec["guardian"] = guard.stop()
        try: urlr = __import__("urllib.request").request; urlr.urlopen(urlr.Request(f"http://127.0.0.1:{PORT}/api/generate", data=json.dumps({"model": MODEL, "keep_alive": 0}).encode(), headers={"Content-Type": "application/json"}), timeout=20).read()
        except Exception: pass
        time.sleep(3); rec["gpu_tras_descarga"] = gpu_counters(); rec["ram_tras_descarga_gib"] = round(mg.read_windows()[0], 2)
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(srv.pid)], capture_output=True); errf.close()
        try: txt = open(slog, "r", encoding="utf-8", errors="replace").read()
        except Exception: txt = ""
        keep = [l for l in txt.splitlines() if any(k in l.lower() for k in ("offload", "layers", "kv cache", "kv_cache", "flash", "total memory", "model weights", "graph", "compute graph", "context"))]
        rec["servidor_log_relevante"] = keep[:40]
    json.dump(rec, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("B06", label, rec["status"]); return 0 if rec["status"] == "PASS" else 1

if __name__ == "__main__": sys.exit(main())
