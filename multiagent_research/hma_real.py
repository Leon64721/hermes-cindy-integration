"""HMA real: Hermes (hermes_home_test) -> proxy contador -> Ollama temporal 11500 con qwen3.5:9b. Modos: compat (prueba minima de delegate_task) | pilot (HMA-08).
Aborta sin recurrir a Ollama directo si falla el proxy. Mata solo procesos que lanza este script (por PID). Config restaurada y verificada al final."""
import ctypes, json, os, re, shutil, subprocess, sys, threading, time, hashlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
H = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES"; sys.path.insert(0, H + r"\adapters")
import cindy_hermes as ch, b04_run_mock as b4, memguard as mg
MODE = sys.argv[1] if len(sys.argv) > 1 else "compat"; R = H + r"\multiagent_research"; PD = R + r"\pilot_hma08"; OP, PP = 11500, 11592
MAXI, DEADLINE = (4, 420) if MODE == "compat" else (8, 1200); EXP = f"HMA_REAL_{MODE}_{time.strftime('%H%M%S')}"; OUT = f"{R}\\HMA_real_{MODE}.json"; GLOBAL = r"C:\Users\LEON6\AppData\Local\hermes"
DELEG = "\ndelegation:\n  max_concurrent_children: 1\n  max_tasks_per_call: 2\n  max_spawn_depth: 1\n  child_timeout_seconds: 400\n  oneshot_max_children: 2\n  max_iterations: 4\n  inherit_mcp_toolsets: false\nsecurity:\n  allow_lazy_installs: false\nmodel_catalog:\n  enabled: false\nagent:\n  reasoning_effort: none\n"
FINAL_FMT = '{"hallazgos":[{"id":"H1","fragmentos":["R2"],"tipo":"numerico|contradiccion|sin_evidencia|informacion_insuficiente","evidencia_textual":"cita literal breve","descripcion":"...","gravedad":"alta|media|baja","origen":"documental|cuantitativo|ambos"}],"afirmaciones_correctas":["ID de fragmento"],"incertidumbres":["..."],"recomendaciones":["..."],"requiere_comprobacion_determinista":["..."]}'
def query():
    if MODE == "compat":
        return ("Objetivo sintetico de prueba. Delega con la herramienta delegate_task exactamente DOS tareas, una por especialista, en una sola llamada: "
                "(1) un investigador de evidencia que localice la cifra de aciertos del informe; (2) un verificador de cifras que recalcule el porcentaje. "
                "Datos (pasalos en el campo context de cada tarea, los especialistas no ven nada mas): Informe F1: 'La estrategia gano el 52% de las operaciones'. Datos brutos: 48 operaciones ganadoras de 100. "
                "Cuando recibas los dos resultados, responde con una frase que indique si ambos coinciden.")
    doc = open(PD + r"\caso_hma08.txt", encoding="utf-8").read()
    return ("Eres el director de una revision independiente. Debes organizar la revision del documento sintetico de abajo repartiendola entre DOS especialistas usando la herramienta oficial delegate_task, en una sola llamada con dos tareas: "
            "(1) ESPECIALISTA DOCUMENTAL: revisa evidencia, contradicciones entre fragmentos, conclusiones no respaldadas y limitaciones metodologicas. "
            "(2) ESPECIALISTA CUANTITATIVO: revisa coherencia entre cifras, porcentajes, resultado bruto y neto, relaciones numericas e informacion insuficiente para calcular. "
            "Los especialistas NO ven el documento salvo que lo incluyas en el campo context de cada tarea: copia el texto completo del documento en context de ambas tareas. Pideles que citen siempre el ID de fragmento entre corchetes y una cita literal. "
            "No resuelvas tu la revision por tu cuenta: delega. Cuando recibas ambos resultados, consolida: hallazgos confirmados con evidencia, contradicciones entre especialistas, afirmaciones correctas, incertidumbres, recomendaciones y que debe comprobarse de forma determinista. "
            "Tu respuesta final debe ser SOLO un objeto JSON con esta forma: " + FINAL_FMT + "\n\n=== DOCUMENTO ===\n" + doc)
def fp(root):
    n = sz = 0
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x != "__pycache__"]
        for f in fs:
            try: sz += os.stat(os.path.join(d, f)).st_size; n += 1
            except OSError: pass
    return (n, sz)
def dns():
    t = subprocess.run(["ipconfig", "/displaydns"], capture_output=True, text=True, encoding="mbcs", errors="replace").stdout
    return set(re.findall(r"Nombre de registro[ .]*:\s*(\S+)", t)) | set(re.findall(r"Record Name[ .]*:\s*(\S+)", t))
