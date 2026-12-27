"""B05 - mide lo que Hermes REALMENTE envia al proveedor (MOCK local) para distintos perfiles de arranque.
Mide bytes y numero de herramientas del cuerpo de la peticion; tokens estimados = bytes/4 (ESTIMADO, no medido).
Uso: python b05_probe.py <nombre_variante> [args extra de hermes...]  (una variante por ejecucion; escribe benchmarks/b05_<nombre>.json)"""
import ctypes, json, os, subprocess, sys, time, uuid
sys.path.insert(0, os.path.dirname(__file__))
import cindy_hermes as ch
HERM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); PORT = 11555; URL = f"http://127.0.0.1:{PORT}/v1"
if ctypes.windll.shell32.IsUserAnAdmin(): print("BLOCKED admin"); sys.exit(2)
name, extra = sys.argv[1], sys.argv[2:]
log = HERM + rf"\benchmarks\b05_{name}_mock.jsonl"
if os.path.exists(log): os.remove(log)
srv = subprocess.Popen([sys.executable, "-I", HERM + r"\adapters\mock_openai_server.py", str(PORT), log], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.5)
res = {"variante": name, "extra_args": extra, "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "nota": "MOCK: mide la solicitud enviada, no inferencia"}
try:
    q = HERM + rf"\sandbox\tmp\b05_{name}_{uuid.uuid4().hex[:6]}.txt"; open(q, "w", encoding="utf-8").write("Prueba sintetica de medicion. Devuelve el JSON pedido. [MOCK:ECHO]")
    cmd = [ch.HERMES_EXE, "chat", "--query-file", q, "--format", "stream-json", "--provider", "custom", "--base-url", URL, "-m", "mock-model", "--max-turns", "2", "--ignore-rules"] + extra
    t0 = time.time(); p = subprocess.run(cmd, env=ch.build_env(), cwd=ch.ALLOWED_ROOTS[0], capture_output=True, timeout=120, stdin=subprocess.DEVNULL); res["tiempo_total_s"] = round(time.time() - t0, 2)
    res["rc"] = p.returncode; res["stderr_cabecera"] = p.stderr.decode("utf-8", "replace")[:300]
    ev = [json.loads(l) for l in p.stdout.decode("utf-8", "replace").splitlines() if l.strip().startswith("{")]
    r = next((e for e in reversed(ev) if e.get("type") == "result"), {}); res["error_hermes"] = r.get("error"); res["texto_ok"] = bool(r.get("text"))
finally:
    time.sleep(0.5); srv.terminate()
    try: srv.wait(5)
    except Exception: srv.kill()
reqs = [json.loads(l) for l in open(log, encoding="utf-8")] if os.path.exists(log) else []
posts = [r for r in reqs if r["m"] == "POST" and "/chat/completions" in r["path"]]
if posts:
    f = posts[0]; res.update({"herramientas": f["n_tools"], "nombres_herramientas": f["tool_names"], "bytes_sistema": f["system_bytes"], "bytes_cuerpo": f["body_bytes"],
        "bytes_definiciones_aprox": f["body_bytes"] - f["system_bytes"] - f["user_len"], "tokens_estimados_cuerpo": f["body_bytes"] // 4, "peticiones_chat": len(posts)})
json.dump(res, open(HERM + rf"\benchmarks\b05_{name}.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(name, {k: res.get(k) for k in ("rc", "herramientas", "bytes_sistema", "bytes_cuerpo", "tiempo_total_s", "error_hermes")})
