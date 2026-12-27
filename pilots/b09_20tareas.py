"""B09 - Fiabilidad en 20 tareas independientes (5 familias x 4), 5 registros c/u = 100 registros sinteticos, referencia calculada por Python (nunca en el prompt).
Condiciones: B = Ollama directo con format=JSON Schema; D = Hermes-LITE con response_format json_schema (extra_body), reasoning none. Mismo esquema generico.
Un unico reintento por error de FORMATO (primer resultado y reintento se guardan separados). Reanudable (raw9/). Semilla distinta de B08."""
import ctypes, json, os, random, re, shutil, subprocess, sys, time, uuid, urllib.request
sys.path.insert(0, r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\adapters")
import cindy_hermes as ch, memguard as mg
HERM = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES"; P = HERM + r"\pilots"; PORT = 11500; MODEL = "qwen3.5:9b"; os.makedirs(P + r"\raw9", exist_ok=True)
if ctypes.windll.shell32.IsUserAnAdmin(): sys.exit("BLOCKED admin")
SCHEMA = {"type": "object", "properties": {"registros": {"type": "array", "minItems": 5, "maxItems": 5, "items": {"type": "object", "properties": {"id": {"type": "string"}, "resultado": {"type": "string"}, "justificacion": {"type": "string"}}, "required": ["id", "resultado", "justificacion"], "additionalProperties": False}}}, "required": ["registros"], "additionalProperties": False}
FORM = ' Devuelve SOLO un objeto JSON {"registros":[{"id":"...","resultado":"...","justificacion":"..."}]} con exactamente una entrada por registro (mismo id) y una justificacion breve. "resultado" es siempre texto.'
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
def ids(r): return [f"T{r.randint(10, 99)}{chr(65 + i)}" for i in range(5)]
def f1(r):
    I = ids(r); recs = [{"id": i, "importe": r.choice([None, r.randint(5, 99), r.randint(100, 999), r.randint(1000, 5000)]), "pais": r.choice(["ES", "MX", "CL", "XR", "QZ", "PE"])} for i in I]
    def c(x):
        if x["pais"] in ("XR", "QZ"): return "REVISAR"
        if x["importe"] is None: return "REVISAR"
        return "ALTO" if x["importe"] >= 1000 else "MEDIO" if x["importe"] >= 100 else "BAJO"
    return ("Clasifica cada registro con estas reglas en este orden: 1) pais XR o QZ -> REVISAR; 2) importe null (ausente) -> REVISAR; 3) importe >= 1000 -> ALTO; 4) importe >= 100 -> MEDIO; 5) en otro caso BAJO. Registros: " + json.dumps(recs) + FORM, {x["id"]: c(x) for x in recs}, "texto")
def f2(r):
    I = ids(r); recs = []; exp = {}
    for i in I:
        if r.random() < .2: recs.append({"id": i, "texto": f"El ratio de Sharpe fue de {r.randint(5, 25) / 10:.2f}".replace(".", ",") + " y no se informo comision."}); exp[i] = "NULL"
        else:
            v = round(r.uniform(0.05, 9.95), r.choice([1, 2])); s = f"{v}".replace(".", ","); recs.append({"id": i, "texto": r.choice([f"Comision: {s} puntos por lado.", f"La comision fue de {s} puntos, segun el broker.", f"Con un spread de 0,8 y una comision de {s} puntos."])}); exp[i] = f"{v}"
    return ("De cada texto extrae el valor numerico de la COMISION (solo la comision, no otros valores). Escribelo con punto decimal (por ejemplo 1.25). Si el texto no informa comision escribe NULL. Registros: " + json.dumps(recs, ensure_ascii=False) + FORM, exp, "numero")
def f3(r):
    I = ids(r); recs = []; exp = {}
    for i in I:
        d, m, y = r.randint(1, 28), r.randint(1, 12), r.choice([2024, 2025, 2026]); k = r.choice(["num", "num", "largo", "iso", "mal"])
        if k == "num": t = f"{d:02d}/{m:02d}/{y}"; e = f"{y}-{m:02d}-{d:02d}"
        elif k == "largo": t = f"{d} de {MESES[m - 1]} de {y}"; e = f"{y}-{m:02d}-{d:02d}"
        elif k == "iso": t = f"{y}-{m:02d}-{d:02d}"; e = t
        else: t = r.choice([f"31/02/{y}", f"15/13/{y}", f"{r.randint(29, 31)}/04/{y}" if False else f"32/01/{y}"]); e = "INVALIDA"
        recs.append({"id": i, "fecha": t}); exp[i] = e
    return ("Convierte cada fecha al formato ISO AAAA-MM-DD. Las fechas con barras estan en formato DD/MM/AAAA. Si la fecha no existe en el calendario escribe INVALIDA. Registros: " + json.dumps(recs, ensure_ascii=False) + FORM, exp, "texto")
def f4(r):
    I = ids(r); recs = []; exp = {}
    for i in I:
        k = r.choice(["pct", "pct", "pc", "none"])
        if k == "pct": v = round(r.uniform(0.1, 60), r.choice([0, 1])); t = f"{v}".replace(".", ",").replace(",0", "") + " %"; e = f"{v / 100}"
        elif k == "pc": v = r.randint(1, 90); t = f"{v} por ciento"; e = f"{v / 100}"
        else: t = r.choice(["sin dato", "no informado"]); e = "NULL"
        recs.append({"id": i, "texto": t}); exp[i] = e
    return ("Convierte cada porcentaje a fraccion decimal (por ejemplo 12,5 % -> 0.125; 7 por ciento -> 0.07). Usa punto decimal. Si no hay porcentaje escribe NULL. Registros: " + json.dumps(recs, ensure_ascii=False) + FORM, exp, "numero")
def f5(r):
    I = ids(r); recs = []; exp = {}
    for i in I:
        n = r.choice([12, 25, 29, 30, 45, 120, 400]); p = r.choice([None, 0.001, 0.02, 0.049, 0.05, 0.2, 0.7])
        recs.append({"id": i, "n_operaciones": n, "p_valor": p})
        exp[i] = "INSUFICIENTE" if (p is None or n < 30) else ("SIGNIFICATIVO" if p < 0.05 else "NO_SIGNIFICATIVO")
    return ("Evalua cada registro con estas reglas en este orden: 1) p_valor null (ausente) -> INSUFICIENTE; 2) n_operaciones < 30 -> INSUFICIENTE; 3) p_valor < 0.05 -> SIGNIFICATIVO; 4) en otro caso NO_SIGNIFICATIVO. Registros: " + json.dumps(recs) + FORM, exp, "texto")
FAM = [("clasificacion_con_ausentes", f1), ("extraccion_decimales", f2), ("fechas", f3), ("porcentajes", f4), ("evidencia_suficiente", f5)]
def comparar(got, exp, tipo):
    if tipo == "numero" and exp != "NULL":
        try: return abs(float(str(got).replace(",", ".")) - float(exp)) < 1e-9
        except Exception: return False
    return str(got).strip().upper() == exp.upper()
def validar(txt, exp, tipo):
    v = {"json": False, "esquema": False, "correctos": 0, "incorrectos": 0, "omitidos": 0, "duplicados": 0, "ids_inventados": 0, "errores": {}}
    try: o = json.loads(txt)
    except Exception: return v
    v["json"] = True; it = o.get("registros") if isinstance(o, dict) else None
    if not isinstance(it, list) or not all(isinstance(x, dict) for x in it): return v
    idl = [x.get("id") for x in it]; v["duplicados"] = len(idl) - len(set(idl)); v["ids_inventados"] = len([i for i in set(idl) if i not in exp]); got = {x.get("id"): x.get("resultado") for x in it}
    v["esquema"] = len(it) == 5 and v["duplicados"] == 0 and v["ids_inventados"] == 0 and all(isinstance(x.get("resultado"), str) and isinstance(x.get("justificacion"), str) for x in it)
    for i, e in exp.items():
        if i not in got: v["omitidos"] += 1
        elif comparar(got[i], e, tipo): v["correctos"] += 1
        else: v["incorrectos"] += 1; v["errores"][i] = {"esperado": e, "obtenido": got[i]}
    return v
cfg = ch.HERMES_HOME + r"\config.yaml"; bak = cfg + ".bak_B09"; orig = open(cfg, encoding="utf-8-sig").read()
def cfg_text():
    t = re.sub(r"(?m)^agent:\s*$", "agent:\n  reasoning_effort: none", orig, count=1) if re.search(r"(?m)^agent:\s*$", orig) else orig + "\nagent:\n  reasoning_effort: none\n"
    return t + "\ncustom_providers:\n  - name: ollama-b09\n    base_url: http://127.0.0.1:%d/v1\n    model: %s\n    extra_body:\n      response_format:\n        type: json_schema\n        json_schema:\n          name: registros\n          strict: true\n          schema: %s\n" % (PORT, MODEL, json.dumps(SCHEMA))
def ollama(obj):
    body = {"model": MODEL, "stream": True, "think": False, "format": SCHEMA, "messages": [{"role": "user", "content": obj}], "options": {"temperature": 0.2}}; t0 = time.perf_counter(); ttft = None; txt = ""; last = {}
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}), timeout=600) as r:
        for line in r:
            j = json.loads(line); c = j.get("message", {}).get("content", "")
            if c and ttft is None: ttft = time.perf_counter() - t0
            txt += c; last = j if j.get("done") else last
    return txt, {"total_s": round(time.perf_counter() - t0, 1), "ttft_s": round(ttft or 0, 2), "tok_in": last.get("prompt_eval_count"), "tok_out": last.get("eval_count")}
