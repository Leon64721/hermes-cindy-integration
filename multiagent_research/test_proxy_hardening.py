"""Pruebas de ENDURECIMIENTO del proxy (HMA-07R). Upstream FALSO propio, sin Ollama, sin Hermes, sin red externa. Complementan las 16 de test_proxy.py (que se conservan)."""
import http.client, json, os, socket, subprocess, sys, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__)); PROXY = os.path.join(HERE, "..", "adapters", "inference_proxy.py"); MODEL = "qwen3.5:9b"; DIG = "a" * 64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _ports; UP, DECOY = _ports.free_port(), _ports.free_port(); ST = {"mode": "ok", "digest": DIG, "resp_model": MODEL}; DEC = {"n": 0}; TMP = tempfile.mkdtemp(prefix="proxyhard_")
class Up(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _send(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._send(200, {"models": [{"name": MODEL, "digest": ST["digest"]}]})
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); body = json.loads(self.rfile.read(n) or b"{}")
        if ST["mode"] == "slow":
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
            for i in range(8):
                b = ('data: {"model":"%s","choices":[{"delta":{"content":"x"}}]}\n\n' % ST["resp_model"]).encode(); self.wfile.write(f"{len(b):x}\r\n".encode() + b + b"\r\n"); self.wfile.flush(); time.sleep(0.5)
            self.wfile.write(b"0\r\n\r\n"); return
        self._send(200, {"model": ST["resp_model"], "choices": [{"message": {"content": "ok"}}], "usage": {"prompt_tokens": 5, "completion_tokens": 3}})
class Decoy(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self): DEC["n"] += 1; self.send_response(200); self.end_headers()
    do_POST = do_GET
def serve(cls, port): s = ThreadingHTTPServer(("127.0.0.1", port), cls); s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); return s
def start(i, wait=True, **kw):
    port = _ports.port_for(i); log = f"{TMP}\\p{i}.jsonl"; st = kw.pop("state", f"{TMP}\\p{i}.json"); cf = f"{TMP}\\p{i}.cancel"
    a = [sys.executable, "-I", PROXY, "--listen-port", str(port), "--upstream-port", str(UP), "--model", MODEL, "--exp", f"H{i}", "--log", log, "--state", st, "--cancel-file", cf]
    for k, v in kw.items(): a += [f"--{k.replace('_', '-')}", str(v)]
    p = subprocess.Popen(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if wait:
        for _ in range(60):
            if p.poll() is not None: break
            try: socket.create_connection(("127.0.0.1", port), 0.2).close(); break
            except OSError: time.sleep(0.1)
    return p, port, log, st, cf
def post(port, body, timeout=15):
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout); c.request("POST", "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"}); r = c.getresponse(); d = r.read(); c.close(); return r.status, d
    except Exception as e: return type(e).__name__, b""
