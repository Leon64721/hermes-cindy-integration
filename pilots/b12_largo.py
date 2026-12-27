"""Documentos largos sinteticos (escalones 2k/4k/8k/16k tokens efectivos, ctx 65536 configurado). Ollama directo (think=false, format JSON Schema), guardian activo.
Por escalon 2 documentos (con y sin contradiccion). Hechos de referencia al principio, mitad y final + 1 contradiccion interna. Mide exactitud por posicion, prefill, tiempo total, memoria."""
import ctypes, json, os, random, subprocess, sys, time, urllib.request
sys.path.insert(0, r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\adapters")
import memguard as mg
HERM = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES"; P = HERM + r"\pilots"; PORT = 11500; MODEL = "qwen3.5:9b"; GIB = 1024 ** 3; os.makedirs(P + r"\raw12", exist_ok=True)
if ctypes.windll.shell32.IsUserAnAdmin(): sys.exit("BLOCKED admin")
SCHEMA = {"type": "object", "properties": {"q_inicio": {"type": "number"}, "q_mitad": {"type": "number"}, "q_final": {"type": "number"}, "hay_contradiccion": {"type": "boolean"}, "evidencia_contradiccion": {"type": "string"}}, "required": ["q_inicio", "q_mitad", "q_final", "hay_contradiccion", "evidencia_contradiccion"], "additionalProperties": False}
TEMAS = ["muestreo de datos", "limpieza de series", "calendario de sesiones", "control de versiones del codigo", "registro de operaciones simuladas", "revision de costes", "pruebas de robustez", "documentacion de supuestos"]
def parrafo(r):
    t = r.choice(TEMAS); a, b = r.randint(2, 9), r.randint(10, 99)
    return (f"En la seccion de {t} se describio el procedimiento rutinario: se revisaron {b} muestras en {a} bloques y no se encontraron incidencias adicionales. "
            f"El responsable anoto que la revision del bloque {r.randint(1, 20)} coincidio con lo previsto y que el siguiente ciclo seguiria el mismo orden. "
            f"Tambien se menciono un valor auxiliar de {r.randint(100, 999) / 10:.1f} que no forma parte de los resultados principales.\n")
def doc(r, objetivo_chars, con_contra):
    cod = lambda: f"K-{r.randint(100, 999)}"; v = [round(r.uniform(0.11, 0.89), 2) for _ in range(3)]; c = [cod() for _ in range(3)]; total = r.randint(400, 900)
    ini = f"RESUMEN INICIAL. El experimento {c[0]} fijo el umbral de decision en {v[0]} antes de mirar los datos. El total de casos revisados fue {total}.\n"
    mid = f"NOTA DE LA SECCION CENTRAL. El experimento {c[1]} uso una ventana de {v[1]} unidades.\n"
    fin = f"CIERRE. El experimento {c[2]} termino con una tasa de acierto de {v[2]}.\n"
    contra = f"CONCLUSIONES. En total se revisaron {total + r.randint(35, 120)} casos.\n" if con_contra else f"CONCLUSIONES. En total se revisaron {total} casos.\n"
    n = max(3, objetivo_chars // 330); body = [parrafo(r) for _ in range(n)]; h = n // 2
    txt = ini + "".join(body[:h]) + mid + "".join(body[h:]) + fin + contra
    return txt, {"q_inicio": str(v[0]), "q_mitad": str(v[1]), "q_final": str(v[2]), "hay_contradiccion": con_contra, "total": total, "cods": c}
PREG = ("Lee el documento y responde SOLO con JSON: q_inicio = umbral de decision del primer experimento (numero); q_mitad = ventana de la nota de la seccion central (numero); q_final = tasa de acierto del experimento del cierre (numero); "
        "hay_contradiccion = true si el documento da DOS totales distintos de casos revisados, si no false; evidencia_contradiccion = cita breve de ambas frases si hay contradiccion, vacio si no.\n\nDOCUMENTO:\n")
def llamar(prompt):
    body = {"model": MODEL, "stream": True, "think": False, "format": SCHEMA, "messages": [{"role": "user", "content": prompt}], "options": {"temperature": 0.0}}; t0 = time.perf_counter(); ttft = None; txt = ""; last = {}
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}), timeout=900) as r:
        for line in r:
            j = json.loads(line); c = j.get("message", {}).get("content", "")
            if c and ttft is None: ttft = time.perf_counter() - t0
            txt += c; last = j if j.get("done") else last
    ns = lambda k: round(last.get(k, 0) / 1e9, 2)
    return txt, {"total_s": round(time.perf_counter() - t0, 1), "ttft_s": round(ttft or 0, 2), "prefill_s": ns("prompt_eval_duration"), "gen_s": ns("eval_duration"), "carga_s": ns("load_duration"), "tok_in": last.get("prompt_eval_count"), "tok_out": last.get("eval_count")}
