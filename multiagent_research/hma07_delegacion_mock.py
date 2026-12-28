"""HMA-07: delegacion REAL de Hermes (delegate_task) contra el MOCK de delegacion. NO es inferencia real. Sin admin. Solo loopback."""
import json, os, shutil, subprocess, sys, time, ctypes
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adapters"))
import cindy_hermes as ch, b04_run_mock as b4
HERM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); HOME = HERM + r"\sandbox\hermes_home_hma07"; PORT = 11558; URL = f"http://127.0.0.1:{PORT}/v1"
LOG = HERM + r"\multiagent_research\hma07_mock_requests.jsonl"; OUT = HERM + r"\multiagent_research\HMA_07_resultado.json"
TOOLSETS = sys.argv[1] if len(sys.argv) > 1 else "delegation"; TAG = sys.argv[2] if len(sys.argv) > 2 else "base"
DELEG = "\ndelegation:\n  max_concurrent_children: 1\n  max_tasks_per_call: 2\n  max_spawn_depth: 1\n  child_timeout_seconds: 60\n  oneshot_max_children: 2\n  max_iterations: 4\n  inherit_mcp_toolsets: false\n"
def main():
    r = {"id": "HMA-07", "tag": TAG, "toolsets_padre": TOOLSETS, "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "nota": "MOCK: respuestas guionizadas, NO inferencia real", "status": "FAIL"}
    if ctypes.windll.shell32.IsUserAnAdmin(): r["status"] = "BLOCKED"; json.dump(r, open(OUT, "w"), indent=1); print("BLOCKED admin"); return
    os.makedirs(HOME, exist_ok=True); cfg = open(HERM + r"\sandbox\hermes_home_test\config.yaml", encoding="utf-8-sig").read()
    open(HOME + r"\config.yaml", "w", encoding="utf-8").write(cfg + DELEG)
    for p in (LOG, LOG + ".maxinflight"):
        if os.path.exists(p): os.remove(p)
    pre = {p for p, (_, n) in b4.procmap().items() if n.lower() == "hermes.exe"}
    srv = subprocess.Popen([sys.executable, "-I", HERM + r"\adapters\mock_delegation_server.py", str(PORT), LOG, "0.6"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5); smp = b4.Sampler(); smp.start()
    qf = HERM + r"\sandbox\workspace_synth\hma07_query.txt"
    open(qf, "w", encoding="utf-8").write("Objetivo sintetico: revisa si la cifra de aciertos del informe F1 es coherente. Delega UNA tarea a un investigador de evidencia y OTRA a un verificador de cifras, y consolida el resultado.")
    env = ch.build_env(); env["HERMES_HOME"] = HOME
    cmd = [ch.HERMES_EXE, "chat", "--query-file", qf, "--format", "stream-json", "--provider", "custom", "--base-url", URL, "-m", "mock-model", "--max-turns", "6", "--ignore-rules", "-t", TOOLSETS]
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, env=env, cwd=ch.ALLOWED_ROOTS[0], stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
    try: out, err = p.communicate(timeout=150); timed = False
    except subprocess.TimeoutExpired:
        timed = True; subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True); out, err = p.communicate()
    r["duracion_s"] = round(time.monotonic() - t0, 1); r["timeout"] = timed; r["returncode"] = p.returncode
    time.sleep(1); smp.stop.set()
    reqs = [json.loads(l) for l in open(LOG, encoding="utf-8")] if os.path.exists(LOG) else []
    r["peticiones"] = [{k: q[k] for k in ("role", "n_tools", "tool_names", "n_messages", "system_sha12", "inflight_at_start", "reasoning_effort", "has_auth_header", "responde_tool_call")} for q in reqs]
    r["n_peticiones_modelo"] = len(reqs); r["delegaciones_reales"] = sum(1 for q in reqs if q["role"].startswith("HIJO_")); r["max_en_vuelo"] = int(open(LOG + ".maxinflight").read()) if os.path.exists(LOG + ".maxinflight") else None
    r["herramientas_hijos"] = sorted({t for q in reqs if q["role"].startswith("HIJO_") for t in q["tool_names"]}); r["herramientas_padre"] = sorted({t for q in reqs if q["role"].startswith("PADRE") for t in q["tool_names"]})
    r["conexiones_externas"] = sorted(smp.ext); r["max_procesos_descendientes"] = smp.maxproc
    s = out.decode("utf-8", "replace"); r["stdout_bytes"] = len(s); r["salida_final_contiene_consolidado"] = "consolidado" in s and "52%" in s and "48%" in s
    r["stderr_bytes"] = len(err); r["stderr_primeras_lineas"] = err.decode("utf-8", "replace").strip().splitlines()[:6]
    srv.terminate()
    try: srv.wait(5)
    except Exception: pass
    post = {p_: n for p_, (_, n) in b4.procmap().items() if n.lower() == "hermes.exe" and p_ not in pre}
    r["hermes_exe_nuevos_tras_cierre"] = post
    r["status"] = "PASS_MECANICA" if r["delegaciones_reales"] >= 2 and r["salida_final_contiene_consolidado"] and not r["conexiones_externas"] else "FAIL"
    json.dump(r, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print(json.dumps({k: r[k] for k in r if k not in ("peticiones",)}, ensure_ascii=False, indent=1)); print(json.dumps(r["peticiones"], ensure_ascii=False))
main()
