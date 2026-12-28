"""HMA REAL (compat = HMA-08A | pilot = HMA-08B): Hermes (hermes_home_test) -> proxy contador -> Ollama temporal con qwen3.5:9b.
NO SE EJECUTA SIN AUTORIZACION EXPRESA DEL TITULAR. Politica: etapa A (hma_launch_gate: WARN sin exencion = NO), config estructurada con guardia de restauracion,
puertos libres, proxy con digest completo/PID/herramientas permitidas, etapa B (stack_verify: todo PASS), vigilante, verificacion posterior. Mata solo procesos propios por PID."""
import ctypes, hashlib, json, os, re, shutil, subprocess, sys, threading, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "adapters")); sys.path.insert(0, HERE)
import cindy_hermes as ch, b04_run_mock as b4, memguard as mg, hma_paths as hp, config_compose as cc, launch_authorization as la, stack_verify as sv, hma_launch_gate as gate, hma_lifecycle as lc, netcheck
MODE = sys.argv[1] if len(sys.argv) > 1 else "compat"
if MODE not in cc.TIEMPOS: sys.exit("modo invalido (compat|pilot)")
R = HERE; PD = os.path.join(R, "pilot_hma08"); OP, PP = gate.OLLAMA_PORT, gate.PROXY_PORT; T = cc.TIEMPOS[MODE]; MAXI, DEADLINE = T["max_inference"], T["proxy_deadline_s"]
EXP = f"HMA_REAL_{MODE}_{time.strftime('%H%M%S')}"; OUT = os.path.join(R, f"HMA_real_{MODE}.json"); GLOBAL = hp.HERMES_INSTALL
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
def blocked(r, causa, **kw):
    r.update(status="BLOCKED", causa=causa, **kw); json.dump(r, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("BLOCKED", causa, kw.get("motivos", "")); return
def archive_previous(*paths):
    ts = time.strftime("%Y%m%d_%H%M%S")
    for f in paths:
        if os.path.exists(f): os.replace(f, f + f".prev_{ts}")   # se ARCHIVA, nunca se borra ni se reutiliza
def main():
    r = {"id": f"HMA-REAL-{MODE}", "exp": EXP, "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "modelo": "qwen3.5:9b", "presupuesto_inferencias": MAXI, "limite_s": DEADLINE, "razonamiento": "none", "tiempos": T}
    if ctypes.windll.shell32.IsUserAnAdmin(): return blocked(r, "admin")
    ok, why, rep, b = gate.evaluate(MODE); r["autorizacion_etapa_A"] = {"permitido": ok, "motivos": why, "config_sha256": b["expected"]["config_sha256"], "preflight_secciones": (rep or {}).get("secciones")}
    if not ok: return blocked(r, "autorizacion_etapa_A_denegada", motivos=why)
    if mg.read_windows()[0] < 8: return blocked(r, "RAM")
    RUN_ID = b["expected"]["run_id"]; SL = os.path.join(R, f"real_{MODE}_ollama_server.log"); PLOG = os.path.join(R, f"real_{MODE}_proxy.jsonl"); PST = os.path.join(R, f"real_{MODE}_proxy_state.json"); MGL = os.path.join(R, f"real_{MODE}_memguard.json"); CLOSEF = PST + ".close"
    if os.path.exists(CLOSEF): os.remove(CLOSEF)     # archivo de cierre propio de una ejecucion anterior
    if os.path.exists(PST):
        try: prev = json.load(open(PST, encoding="utf-8")).get("estado")
        except Exception: prev = "ilegible"
        if prev != "cerrado": return blocked(r, "estado_previo_del_proxy_sin_cierre_ordenado", motivos=[f"estado previo {prev!r}: revisar a mano; el presupuesto no se reinicia"])
    for port in (OP, PP):
        if not sv.port_is_free(port): return blocked(r, f"puerto_{port}_ocupado_por_un_proceso_ajeno", motivos=["no se toca ni se finaliza el proceso que lo ocupa"])
    archive_previous(PST, PLOG, SL, MGL)
    home = ch.HERMES_HOME; cfgp = os.path.join(home, "config.yaml"); hma07 = hp.HERMES_HOME_HMA07
    pre = {"test": fp(home + r"\installs"), "hma07": fp(hma07 + r"\installs"), "py": fp(GLOBAL + r"\tools"), "hermes": fp(GLOBAL + r"\hermes-agent")}; dns0 = dns()
    procs = []; px_ref = [None]; guard = None; hproc = None; cancel = threading.Event(); smp = None; approved = sv.approved()
    cg = cc.ConfigGuard(cfgp)
    try:
        with cg:
            r["config_guardia_estado_inicial"] = cg.status; cg.write_text(b["text"])
            if hashlib.sha256(open(cfgp, encoding="utf-8", newline="").read().encode("utf-8")).hexdigest() != b["expected"]["config_sha256"]: raise RuntimeError("la config escrita no coincide con la autorizada")
            env = {"SystemRoot": os.environ["SystemRoot"], "PATH": os.environ["SystemRoot"] + r"\System32", "LOCALAPPDATA": os.environ["LOCALAPPDATA"], "USERPROFILE": os.environ["USERPROFILE"], "OLLAMA_HOST": f"127.0.0.1:{OP}", "OLLAMA_MODELS": hp.OLLAMA_MODELS_DIR,
                   "OLLAMA_VULKAN": "true", "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0", "OLLAMA_CONTEXT_LENGTH": "65536"}
            srv = subprocess.Popen([hp.OLLAMA_EXE, "serve"], env=env, stdout=open(SL, "wb"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL); procs.append(srv); r["ollama_temporal_pid"] = srv.pid
            guard = mg.MemGuard(on_cancel=cancel.set, interval=0.3, log_path=MGL); guard.start()
            for _ in range(60):
                try: urllib.request.urlopen(f"http://127.0.0.1:{OP}/api/version", timeout=2); break
                except Exception: time.sleep(1)
            else: raise RuntimeError("Ollama temporal no arranca")
            px = subprocess.Popen([sys.executable, "-I", os.path.join(hp.ADAPTERS, "inference_proxy.py"), "--listen-port", str(PP), "--upstream-port", str(OP), "--model", "qwen3.5:9b", "--exp", EXP, "--log", PLOG, "--state", PST,
                                   "--max-inference", str(MAXI), "--deadline-s", str(DEADLINE), "--digest", approved["digest_sha256"], "--upstream-pid", str(srv.pid), "--allowed-tools", "delegate_task", "--strict", "--close-file", CLOSEF], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); procs.append(px); px_ref[0] = px; r["proxy_pid"] = px.pid
            time.sleep(2.0)
            if px.poll() is not None: raise RuntimeError(f"el proxy se nego a arrancar (codigo {px.returncode}: estado sucio, PID o digest): ABORTO sin ir directo a Ollama")
            sb = sv.verify_stack(MODE, OP, PP, srv.pid, px.pid, launcher_env=env, state_path=PST, expected_budget=MAXI, run_id=RUN_ID); ok_b, why_b = la.authorize_stage_b(sb, lc.stage_b_expected(MODE, RUN_ID, OP, PP)); r["etapa_B"] = {"permitido": ok_b, "motivos": why_b, "checks": sb["checks"]}
            if not ok_b: raise RuntimeError("etapa B denegada: " + "; ".join(why_b))
            smp = b4.Sampler(); smp.start()
            qf = os.path.join(hp.WORKSPACE_SYNTH, "hma_real_query.txt"); open(qf, "w", encoding="utf-8").write(query())
            e = ch.build_env(); dead = "http://127.0.0.1:9"; e.update({"HTTP_PROXY": dead, "HTTPS_PROXY": dead, "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"}); assert e.get("HERMES_DISABLE_LAZY_INSTALLS") == "1"
            cmd = [ch.HERMES_EXE, "chat", "--query-file", qf, "--format", "stream-json", "--provider", "custom", "--base-url", f"http://127.0.0.1:{PP}/v1", "-m", "qwen3.5:9b", "--max-turns", str(T["max_turns"]), "--ignore-rules", "-t", "delegation"]
            t0 = time.monotonic(); hproc = subprocess.Popen(cmd, env=e, cwd=ch.ALLOWED_ROOTS[0], stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL); r["hermes_pid"] = hproc.pid
            tick = [0]; bad_net = [0]
            def watch():
                while hproc.poll() is None:
                    try:
                        st = lc.read_state(PST)
                        if not st: raise ValueError("estado del proxy ilegible tras reintentos")
                        over = time.monotonic() - t0 > DEADLINE + 20
                        if st.get("cancelado") or st.get("rechazadas_presupuesto", 0) > 0 or cancel.is_set() or over:
                            subprocess.run(["taskkill", "/T", "/F", "/PID", str(hproc.pid)], capture_output=True); r["abortado_por_vigilancia"] = True
                            r["causa_abort"] = "presupuesto" if st.get("rechazadas_presupuesto", 0) else ("memoria" if cancel.is_set() else ("proxy:" + str(st.get("causa_cancelacion")) if st.get("cancelado") else "tiempo")); return
                    except Exception:
                        subprocess.run(["taskkill", "/T", "/F", "/PID", str(hproc.pid)], capture_output=True); r["abortado_por_vigilancia"] = True; r["causa_abort"] = "estado_del_proxy_ilegible"; return   # pierde integridad -> detener
                    tick[0] += 1
                    if tick[0] % 5 == 0:      # el aislamiento se OBSERVA durante toda la ejecucion: si la red vuelve (ruta por defecto) o no puede observarse dos veces seguidas, se detiene a Hermes
                        nr = netcheck.observe(); bad_net[0] = bad_net[0] + 1 if nr["estado"] != "PASS" else 0
                        if bad_net[0] >= 2:
                            subprocess.run(["taskkill", "/T", "/F", "/PID", str(hproc.pid)], capture_output=True); r["abortado_por_vigilancia"] = True; r["causa_abort"] = "red_reconectada_o_no_observable:" + nr["estado"]; return
                    time.sleep(1)
            threading.Thread(target=watch, daemon=True).start()
            try: out, err = hproc.communicate(timeout=DEADLINE + 40); r["timeout"] = False
            except subprocess.TimeoutExpired: r["timeout"] = True; subprocess.run(["taskkill", "/T", "/F", "/PID", str(hproc.pid)], capture_output=True); out, err = hproc.communicate()
            r["duracion_s"] = round(time.monotonic() - t0, 1); time.sleep(1.5); smp.stop.set()
            s = out.decode("utf-8", "replace"); open(os.path.join(R, f"real_{MODE}_stdout.txt"), "w", encoding="utf-8").write(s); r["returncode"] = hproc.returncode; r["stderr_primeras"] = err.decode("utf-8", "replace").strip().splitlines()[:4]; r["stdout_sha256"] = hashlib.sha256(out).hexdigest()
            st = lc.read_state(PST); r["proxy"] = st; r["proxy_registros"] = [json.loads(l) for l in open(PLOG, encoding="utf-8")] if os.path.exists(PLOG) else []
            r["ollama_chat_posts"] = len(re.findall(r'POST\s+"/v1/chat/completions"', open(SL, encoding="utf-8", errors="replace").read()))
            try:   # contexto efectivo: solo observable con el modelo cargado
                ps = json.load(urllib.request.urlopen(f"http://127.0.0.1:{OP}/api/ps", timeout=5)).get("models", []); r["contexto_efectivo_observado"] = [m.get("context_length") for m in ps if m.get("name") == "qwen3.5:9b"]
            except Exception as ex: r["contexto_efectivo_observado"] = "no_observable: " + type(ex).__name__
            ev = [json.loads(l) for l in s.splitlines() if l.startswith("{")]; r["eventos"] = [x.get("type") for x in ev]; tu = [x for x in ev if x.get("type") == "tool_use"]; tr = [x for x in ev if x.get("type") == "tool_result"]
            init = [x for x in ev if x.get("type") == "system"]; r["modelo_efectivo_segun_hermes"] = init[0].get("model") if init else None
            r["post_run"] = sv.post_run_verify(r["ollama_chat_posts"], st, r["modelo_efectivo_segun_hermes"])
            r["tool_use"] = [{"name": x.get("name"), "n_tareas": len(x.get("input", {}).get("tasks", []))} for x in tu]; hij = []
            for x in tr:
                try:
                    for c in json.loads(x["output"])["results"]: hij.append({k: c.get(k) for k in ("task_index", "status", "api_calls", "duration_seconds", "model", "exit_reason", "tokens", "tool_trace")})
                except Exception: pass
            r["hijos"] = hij; fin = [x for x in ev if x.get("type") in ("result", "assistant", "message", "final")]; r["final_texto"] = (fin[-1].get("result") or fin[-1].get("text") or fin[-1].get("content") or "") if fin else ""
            if not r["final_texto"]: r["final_texto"] = next((x.get("text") or x.get("content") or "" for x in reversed(ev) if isinstance(x.get("text") or x.get("content"), str)), "")
            post = {"test": fp(home + r"\installs"), "hma07": fp(hma07 + r"\installs"), "py": fp(GLOBAL + r"\tools"), "hermes": fp(GLOBAL + r"\hermes-agent")}; r["huellas_iguales"] = pre == post; r["huellas"] = {"pre": pre, "post": post}
            r["conexiones_externas_netstat"] = sorted(smp.ext); r["dns_nuevos"] = sorted(dns() - dns0); r["procesos_instaladores"] = sorted(set(smp.seen.values()) & {"uv.exe", "git-remote-https.exe", "pip.exe", "pip3.exe"})
    except Exception as ex:
        r["excepcion"] = repr(ex)[:300]; r.setdefault("status", "ABORTED")
    finally:
        if smp: smp.stop.set()
        if hproc is not None and hproc.poll() is None: subprocess.run(["taskkill", "/T", "/F", "/PID", str(hproc.pid)], capture_output=True)
        if guard:
            try: guard.stop(); r["ram_min_libre_gib"] = getattr(guard, "min_avail", None)
            except Exception: pass
        if px_ref[0] is not None: r["cierre_proxy"] = lc.finish_proxy(px_ref[0], CLOSEF, PST)      # F06: cierre ordenado normal; forzado solo si no cierra
        r["red_tras_ejecucion"] = {k: v for k, v in netcheck.observe().items() if k in ("estado", "defecto_v4", "defecto_v6")}
        for pr_ in reversed(procs):
            try: pr_.terminate(); pr_.wait(8)
            except Exception:
                try: pr_.kill()
                except Exception: pass
        r["config_restaurada_identica"] = bool(getattr(cg, "identical", False))
        try: r["memguard_resumen"] = json.load(open(MGL, encoding="utf-8")).get("resumen") if os.path.exists(MGL) else None
        except Exception: pass
    r.setdefault("status", "COMPLETED_PENDING_EVALUATION")
    json.dump(r, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("estado", r["status"], "duracion", r.get("duracion_s"), "rc", r.get("returncode"), "abort", r.get("abortado_por_vigilancia"), r.get("causa_abort"), r.get("excepcion", ""))
    print("proxy", {k: r.get("proxy", {}).get(k) for k in ("inference_consumidas", "probes", "meta", "violaciones", "ejecutando_max", "cancelado", "estado")}, "ollama_posts", r.get("ollama_chat_posts"))
    print("tool_use", r.get("tool_use"), "hijos", [(h["status"], h["api_calls"], h["tokens"], h["tool_trace"]) for h in r.get("hijos", [])])
    print("huellas_iguales", r.get("huellas_iguales"), "ext", r.get("conexiones_externas_netstat"), "dns", r.get("dns_nuevos"), "inst", r.get("procesos_instaladores"), "cfg_restaurada", r.get("config_restaurada_identica"))
    print("final:", (r.get("final_texto") or "")[:400])
if __name__ == "__main__": main()
