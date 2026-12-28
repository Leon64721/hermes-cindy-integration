"""Pruebas del proxy contador contra un upstream FALSO local (sin Ollama, sin Hermes, sin red externa). Resultado: PASS/FAIL por prueba -> test_proxy_resultado.json"""
import http.client, json, os, subprocess, sys, threading, time, tempfile, socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); PROXY = HERM + r"\adapters\inference_proxy.py"; TMP = tempfile.mkdtemp(prefix="proxytest_")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _ports; UPORT, DECOY = _ports.free_port(), _ports.free_port(); MODEL = "qwen3.5:9b"
ST = {"n": 0, "max": 0, "cur": 0, "mode": "ok", "lock": threading.Lock()}; DECOY_N = {"n": 0}
class Up(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def do_GET(self):
        self._send(200, {"models": [{"name": MODEL}]}) if self.path.startswith(("/v1/models", "/api/tags", "/api/version")) else self._send(404, {})
    def _send(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); body = json.loads(self.rfile.read(n) or b"{}")
        with ST["lock"]: ST["n"] += 1; ST["cur"] += 1; ST["max"] = max(ST["max"], ST["cur"])
        try:
            mode = ST["mode"]
            if mode == "500": return self._send(500, {"error": "x"})
            if not body.get("messages"): return self._send(400, {"error": "empty"})
            if body.get("stream"):
                self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
                def ch(s): b = s.encode(); self.wfile.write(f"{len(b):x}\r\n".encode() + b + b"\r\n"); self.wfile.flush()
                steps = 6 if mode == "slow" else 3
                for i in range(steps):
                    ch('data: {"choices":[{"delta":{"content":"x%d"}}]}\n\n' % i); time.sleep(0.5 if mode == "slow" else 0.05)
                    if mode == "interrupt" and i == 1: self.connection.close(); return
                ch('data: {"usage":{"prompt_tokens":11,"completion_tokens":7}}\n\n'); ch("data: [DONE]\n\n"); self.wfile.write(b"0\r\n\r\n"); self.wfile.flush()
            else:
                time.sleep(0.4 if mode == "slow" else 0.02); self._send(200, {"choices": [{"message": {"content": "ok"}}], "usage": {"prompt_tokens": 5, "completion_tokens": 3}})
        finally:
            with ST["lock"]: ST["cur"] -= 1
class Decoy(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self): DECOY_N["n"] += 1; self.send_response(200); self.end_headers()
    do_POST = do_GET
def serve(cls, port):
    s = ThreadingHTTPServer(("127.0.0.1", port), cls); s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); return s
def start_proxy(i, **kw):
    port = _ports.port_for(i); log = f"{TMP}\\p{i}.jsonl"; st = f"{TMP}\\p{i}.json"; cf = f"{TMP}\\p{i}.cancel"
    a = [sys.executable, "-I", PROXY, "--listen-port", str(port), "--upstream-port", str(kw.pop("up", UPORT)), "--model", MODEL, "--exp", f"T{i}", "--log", log, "--state", st, "--cancel-file", cf]
    for k, v in kw.items(): a += [f"--{k.replace('_', '-')}", str(v)]
    p = subprocess.Popen(a, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try: socket.create_connection(("127.0.0.1", port), 0.2).close(); break
        except OSError: time.sleep(0.1)
    return p, port, log, st, cf
def call(port, method="POST", path="/v1/chat/completions", body=None, stream=False, timeout=30):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout); b = json.dumps(body) if body is not None else None
    c.request(method, path, body=b, headers={"Content-Type": "application/json"}); r = c.getresponse(); data = r.read(); c.close(); return r.status, data
def chat(model=MODEL, stream=False): return {"model": model, "messages": [{"role": "user", "content": "hola"}], "stream": stream}
def state(st): return json.load(open(st, encoding="utf-8"))
def recs(log):
    time.sleep(0.5)  # el registro se escribe justo despues de responder
    return [json.loads(l) for l in open(log, encoding="utf-8")] if os.path.exists(log) else []
R = {}
def run(name, fn):
    try: ok, det = fn()
    except Exception as e: ok, det = False, "EXC " + repr(e)[:150]
    R[name] = {"estado": "PASS" if ok else "FAIL", "detalle": det}; print(("PASS " if ok else "FAIL "), name, "-", det)
def with_proxy(i, fn, **kw):
    p, port, log, st, cf = start_proxy(i, **kw)
    try: return fn(port, log, st, cf, p)
    finally:
        p.terminate()
        try: p.wait(5)
        except Exception: p.kill()
