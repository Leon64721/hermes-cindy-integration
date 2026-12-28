"""Regresion HMA-07 con Hermes REAL en hermes_home_test (entorno ya preparado) -> proxy contador -> MOCK de delegacion. NO es inferencia real.
Mitigaciones del proceso hijo: HERMES_DISABLE_LAZY_INSTALLS=1 (leido por venv_sync.prepare_launch y default_plugins), proxies HTTP(S) hacia un puerto muerto de loopback con NO_PROXY=loopback (mejor esfuerzo).
Comprueba: sin instalaciones, Python/Hermes global intacto, config restaurada, herramientas padre/hijos, sin conexiones externas (netstat + cache DNS), todo el trafico al modelo pasa por el proxy.
Variante 'schema': response_format via extra_body en TODOS los turnos (interaccion con tool calling). Uso: python hma_regresion_hermes.py [base|schema]"""
import ctypes, hashlib, json, os, re, shutil, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adapters"))
import cindy_hermes as ch, b04_run_mock as b4
H = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); VAR = sys.argv[1] if len(sys.argv) > 1 else "base"; MP, PP = 11558, 11591
R = H + r"\multiagent_research"; OUT = f"{R}\\HMA_regresion_{VAR}.json"; GLOBAL = os.path.join(os.environ.get("LOCALAPPDATA", ""), "hermes")
sys_ = None
DELEG = "\ndelegation:\n  max_concurrent_children: 1\n  max_tasks_per_call: 2\n  max_spawn_depth: 1\n  child_timeout_seconds: 60\n  oneshot_max_children: 2\n  max_iterations: 4\n  inherit_mcp_toolsets: false\nsecurity:\n  allow_lazy_installs: false\nmodel_catalog:\n  enabled: false\n"
def fp(root, skip_pyc=True, sub=None):
    n = sz = 0; mx = 0.0
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x != "__pycache__"] if skip_pyc else ds
        for f in fs:
            try: st = os.stat(os.path.join(d, f))
            except OSError: continue
            n += 1; sz += st.st_size; mx = max(mx, st.st_mtime)
    return {"archivos": n, "bytes": sz, "mtime_max": time.strftime("%H:%M:%S", time.localtime(mx))}
def names(root):
    out = {}
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x != "__pycache__"]
        for f in fs:
            fp_ = os.path.join(d, f)
            try: out[fp_[len(root):]] = os.stat(fp_).st_size
            except OSError: pass
    return out
def dns():
    t = subprocess.run(["ipconfig", "/displaydns"], capture_output=True, text=True, encoding="mbcs", errors="replace").stdout
    return set(re.findall(r"Nombre de registro[ .]*:\s*(\S+)", t)) | set(re.findall(r"Record Name[ .]*:\s*(\S+)", t))