def main():
    r = {"id": f"HMA-REAL-{MODE}", "exp": EXP, "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "modelo": "qwen3.5:9b", "presupuesto_inferencias": MAXI, "limite_s": DEADLINE, "razonamiento": "none (config agent.reasoning_effort)"}
    if ctypes.windll.shell32.IsUserAnAdmin(): r["status"] = "BLOCKED"; r["causa"] = "admin"; json.dump(r, open(OUT, "w"), indent=1); print("BLOCKED admin"); return
    pf = subprocess.run([sys.executable, "-I", H + r"\adapters\hermes_preflight_v2.py"], capture_output=True, text=True, encoding="utf-8", errors="replace"); pfj = json.load(open(H + r"\reports\PREFLIGHT_v2_ultimo.json", encoding="utf-8"))
    r["preflight_secciones"] = pfj["secciones"]
    if "BLOCKED" in pfj["secciones"].values(): r["status"] = "BLOCKED"; r["causa"] = "preflight"; json.dump(r, open(OUT, "w"), indent=1); print("BLOCKED preflight", pfj["secciones"]); return
    if mg.read_windows()[0] < 8: r["status"] = "BLOCKED"; r["causa"] = "RAM"; json.dump(r, open(OUT, "w"), indent=1); print("BLOCKED RAM"); return
    home = ch.HERMES_HOME; cfgp = home + r"\config.yaml"; orig = open(cfgp, encoding="utf-8", newline="").read(); bak = cfgp + ".bak_HMA"; shutil.copy(cfgp, bak)
    hma07 = H + r"\sandbox\hermes_home_hma07"; pre = {"test": fp(home + r"\installs"), "hma07": fp(hma07 + r"\installs"), "py": fp(GLOBAL + r"\tools"), "hermes": fp(GLOBAL + r"\hermes-agent")}; dns0 = dns()
    SL = f"{R}\\real_{MODE}_ollama_server.log"; PLOG = f"{R}\\real_{MODE}_proxy.jsonl"; PST = f"{R}\\real_{MODE}_proxy_state.json"; MGL = f"{R}\\real_{MODE}_memguard.json"
    for f in (PLOG, PST): 
        if os.path.exists(f): os.remove(f)
    procs = []; guard = None; hp = None; cancel = threading.Event(); smp = None
    try:
        newcfg = orig.replace("plugins:\r\n", "plugins:\r\n  auto_update_check_hours: 0\r\n  auto_apply: false\r\n", 1); assert newcfg != orig and newcfg.count("plugins:") == 1
        open(cfgp, "w", encoding="utf-8", newline="").write(newcfg + DELEG)
        env = {"SystemRoot": os.environ["SystemRoot"], "PATH": os.environ["SystemRoot"] + r"\System32", "LOCALAPPDATA": os.environ["LOCALAPPDATA"], "USERPROFILE": os.environ["USERPROFILE"], "OLLAMA_HOST": f"127.0.0.1:{OP}", "OLLAMA_MODELS": r"E:\Ollama_Models",
               "OLLAMA_VULKAN": "true", "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0", "OLLAMA_CONTEXT_LENGTH": "65536"}
        srv = subprocess.Popen([r"C:\Users\LEON6\AppData\Local\Programs\Ollama\ollama.exe", "serve"], env=env, stdout=open(SL, "wb"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL); procs.append(srv)
        guard = mg.MemGuard(on_cancel=cancel.set, interval=0.3, log_path=MGL); guard.start()
        import urllib.request
        for _ in range(60):
            try: urllib.request.urlopen(f"http://127.0.0.1:{OP}/api/version", timeout=2); break
            except Exception: time.sleep(1)
        else: raise RuntimeError("Ollama temporal no arranca")
        px = subprocess.Popen([sys.executable, "-I", H + r"\adapters\inference_proxy.py", "--listen-port", str(PP), "--upstream-port", str(OP), "--model", "qwen3.5:9b", "--exp", EXP, "--log", PLOG, "--state", PST, "--max-inference", str(MAXI), "--deadline-s", str(DEADLINE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); procs.append(px)
        time.sleep(1.5)
        try: urllib.request.urlopen(f"http://127.0.0.1:{PP}/v1/models", timeout=3)
        except Exception as e: raise RuntimeError("proxy no responde: ABORTO sin ir directo a Ollama " + repr(e)[:50])
        smp = b4.Sampler(); smp.start()
        qf = H + r"\sandbox\workspace_synth\hma_real_query.txt"; open(qf, "w", encoding="utf-8").write(query())
        e = ch.build_env(); e["HERMES_DISABLE_LAZY_INSTALLS"] = "1"; dead = "http://127.0.0.1:9"; e.update({"HTTP_PROXY": dead, "HTTPS_PROXY": dead, "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"})
        cmd = [ch.HERMES_EXE, "chat", "--query-file", qf, "--format", "stream-json", "--provider", "custom", "--base-url", f"http://127.0.0.1:{PP}/v1", "-m", "qwen3.5:9b", "--max-turns", "8", "--ignore-rules", "-t", "delegation"]
        t0 = time.monotonic(); hp = subprocess.Popen(cmd, env=e, cwd=ch.ALLOWED_ROOTS[0], stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL); r["hermes_pid"] = hp.pid
        def watch():
            while hp.poll() is None:
                try:
                    st = json.load(open(PST, encoding="utf-8"))
                    if st.get("cancelado") or st.get("rechazadas_presupuesto", 0) > 0 or cancel.is_set() or time.monotonic() - t0 > DEADLINE + 20:
                        subprocess.run(["taskkill", "/T", "/F", "/PID", str(hp.pid)], capture_output=True); r["abortado_por_vigilancia"] = True; r["causa_abort"] = "presupuesto" if st.get("rechazadas_presupuesto", 0) else ("memoria" if cancel.is_set() else ("proxy:" + str(st.get("causa_cancelacion")) if st.get("cancelado") else "tiempo")); return
                except Exception: pass
                time.sleep(1)
        threading.Thread(target=watch, daemon=True).start()
        try: out, err = hp.communicate(timeout=DEADLINE + 40); r["timeout"] = False
        except subprocess.TimeoutExpired: r["timeout"] = True; subprocess.run(["taskkill", "/T", "/F", "/PID", str(hp.pid)], capture_output=True); out, err = hp.communicate()
        r["duracion_s"] = round(time.monotonic() - t0, 1); time.sleep(1.5); smp.stop.set()
        s = out.decode("utf-8", "replace"); open(f"{R}\\real_{MODE}_stdout.txt", "w", encoding="utf-8").write(s); r["returncode"] = hp.returncode; r["stderr_primeras"] = err.decode("utf-8", "replace").strip().splitlines()[:4]
        r["stdout_sha256"] = hashlib.sha256(out).hexdigest()
        st = json.load(open(PST, encoding="utf-8")); r["proxy"] = st; plog = [json.loads(l) for l in open(PLOG, encoding="utf-8")] if os.path.exists(PLOG) else []; r["proxy_registros"] = plog
        r["ollama_chat_posts"] = len(re.findall(r'POST\s+"/v1/chat/completions"', open(SL, encoding="utf-8", errors="replace").read()))
        ev = [json.loads(l) for l in s.splitlines() if l.startswith("{")]; r["eventos"] = [x.get("type") for x in ev]; tu = [x for x in ev if x.get("type") == "tool_use"]; tr = [x for x in ev if x.get("type") == "tool_result"]
        r["tool_use"] = [{"name": x.get("name"), "n_tareas": len(x.get("input", {}).get("tasks", []))} for x in tu]
        hij = []
        for x in tr:
            try:
                for c in json.loads(x["output"])["results"]: hij.append({k: c.get(k) for k in ("task_index", "status", "api_calls", "duration_seconds", "model", "exit_reason", "tokens", "tool_trace")})
            except Exception: pass
        r["hijos"] = hij; fin = [x for x in ev if x.get("type") in ("result", "assistant", "message", "final")]; r["final_texto"] = (fin[-1].get("result") or fin[-1].get("text") or fin[-1].get("content") or "") if fin else ""
        if not r["final_texto"]: r["final_texto"] = next((x.get("text") or x.get("content") or "" for x in reversed(ev) if isinstance(x.get("text") or x.get("content"), str)), "")
        post = {"test": fp(home + r"\installs"), "hma07": fp(hma07 + r"\installs"), "py": fp(GLOBAL + r"\tools"), "hermes": fp(GLOBAL + r"\hermes-agent")}; r["huellas_iguales"] = pre == post; r["huellas"] = {"pre": pre, "post": post}
        r["conexiones_externas_netstat"] = sorted(smp.ext); r["dns_nuevos"] = sorted(dns() - dns0); r["procesos_instaladores"] = sorted(set(smp.seen.values()) & {"uv.exe", "git-remote-https.exe", "pip.exe", "pip3.exe"})
        r["ram_min_libre_gib"] = None
    finally:
        if guard:
            try: guard.stop(); r["ram_min_libre_gib"] = guard.min_avail if hasattr(guard, "min_avail") else None
            except Exception: pass
        for pr_ in reversed(procs):
            try: pr_.terminate(); pr_.wait(8)
            except Exception:
                try: pr_.kill()
                except Exception: pass
        shutil.copy(bak, cfgp); r["config_restaurada_identica"] = open(cfgp, encoding="utf-8", newline="").read() == orig
        try: r["memguard_resumen"] = json.load(open(MGL, encoding="utf-8")).get("resumen") if os.path.exists(MGL) else None
        except Exception: pass
    json.dump(r, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("duracion", r.get("duracion_s"), "rc", r.get("returncode"), "abort", r.get("abortado_por_vigilancia"), r.get("causa_abort"))
    print("proxy", {k: r["proxy"].get(k) for k in ("inference_consumidas", "probes", "meta", "violaciones", "ejecutando_max", "cancelado")}, "ollama_posts", r.get("ollama_chat_posts"))
    print("tool_use", r.get("tool_use"), "hijos", [(h["status"], h["api_calls"], h["tokens"], h["tool_trace"]) for h in r.get("hijos", [])])
    print("huellas_iguales", r.get("huellas_iguales"), "ext", r.get("conexiones_externas_netstat"), "dns", r.get("dns_nuevos"), "inst", r.get("procesos_instaladores"), "cfg", r.get("config_restaurada_identica"))
    print("final:", (r.get("final_texto") or "")[:400])
main()