serve(Up, UPORT); serve(Decoy, DECOY)
def t1(port, log, st, cf, p):
    codes = [call(port, body=chat())[0] for _ in range(8)]; return codes == [200] * 8 and state(st)["inference_consumidas"] == 8, f"codigos {set(codes)} consumidas {state(st)['inference_consumidas']}"
def t2(port, log, st, cf, p):
    ST["n"] = 0; [call(port, body=chat()) for _ in range(8)]; c, _ = call(port, body=chat()); return c == 429 and ST["n"] == 8, f"novena -> {c}; el upstream recibio {ST['n']} (no la novena)"
def t3(port, log, st, cf, p):
    ST["n"] = 0; ths = [threading.Thread(target=call, args=(port,), kwargs={"body": chat()}) for _ in range(5)]; [t.start() for t in ths]; [t.join() for t in ths]; return state(st)["inference_consumidas"] == 5, "5 clientes simultaneos comparten un unico contador global"
def t4(port, log, st, cf, p):
    ST["mode"] = "slow"; ST["max"] = 0; ths = [threading.Thread(target=call, args=(port,), kwargs={"body": chat()}) for _ in range(4)]; [t.start() for t in ths]; [t.join() for t in ths]; ST["mode"] = "ok"
    s = state(st); return ST["max"] == 1 and s["ejecutando_max"] == 1 and s["en_espera_max"] >= 2, f"upstream max concurrente {ST['max']}; proxy ejecutando_max {s['ejecutando_max']}, en_espera_max {s['en_espera_max']}"
def t5(port, log, st, cf, p):
    n0 = ST["n"]; c, _ = call(port, body=chat("llama3.2:1b")); return c == 403 and ST["n"] == n0 and state(st)["inference_consumidas"] == 0, f"otro modelo -> {c}; no reenviado; presupuesto intacto"
def t6(port, log, st, cf, p):
    DECOY_N["n"] = 0; c = http.client.HTTPConnection("127.0.0.1", port, timeout=10); c.request("POST", f"http://127.0.0.1:{DECOY}/v1/chat/completions", body=json.dumps(chat()), headers={"Content-Type": "application/json", "Host": f"127.0.0.1:{DECOY}"}); r = c.getresponse(); r.read()
    c2, _ = call(port, body=chat()); return r.status == 403 and DECOY_N["n"] == 0, f"URI absoluta hacia otro destino -> {r.status}; el destino alternativo recibio {DECOY_N['n']}; la ruta normal sigue yendo al upstream fijo"
def t7(port, log, st, cf, p):
    cs = [call(port, "POST", "/api/pull", {"name": "x"})[0], call(port, "POST", "/api/generate", {"model": MODEL, "prompt": "x"})[0], call(port, "GET", "/api/ps")[0], call(port, "POST", "/v1/embeddings", {"model": MODEL})[0]]
    return cs == [403] * 4 and state(st)["violaciones"] == 4, f"/api/pull, /api/generate, /api/ps, /v1/embeddings -> {cs}"
def t8(port, log, st, cf, p):
    ST["mode"] = "slow"; t = time.monotonic(); call(port, body=chat(stream=True)); d = time.monotonic() - t; ST["mode"] = "ok"
    r = [x for x in recs(log) if x["clase"] == "inferencia"][-1]; c, _ = call(port, body=chat()); return r["estado"] == "cancelada_en_curso" and c == 503 and d < 8, f"corte por plazo a los {d:.1f}s ({r['estado']}); posterior -> {c}"
def t9(port, log, st, cf, p):
    open(cf, "w").close(); c, _ = call(port, body=chat()); return c == 503 and state(st)["cancelado"] and state(st)["causa_cancelacion"] == "archivo_de_cancelacion", f"con archivo de cancelacion -> {c}"
def t10(port, log, st, cf, p):
    ST["mode"] = "500"; c1, _ = call(port, body=chat()); ST["mode"] = "ok"; c2, _ = call(port, body=chat()); c3, _ = call(port, body=chat()); return (c1, c2, c3) == (500, 200, 429) and state(st)["inference_consumidas"] == 2, f"fallo 500, reintento 200, tercero {c3}: el fallo y el reintento consumieron (2/2)"