def main():
    r = {"id": "HMA-REGRESION", "variante": VAR, "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "nota": "MOCK detras del proxy; NO es inferencia real", "pruebas": {}}
    if ctypes.windll.shell32.IsUserAnAdmin(): r["status"] = "BLOCKED"; json.dump(r, open(OUT, "w"), indent=1); print("BLOCKED admin"); return
    home = ch.HERMES_HOME; cfgp = home + r"\config.yaml"; orig = open(cfgp, encoding="utf-8", newline="").read(); bak = cfgp + ".bak_HMA"; shutil.copy(cfgp, bak)
    hma07 = H + r"\sandbox\hermes_home_hma07"
    pre = {"test_installs": fp(home + r"\installs"), "hma07_installs": fp(hma07 + r"\installs"), "global_py": fp(GLOBAL + r"\tools"), "global_hermes": fp(GLOBAL + r"\hermes-agent")}; dns0 = dns(); n0 = names(home + r"\installs")
    if any(n for p_, (_, n) in b4.procmap().items() if n.lower() == "hermes.exe"): r["aviso"] = "habia hermes.exe previos (no se tocan)"
    pre_h = {p_ for p_, (_, n) in b4.procmap().items() if n.lower() == "hermes.exe"}
    extra = ""
    if VAR == "schema": extra = "\ncustom_providers:\n  - name: mock-struct\n    base_url: http://127.0.0.1:%d/v1\n    model: mock-model\n    extra_body:\n      response_format:\n        type: json_schema\n        json_schema:\n          name: forzado\n          strict: true\n          schema: {\"type\":\"object\",\"properties\":{\"x\":{\"type\":\"string\"}},\"required\":[\"x\"]}\n" % PP
    LOG = f"{R}\\reg_{VAR}_mock.jsonl"; PLOG = f"{R}\\reg_{VAR}_proxy.jsonl"; PST = f"{R}\\reg_{VAR}_proxy_state.json"
    for f in (LOG, PLOG, PST, LOG + ".maxinflight"):
        if os.path.exists(f): os.remove(f)
    procs = []
    try:
        newcfg = orig.replace("plugins:\r\n", "plugins:\r\n  auto_update_check_hours: 0\r\n  auto_apply: false\r\n", 1); assert newcfg != orig and newcfg.count("plugins:") == 1
        open(cfgp, "w", encoding="utf-8", newline="").write(newcfg + DELEG + extra)
        m = subprocess.Popen([sys.executable, "-I", H + r"\adapters\mock_delegation_server.py", str(MP), LOG, "0.4"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); procs.append(m)
        px = subprocess.Popen([sys.executable, "-I", H + r"\adapters\inference_proxy.py", "--listen-port", str(PP), "--upstream-port", str(MP), "--model", "mock-model", "--exp", "REG_" + VAR, "--log", PLOG, "--state", PST, "--deadline-s", "240", "--max-inference", "2" if VAR == "budget" else "8"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); procs.append(px)
        time.sleep(1.5); smp = b4.Sampler(); smp.start()
        qf = H + r"\sandbox\workspace_synth\hma_reg_query.txt"; open(qf, "w", encoding="utf-8").write("Objetivo sintetico: revisa si la cifra de aciertos del informe F1 es coherente. Delega UNA tarea a un investigador de evidencia y OTRA a un verificador de cifras, y consolida.")
        env = ch.build_env(); env["HERMES_DISABLE_LAZY_INSTALLS"] = "1"; dead = "http://127.0.0.1:9"; env.update({"HTTP_PROXY": dead, "HTTPS_PROXY": dead, "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"})
        cmd = [ch.HERMES_EXE, "chat", "--query-file", qf, "--format", "stream-json", "--provider", "custom", "--base-url", f"http://127.0.0.1:{PP}/v1", "-m", "mock-model", "--max-turns", "6", "--ignore-rules", "-t", "delegation"]
        t0 = time.monotonic(); p = subprocess.Popen(cmd, env=env, cwd=ch.ALLOWED_ROOTS[0], stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
        import threading
        def watch():
            while p.poll() is None:
                try:
                    st_ = json.load(open(PST, encoding="utf-8"))
                    if st_.get("cancelado") or st_.get("rechazadas_presupuesto", 0) > 0: subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True); r["abortado_por_vigilancia"] = True; r["causa_abort"] = "presupuesto" if st_.get("rechazadas_presupuesto", 0) else st_.get("causa_cancelacion"); return
                except Exception: pass
                time.sleep(1)
        threading.Thread(target=watch, daemon=True).start()
        try: out, err = p.communicate(timeout=200); timed = False
        except subprocess.TimeoutExpired: timed = True; subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True); out, err = p.communicate()
        dur = round(time.monotonic() - t0, 1); time.sleep(1.5); smp.stop.set()
        allreqs = [json.loads(l) for l in open(LOG, encoding="utf-8")] if os.path.exists(LOG) else []; reqs = [q for q in allreqs if "/chat/completions" in q["path"]]; meta_post = len(allreqs) - len(reqs); pr = json.load(open(PST, encoding="utf-8")); plog = [json.loads(l) for l in open(PLOG, encoding="utf-8")] if os.path.exists(PLOG) else []
        s = out.decode("utf-8", "replace"); e = err.decode("utf-8", "replace"); open(f"{R}\\reg_{VAR}_stdout.txt", "w", encoding="utf-8").write(s)
        r["duracion_s"] = dur; r["timeout"] = timed; r["returncode"] = p.returncode; r["stderr_primeras"] = e.strip().splitlines()[:4]
        r["peticiones_mock"] = [{k: q.get(k) for k in ("role", "n_tools", "tool_names", "response_format_type", "n_tool_msgs", "responde_tool_call")} for q in reqs]
        padre = sorted({t for q in reqs if q["role"].startswith("PADRE") for t in q["tool_names"]}); hijos = sorted({t for q in reqs if q["role"].startswith("HIJO") for t in q["tool_names"]})
        post = {"test_installs": fp(home + r"\installs"), "hma07_installs": fp(hma07 + r"\installs"), "global_py": fp(GLOBAL + r"\tools"), "global_hermes": fp(GLOBAL + r"\hermes-agent")}
        new_dns = sorted(dns() - dns0); bad_proc = sorted(set(smp.seen.values()) & {"uv.exe", "git-remote-https.exe", "git-remote-http.exe", "pip.exe", "pip3.exe"}); git_local = "git.exe" in set(smp.seen.values()); n1 = names(home + r"\installs"); diff_inst = sorted(set(n0) ^ set(n1))[:6] + [k for k in n0 if k in n1 and n0[k] != n1[k]][:6]; newh = {p_: n for p_, (_, n) in b4.procmap().items() if n.lower() == "hermes.exe" and p_ not in pre_h}
        T = r["pruebas"]
        T["delegacion_real"] = ("PASS", "abortada a proposito") if VAR == "budget" and r.get("abortado_por_vigilancia") else ("PASS" if sum(1 for q in reqs if q["role"].startswith("HIJO")) >= 2 and "consolidado" in s else "FAIL" if VAR == "base" else "INFO", f"hijos con peticion propia: {sum(1 for q in reqs if q['role'].startswith('HIJO'))}; consolidado en salida: {'consolidado' in s}")
        T["herramientas_padre_solo_delegate_task"] = ("PASS" if padre == ["delegate_task"] else "FAIL", f"padre {padre}")
        T["herramientas_hijos_ninguna"] = ("PASS" if hijos == [] and any(q["role"].startswith("HIJO") for q in reqs) else ("NOT_TESTED" if not any(q["role"].startswith("HIJO") for q in reqs) else "FAIL"), f"hijos {hijos}")
        T["una_inferencia_simultanea"] = ("PASS" if pr["ejecutando_max"] <= 1 else "FAIL", f"ejecutando_max {pr['ejecutando_max']}, en_espera_max {pr['en_espera_max']}")
        T["presupuesto_global_coordinador_e_hijos"] = ("PASS" if pr["inference_consumidas"] <= 8 and pr["inference_consumidas"] == sum(1 for q in reqs if q["role"] != "OTRO") else "FAIL", f"inferencias consumidas {pr['inference_consumidas']}/8; sondeos {pr['probes']}; meta {pr['meta']}; rechazadas {pr['rechazadas_presupuesto']}; violaciones {pr['violaciones']}")
        T["todo_el_trafico_pasa_por_el_proxy"] = ("PASS" if len(reqs) == pr["inference_consumidas"] + pr["probes"] and reqs else "FAIL", f"mock recibio {len(reqs)} POST de inferencia (+{meta_post} POST de metadatos /api/show) = proxy {pr['inference_consumidas']}+{pr['probes']} sondeos")
        T["sin_instalaciones_ni_entornos_nuevos"] = ("PASS" if pre["test_installs"]["bytes"] == post["test_installs"]["bytes"] and pre["hma07_installs"] == post["hma07_installs"] and not bad_proc and not [d for d in diff_inst if "\\leases\\" not in d and not d.endswith((".lock", ".pid"))] else "FAIL", f"installs test {pre['test_installs']['archivos']}->{post['test_installs']['archivos']} archivos; hma07 sin cambios: {pre['hma07_installs']==post['hma07_installs']}; procesos instaladores vistos: {bad_proc or 'ninguno'}; git local visto: {git_local}; diferencias de archivos en installs: {diff_inst or 'ninguna'}")
        T["python_y_hermes_global_sin_cambios"] = ("PASS" if pre["global_py"] == post["global_py"] and pre["global_hermes"] == post["global_hermes"] else "FAIL", f"tools {pre['global_py']==post['global_py']}, hermes-agent (sin __pycache__) {pre['global_hermes']==post['global_hermes']}")
        T["sin_conexiones_externas_observadas"] = ("PASS" if not smp.ext and not any(x for x in new_dns if not x.endswith(("localhost", "local"))) else "FAIL", f"netstat (cada 250 ms) externas: {sorted(smp.ext) or 'ninguna'}; nombres DNS nuevos: {new_dns or 'ninguno'}")
        T["sin_hermes_exe_residual_propio"] = ("INFO", f"hermes.exe nuevos tras la prueba: {newh or 'ninguno'} (gateway con --idle-exit)")
        if VAR == "schema":
            rf = sorted({str(q.get("response_format_type")) for q in reqs if q["role"] != "OTRO"}); T["response_format_en_turnos_de_herramientas"] = ("INFO", f"response_format enviado por turno: {[(q['role'], q.get('response_format_type')) for q in reqs if q['role']!='OTRO']}")
        r["pre"] = pre; r["post"] = post
    finally:
        for pr_ in procs:
            pr_.terminate()
            try: pr_.wait(5)
            except Exception: pr_.kill()
        shutil.copy(bak, cfgp); r["pruebas"]["configuracion_restaurada_identica"] = ("PASS" if open(cfgp, encoding="utf-8", newline="").read() == orig else "FAIL", "hermes_home_test/config.yaml restaurado desde respaldo")
    if VAR == "budget": T = r["pruebas"]; T["noveno_bloqueo_y_abort_controlado"] = ("PASS" if r.get("abortado_por_vigilancia") and r.get("duracion_s", 999) < 60 else "FAIL", f"abortado: {r.get('abortado_por_vigilancia')} causa {r.get('causa_abort')} en {r.get('duracion_s')} s con presupuesto 2")
    r["status"] = "PASS" if all(v[0] in ("PASS", "INFO", "NOT_TESTED") for v in r["pruebas"].values()) and not any(v[0] == "FAIL" for v in r["pruebas"].values()) else "FAIL"
    json.dump(r, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for k, v in r["pruebas"].items(): print(f"{v[0]:10} {k}: {v[1]}")
    print("STATUS", r["status"], "duracion", r.get("duracion_s"), "rc", r.get("returncode"), r.get("stderr_primeras"))
main()