def hermes(ad, obj, tid):
    task = {"task_id": tid, "project_id": "SYNTHETIC", "objective": obj, "input_files": [], "allowed_paths": [ch.ALLOWED_ROOTS[0]], "allowed_tools": [], "data_classification": "PUBLIC", "model": MODEL, "timeout": 420, "expected_output": {"required": {"registros": "array"}}, "evidence_required": []}
    t0 = time.perf_counter(); r = ad.run(task); d = round(time.perf_counter() - t0, 1); f = r.get("findings"); tk = r["evidence"].get("tokens") or {}
    return (json.dumps(f, ensure_ascii=False) if f else ""), {"total_s": d, "status": r["status"], "tok_in": tk.get("input"), "tok_out": tk.get("output"), "herramientas_ejecutadas": r["tools_executed"]}
def main():
    rnd = random.Random(777003); tasks = [(FAM[j][0], *FAM[j][1](rnd)) for _ in range(4) for j in range(5)]
    if mg.read_windows()[0] < 8: sys.exit("BLOCKED RAM")
    env = {"SystemRoot": os.environ["SystemRoot"], "PATH": os.environ["SystemRoot"] + r"\System32", "LOCALAPPDATA": os.environ["LOCALAPPDATA"], "USERPROFILE": os.environ["USERPROFILE"], "OLLAMA_HOST": f"127.0.0.1:{PORT}", "OLLAMA_MODELS": r"E:\Ollama_Models",
           "OLLAMA_VULKAN": "true", "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0", "OLLAMA_CONTEXT_LENGTH": "65536"}
    shutil.copy(cfg, bak); open(cfg, "w", encoding="utf-8").write(cfg_text())
    srv = subprocess.Popen([r"C:\Users\LEON6\AppData\Local\Programs\Ollama\ollama.exe", "serve"], env=env, stdout=open(P + r"\raw9\ollama_server.log", "wb"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    ad = ch.Adapter(base_url=f"http://127.0.0.1:{PORT}/v1"); guard = mg.MemGuard(on_cancel=ad.cancel.set, interval=0.3, log_path=P + r"\raw9\memguard.json"); t_ini = time.time()
    try:
        for _ in range(40):
            time.sleep(1)
            try: urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=2); break
            except Exception: pass
        guard.start()
        for k, (fam, obj, exp, tipo) in enumerate(tasks):
            for c in ("B", "D"):
                out = P + rf"\raw9\{c}_{k:02d}.json"
                if os.path.exists(out): continue
                if not guard.allow_new_step(): print("guardian"); return
                intentos = []
                for it in range(2):
                    o2 = obj if it == 0 else obj + " AVISO: tu respuesta anterior no fue JSON valido; devuelve solo el JSON."
                    try: txt, m = ollama(o2) if c == "B" else hermes(ad, o2, f"B09{c}{k}_{it}_{uuid.uuid4().hex[:4]}"); err = None
                    except Exception as e: txt, m, err = "", {}, repr(e)[:80]
                    v = validar(txt, exp, tipo); intentos.append({"intento": it + 1, "error": err, "metricas": m, "validacion": v, "crudo": txt[:2500]})
                    if v["json"] or err or m.get("status") not in (None, "OK", "BAD_JSON"): break
                json.dump({"cond": c, "tarea": k, "familia": fam, "esperado": exp, "intentos": intentos}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                v = intentos[0]["validacion"]; print(f"{c} {k:02d} {fam[:12]} {intentos[0]['metricas'].get('total_s')}s json={v['json']} ok={v['correctos']}/5 reint={len(intentos) - 1} elapsed={int(time.time() - t_ini)}s", flush=True)
    finally:
        guard.stop(); shutil.copy(bak, cfg); print("config restaurada identica:", open(cfg, encoding="utf-8-sig").read() == orig)
        try: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/generate", data=json.dumps({"model": MODEL, "keep_alive": 0}).encode(), headers={"Content-Type": "application/json"}), timeout=20).read()
        except Exception: pass
        srv.terminate()
        try: srv.wait(10)
        except Exception: subprocess.run(["taskkill", "/PID", str(srv.pid), "/T", "/F"], capture_output=True)
main()