def t11(port, log, st, cf, p):
    ST["mode"] = "slow"; c = http.client.HTTPConnection("127.0.0.1", port, timeout=20); c.request("POST", "/v1/chat/completions", body=json.dumps(chat(stream=True)), headers={"Content-Type": "application/json"}); t = time.monotonic(); r = c.getresponse()
    first = r.read1(4096); t1_ = time.monotonic() - t; rest = r.read(); tt = time.monotonic() - t; ST["mode"] = "ok"
    rr = [x for x in recs(log) if x["clase"] == "inferencia"][-1]; ok = t1_ < tt - 1.0 and b"[DONE]" in rest and rr["tokens_in"] == 11 and rr["tokens_out"] == 7
    return ok, f"primer fragmento a {t1_:.2f}s, total {tt:.2f}s (incremental); tokens registrados {rr['tokens_in']}/{rr['tokens_out']}"
def t12(port, log, st, cf, p):
    ST["mode"] = "interrupt"; call(port, body=chat(stream=True)); ST["mode"] = "ok"; r = [x for x in recs(log) if x["clase"] == "inferencia"][-1]; return r["estado"] == "respuesta_interrumpida" and state(st)["inference_consumidas"] == 1, f"estado {r['estado']}; consumida"
def t13(port, log, st, cf, p):
    DECOY_N["n"] = 0; c, _ = call(port, body=chat()); r = [x for x in recs(log) if x["clase"] == "inferencia"][-1]; return c == 502 and r["estado"] == "upstream_no_disponible" and DECOY_N["n"] == 0 and state(st)["inference_consumidas"] == 1, f"upstream caido -> {c}; consumida; el destino alternativo recibio {DECOY_N['n']} (sin fallback)"
def t_probe(port, log, st, cf, p):
    codes = [call(port, body={"model": MODEL, "messages": []})[0] for _ in range(3)]; s = state(st); return s["inference_consumidas"] == 0 and s["probes"] == 3, f"3 solicitudes sin mensajes -> probes {s['probes']}, inferencias {s['inference_consumidas']} (no gastan presupuesto de inferencia)"
def t_meta(port, log, st, cf, p):
    cs = [call(port, "GET", "/v1/models")[0], call(port, "GET", "/api/tags")[0], call(port, "POST", "/api/show", {"model": MODEL})[0]]; return cs[0] == 200 and cs[1] == 200 and state(st)["meta"] == 3 and state(st)["inference_consumidas"] == 0, f"metadatos {cs}, contados aparte"
def t_close(port, log, st, cf, p):
    p.terminate(); p.wait(5); time.sleep(0.3)
    try: socket.create_connection(("127.0.0.1", port), 0.5).close(); return False, "el puerto sigue abierto"
    except OSError: return True, "proceso del proxy terminado y puerto liberado"
def with1(name, fn, i, **kw): run(name, lambda: with_proxy(i, fn, **kw))
with1("01_ocho_solicitudes_permitidas", t1, 1); with1("02_novena_rechazada_sin_llegar_al_upstream", t2, 2)
with1("03_contador_global_entre_clientes", t3, 3); with1("04_una_sola_inferencia_simultanea", t4, 4)
with1("05_modelo_diferente_rechazado", t5, 5); with1("06_destino_diferente_rechazado_y_sin_fallback_alternativo", t6, 6)
with1("07_endpoints_no_autorizados_rechazados", t7, 7); with1("08_timeout_controlado_en_curso", t8, 8, deadline_s=3)
with1("09_cancelacion_controlada", t9, 9); with1("10_fallos_y_reintentos_contabilizados", t10, 10, max_inference=2)
with1("11_streaming_incremental_y_tokens", t11, 11); with1("12_respuesta_interrumpida", t12, 12)
with1("13_proveedor_no_disponible_sin_fallback", t13, 13, up=_ports.free_port())
with1("14a_sondeos_sin_mensajes_no_consumen_inferencia", t_probe, 14); with1("14b_metadatos_contados_aparte", t_meta, 15)
with1("14c_cierre_del_proceso_y_puerto", t_close, 16)
fails = [k for k, v in R.items() if v["estado"] != "PASS"]
json.dump({"fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "pruebas": R, "fallos": fails, "nota": "Upstream falso local; las pruebas 16-20 (config, instalaciones, Python global, herramientas, red) requieren Hermes y se ejecutan en hma_regresion_hermes.py"}, open(HERM + r"\multiagent_research\test_proxy_resultado.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TOTAL", len(R), "FALLOS", fails); sys.exit(1 if fails else 0)
