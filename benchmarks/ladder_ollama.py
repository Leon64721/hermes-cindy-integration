"""Escalera de contexto DIRECTA en Ollama (diagnostico de Ollama, NO validacion de Hermes).
Datos 100 % sinteticos. Solo loopback. Un modelo y una solicitud a la vez.
Guardian de memoria: no inicia si RAM disponible < MIN_START_GIB; aborta si < ABORT_GIB 3 muestras seguidas.
Uso: python -I ladder_ollama.py MODELO NUM_CTX [POSICIONES] [OUT_JSON]
"""
import ctypes, http.client, json, os, secrets, sys, threading, time, random

HOST, PORT = "127.0.0.1", int(os.environ.get("BENCH_PORT", "11434"))
FILL = float(os.environ.get("BENCH_FILL", "0.8"))   # fraccion del contexto a ocupar
MIN_START_GIB, ABORT_GIB = 5.0, 3.0
GIB = 1024 ** 3

class MEMSTAT(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]

def avail_gib():
    m = MEMSTAT(); m.dwLength = ctypes.sizeof(MEMSTAT)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / GIB, (m.ullTotalPageFile - m.ullAvailPageFile) / GIB

def http_json(method, path, body=None, timeout=1800):
    c = http.client.HTTPConnection(HOST, PORT, timeout=timeout)
    c.request(method, path, json.dumps(body) if body is not None else None, {"Content-Type": "application/json"})
    r = c.getresponse(); data = r.read(); c.close()
    return r.status, json.loads(data)

WORDS = "alfa bravo cobre delta eco foxtrot golf hotel india julio kilo lima mike nov oscar papa quebec romeo sierra tango uniforme victor whisky xray yanqui zulu".split()

def filler(n_chars, rnd):
    out, size = [], 0
    while size < n_chars:
        s = " ".join(rnd.choice(WORDS) for _ in range(12)) + f" {rnd.randint(1000,9999)}.\n"
        out.append(s); size += len(s)
    return "".join(out)

def build_prompt(target_chars, pos_frac, label, secret, rnd):
    needle = f"REGISTRO {label}: el codigo de acceso sintetico es {secret}.\n"
    body = filler(target_chars, rnd)
    cut = int(len(body) * pos_frac)
    cut = body.rfind("\n", 0, cut) + 1 if cut > 0 else 0
    doc = body[:cut] + needle + body[cut:]
    q = (f"\n\nPregunta: segun el documento, cual es el codigo de acceso sintetico del REGISTRO {label}? "
         'Responde SOLO con JSON valido: {"codigo": "<valor>"}')
    return doc + q

def run(model, num_ctx, positions, out_path):
    a0, c0 = avail_gib()
    rec = {"model": model, "num_ctx": num_ctx, "start_avail_gib": round(a0, 2), "results": [], "status": "OK"}
    st, ps = http_json("GET", "/api/ps"); rec["loaded_before"] = [m["name"] for m in ps.get("models", [])]
    if rec["loaded_before"] and rec["loaded_before"] != [model]:
        rec["status"] = "BLOCKED: otro modelo cargado"; return rec
    if a0 < MIN_START_GIB:
        rec["status"] = f"BLOCKED: RAM disponible {a0:.1f} GiB < {MIN_START_GIB}"; return rec
    st, show = http_json("POST", "/api/show", {"model": model})
    rec["digest_family"] = show.get("details", {})
    target_tokens = int((num_ctx - 600) * FILL)     # reserva para pregunta + respuesta; 80 % de ocupacion
    target_chars = int(target_tokens * 3.2)            # solo para construir; el conteo real viene de Ollama
    for label_pos in positions:
        rnd = random.Random(secrets.randbits(64))
        secret = secrets.token_hex(16)                 # 128 bits, no sale de este proceso salvo en el prompt
        label = secrets.token_hex(2).upper()
        prompt = build_prompt(target_chars, label_pos, label, secret, rnd)
        body = {"model": model, "prompt": prompt, "stream": False, "format": "json",
                "options": {"num_ctx": num_ctx, "temperature": 0, "seed": 1, "num_predict": 80}}
        min_av = [a0]; breach = [0]; stop = threading.Event(); conn_box = {}
        def mon():
            while not stop.is_set():
                a, _ = avail_gib(); min_av[0] = min(min_av[0], a)
                breach[0] = breach[0] + 1 if a < ABORT_GIB else 0
                if breach[0] >= 3:
                    rec["status"] = f"ABORTED: RAM disponible {a:.1f} GiB < {ABORT_GIB} (3 muestras)"
                    try: conn_box["c"].close()
                    except Exception: pass
                    return
                time.sleep(2)
        t = threading.Thread(target=mon, daemon=True); t.start()
        t0 = time.time(); item = {"position": label_pos}
        try:
            c = http.client.HTTPConnection(HOST, PORT, timeout=1800); conn_box["c"] = c
            c.request("POST", "/api/generate", json.dumps(body), {"Content-Type": "application/json"})
            r = c.getresponse(); resp = json.loads(r.read()); c.close()
            item["wall_s"] = round(time.time() - t0, 1)
            for k in ("load_duration", "prompt_eval_duration", "eval_duration", "total_duration"):
                item[k + "_s"] = round(resp.get(k, 0) / 1e9, 2)
            item["prompt_tokens"] = resp.get("prompt_eval_count"); item["output_tokens"] = resp.get("eval_count")
            item["truncated"] = (resp.get("prompt_eval_count") or 0) >= num_ctx - 5
            if resp.get("eval_duration"): item["gen_tok_s"] = round(resp["eval_count"] / (resp["eval_duration"] / 1e9), 2)
            if resp.get("prompt_eval_duration"): item["prompt_tok_s"] = round(resp["prompt_eval_count"] / (resp["prompt_eval_duration"] / 1e9), 1)
            raw = resp.get("response", "")
            try:
                got = json.loads(raw).get("codigo"); item["json_valid"] = True
            except Exception:
                got = None; item["json_valid"] = False
            item["exact_match"] = (got == secret)
            item["retrieved_len_ok"] = isinstance(got, str) and len(got) == 32
        except Exception as e:
            item["error"] = repr(e)[:200]
        finally:
            stop.set(); t.join(timeout=3)
        item["min_avail_ram_gib"] = round(min_av[0], 2)
        st, ps = http_json("GET", "/api/ps")
        for m in ps.get("models", []):
            if m["name"] == model:
                item["ps_size_gib"] = round(m["size"] / GIB, 2); item["ps_vram_gib"] = round(m["size_vram"] / GIB, 2)
                item["ps_context"] = m.get("context_length")
        item["commit_gib_after"] = round(avail_gib()[1], 1)
        rec["results"].append(item)
        print(json.dumps(item), flush=True)
        if rec["status"].startswith("ABORTED"): break
    http_json("POST", "/api/generate", {"model": model, "keep_alive": 0})   # descargar al terminar
    return rec

if __name__ == "__main__":
    model, num_ctx = sys.argv[1], int(sys.argv[2])
    pos = [float(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "0.0,0.25,0.5,0.75,1.0").split(",")]
    out = sys.argv[4] if len(sys.argv) > 4 else None
    rec = run(model, num_ctx, pos, out)
    rec["ended"] = time.strftime("%Y-%m-%d %H:%M:%S")
    if out:
        with open(out, "w", encoding="utf-8") as f: json.dump(rec, f, indent=2, ensure_ascii=False)
    print("ESTADO:", rec["status"])