CHAT = {"model": MODEL, "messages": [{"role": "user", "content": "hola"}]}
def recs(log): time.sleep(0.6); return [json.loads(l) for l in open(log, encoding="utf-8")] if os.path.exists(log) else []
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.s1 = serve(Up, UP); cls.s2 = serve(Decoy, DECOY)
    @classmethod
    def tearDownClass(cls): cls.s1.shutdown(); cls.s2.shutdown()
    def setUp(self): ST.update(mode="ok", digest=DIG, resp_model=MODEL); self.procs = []
    def tearDown(self):
        for p in self.procs:
            if p.poll() is None: p.kill()
            p.wait(5)
    def S(self, *a, **k): r = start(*a, **k); self.procs.append(r[0]); return r
    def test_estado_sucio_no_reinicia_el_presupuesto(self):
        st = f"{TMP}\\sucio.json"; open(st, "w").write(json.dumps({"exp": "X", "inference_consumidas": 2, "inference_max": 8, "estado": "activo"}))
        p, *_ = self.S(1, state=st); p.wait(10); self.assertEqual(p.returncode, 3); self.assertEqual(json.load(open(st))["inference_consumidas"], 2)
    def test_terminacion_inesperada_deja_estado_activo_y_no_se_reinicia(self):
        p, port, log, st, cf = self.S(2, max_inference=8)
        for _ in range(2): self.assertEqual(post(port, CHAT)[0], 200)
        time.sleep(0.5); p.kill(); p.wait(5); d = json.load(open(st)); self.assertEqual((d["inference_consumidas"], d["estado"]), (2, "activo"))
        p2, *_ = self.S(2, state=st, max_inference=8); p2.wait(10); self.assertEqual(p2.returncode, 3); self.assertEqual(json.load(open(st))["inference_consumidas"], 2)
    def test_digest_incorrecto_rechaza_el_arranque_y_correcto_arranca(self):
        p, *_ = self.S(3, digest="b" * 64); p.wait(10); self.assertEqual(p.returncode, 5)
        p2, port, *_ = self.S(4, digest=DIG); self.assertIsNone(p2.poll()); self.assertEqual(post(port, CHAT)[0], 200)
    def test_pid_del_upstream_ajeno_rechaza(self):
        p, *_ = self.S(5, upstream_pid=999999); p.wait(10); self.assertEqual(p.returncode, 4)
        p2, port, *_ = self.S(6, upstream_pid=os.getpid()); self.assertIsNone(p2.poll())
    def test_modelo_de_la_respuesta_distinto_cancela_el_experimento(self):
        ST["resp_model"] = "otro-modelo:1b"; p, port, log, st, cf = self.S(7); s1, _ = post(port, dict(CHAT, stream=True)); time.sleep(0.8)
        self.assertEqual(post(port, CHAT)[0], 503); r = recs(log); self.assertTrue(any(x["estado"] == "modelo_de_respuesta_distinto" for x in r)); self.assertEqual(json.load(open(st))["causa_cancelacion"], "modelo_de_respuesta_distinto")
    def test_fallo_al_guardar_estado_detiene_de_forma_segura(self):
        p, port, log, st, cf = self.S(8); os.makedirs(st + ".tmp", exist_ok=True)   # el siguiente save() fallara
        post(port, CHAT); time.sleep(0.5); self.assertEqual(post(port, CHAT)[0], 503, "tras perder la integridad del contador no se atiende nada")
    def test_fallo_al_escribir_evidencia_detiene_de_forma_segura(self):
        p, port, log, st, cf = self.S(9); post(port, CHAT); time.sleep(0.5); p.kill(); p.wait(5)
        p, port, log, st, cf = self.S(10); open(log, "w").close(); os.remove(log); os.makedirs(log)   # el log pasa a ser un directorio
        post(port, CHAT); time.sleep(0.5); self.assertEqual(post(port, CHAT)[0], 503)
    def test_cancelacion_de_una_solicitud_en_cola_y_de_la_activa(self):
        ST["mode"] = "slow"; p, port, log, st, cf = self.S(11, max_inference=8); out = {}
        t1 = threading.Thread(target=lambda: out.__setitem__("a", post(port, dict(CHAT, stream=True)))); t1.start(); time.sleep(0.8)
        t2 = threading.Thread(target=lambda: out.__setitem__("b", post(port, dict(CHAT, stream=True)))); t2.start(); time.sleep(0.8)
        open(cf, "w").write("x"); t0 = time.monotonic(); t2.join(8); t1.join(8); self.assertLess(time.monotonic() - t0, 6)
        r = recs(log); est = [x["estado"] for x in r if x.get("clase") == "inferencia"]; self.assertIn("cancelada_en_cola", est); self.assertIn("cancelada_en_curso", est)
        self.assertEqual(out["b"][0], 503)
    def test_cierre_ordenado_marca_cerrado_y_termina_el_proceso(self):
        p, port, log, st, cf = self.S(12); post(port, CHAT); open(cf, "w").write("x"); post(port, CHAT); p.wait(15); self.assertEqual(p.returncode, 0); self.assertEqual(json.load(open(st))["estado"], "cerrado")
    def test_si_el_proxy_desaparece_no_hay_continuacion_directa(self):
        p, port, *_ = self.S(13); self.assertEqual(post(port, CHAT)[0], 200); p.kill(); p.wait(5); n0 = DEC["n"]
        r = post(port, CHAT); self.assertNotEqual(r[0], 200); self.assertEqual(DEC["n"], n0, "ningun servicio alternativo recibio trafico")
    def test_herramienta_no_autorizada_se_rechaza_y_cancela(self):
        p, port, log, st, cf = self.S(14, allowed_tools="delegate_task"); tool = lambda n: {"type": "function", "function": {"name": n}}
        self.assertEqual(post(port, dict(CHAT, tools=[tool("delegate_task")]))[0], 200); self.assertEqual(post(port, dict(CHAT))[0], 200)
        self.assertEqual(post(port, dict(CHAT, tools=[tool("delegate_task"), tool("terminal")]))[0], 403); time.sleep(0.5)
        d = json.load(open(st)); self.assertEqual((d["causa_cancelacion"], d["inference_consumidas"]), ("herramienta_no_autorizada", 2)); self.assertEqual(post(port, CHAT)[0], 503)
        self.assertTrue(any(x["estado"] == "herramienta_no_autorizada" and "terminal" in x["causa"] and "contenido" not in json.dumps(x) for x in recs(log)))
    def test_el_proceso_proxy_no_tiene_destino_variable(self):
        src = open(PROXY, encoding="utf-8").read(); self.assertNotIn("Host\"]", src.replace('"Host": f"{UP[0]}:{UP[1]}"', "")); self.assertIn("HOST = \"127.0.0.1\"", src)
if __name__ == "__main__": unittest.main(verbosity=1)