def num(s):
    try: return round(float(str(s).replace(",", ".")), 4)
    except Exception: return None
def main():
    if mg.read_windows()[0] < 8: sys.exit("BLOCKED RAM")
    env = {"SystemRoot": os.environ["SystemRoot"], "PATH": os.environ["SystemRoot"] + r"\System32", "LOCALAPPDATA": os.environ["LOCALAPPDATA"], "USERPROFILE": os.environ["USERPROFILE"], "OLLAMA_HOST": f"127.0.0.1:{PORT}", "OLLAMA_MODELS": r"E:\Ollama_Models",
           "OLLAMA_VULKAN": "true", "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0", "OLLAMA_CONTEXT_LENGTH": "65536"}
    srv = subprocess.Popen([r"C:\Users\LEON6\AppData\Local\Programs\Ollama\ollama.exe", "serve"], env=env, stdout=open(P + r"\raw12\ollama_server.log", "wb"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    guard = mg.MemGuard(on_cancel=lambda: None, interval=0.3, log_path=P + r"\raw12\memguard.json"); res = []
    try:
        for _ in range(40):
            time.sleep(1)
            try: urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=2); break
            except Exception: pass
        guard.start()
        for obj_tok in (2000, 4000, 8000, 16000):
            for k, contra in enumerate((True, False)):
                if not guard.allow_new_step(): print("guardian: no escalar"); break
                r = random.Random(obj_tok * 10 + k); d, ref = doc(r, int(obj_tok * 3.4), contra)
                try: txt, m = llamar(PREG + d); o = json.loads(txt)
                except Exception as e: txt, m, o = "", {"error": repr(e)[:80]}, {}
                ok = {"inicio": num(o.get("q_inicio")) == num(ref["q_inicio"]), "mitad": num(o.get("q_mitad")) == num(ref["q_mitad"]), "final": num(o.get("q_final")) == num(ref["q_final"]),
                      "contradiccion": o.get("hay_contradiccion") == ref["hay_contradiccion"]}
                ps = None
                try: ps = [{"vram_gib": round(x["size_vram"] / GIB, 2), "size_gib": round(x["size"] / GIB, 2), "ctx": x.get("context_length")} for x in json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/ps", timeout=5)).get("models", [])]
                except Exception: pass
                rec = {"escalon_objetivo_tok": obj_tok, "doc": k, "contradiccion_real": contra, "metricas": m, "aciertos": ok, "ollama_ps": ps, "ram_libre_gib": round(mg.read_windows()[0], 1), "crudo": txt[:400]}
                res.append(rec); json.dump(res, open(P + r"\raw12\resultados.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                print(obj_tok, k, "tok_in", m.get("tok_in"), "prefill", m.get("prefill_s"), "total", m.get("total_s"), ok, "RAM", rec["ram_libre_gib"], flush=True)
    finally:
        guard.stop()
        try: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/generate", data=json.dumps({"model": MODEL, "keep_alive": 0}).encode(), headers={"Content-Type": "application/json"}), timeout=20).read()
        except Exception: pass
        srv.terminate()
        try: srv.wait(10)
        except Exception: subprocess.run(["taskkill", "/PID", str(srv.pid), "/T", "/F"], capture_output=True)
main()
