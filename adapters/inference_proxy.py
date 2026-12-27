"""PROXY CONTADOR DE INFERENCIA (HMA). Solo biblioteca estandar. NO es un proxy general ni aislamiento de red.
- Escucha SOLO en 127.0.0.1. Destino FIJO: 127.0.0.1:<upstream-port> (argumento del lanzador, nunca del cliente ni del modelo).
- Solo el modelo indicado en --model. Lista cerrada de rutas. Sin fallback, sin redirecciones, sin credenciales reenviadas (Authorization se descarta).
- Presupuesto global de inferencias consumido ANTES de reenviar; fallidas y reintentos tambien consumen. Una inferencia a la vez (semaforo).
- Plazo total (--deadline-s) y cancelacion por archivo (--cancel-file). No registra cuerpos ni cabeceras.
Uso: python -I inference_proxy.py --listen-port P --upstream-port U --model M --exp ID --log LOG.jsonl --state STATE.json [--max-inference 8 --max-probes 6 --max-meta 30 --max-violations 5 --deadline-s 1200 --cancel-file F]"""
import argparse, http.client, json, os, re, socket, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ap = argparse.ArgumentParser()
ap.add_argument("--listen-port", type=int, required=True); ap.add_argument("--upstream-port", type=int, required=True); ap.add_argument("--model", required=True)
ap.add_argument("--exp", required=True); ap.add_argument("--log", required=True); ap.add_argument("--state", required=True)
ap.add_argument("--max-inference", type=int, default=8); ap.add_argument("--max-probes", type=int, default=6); ap.add_argument("--max-meta", type=int, default=30)
ap.add_argument("--max-violations", type=int, default=5); ap.add_argument("--deadline-s", type=float, default=1200.0); ap.add_argument("--cancel-file", default="")
A = ap.parse_args()
HOST = "127.0.0.1"; UP = (HOST, A.upstream_port); T0 = time.monotonic(); LOCK = threading.Lock(); SEM = threading.Semaphore(1)
S = {"exp": A.exp, "inference_consumidas": 0, "inference_max": A.max_inference, "probes": 0, "meta": 0, "violaciones": 0, "rechazadas_presupuesto": 0, "rechazadas_plazo_o_cancelacion": 0,
     "en_espera_max": 0, "ejecutando_max": 0, "_espera": 0, "_ejec": 0, "cancelado": False, "causa_cancelacion": "", "req": 0, "inicio": time.strftime("%Y-%m-%dT%H:%M:%S")}
META = {("GET", "/v1/models"), ("GET", "/api/v1/models"), ("GET", "/api/tags"), ("GET", "/api/version"), ("GET", "/version"), ("GET", "/props"), ("GET", "/v1/props"), ("POST", "/api/show")}; INFER = ("POST", "/v1/chat/completions")   # GET = sondeos de metadatos de solo lectura que Hermes hace al arrancar
def save():
    d = {k: v for k, v in S.items() if not k.startswith("_")}; d["transcurrido_s"] = round(time.monotonic() - T0, 1)
    tmp = A.state + ".tmp"; open(tmp, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False)); os.replace(tmp, A.state)
def log(rec):
    with LOCK, open(A.log, "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
def expired(): return time.monotonic() - T0 > A.deadline_s
def cancelled():
    if S["cancelado"]: return True
    if A.cancel_file and os.path.exists(A.cancel_file): S["cancelado"] = True; S["causa_cancelacion"] = "archivo_de_cancelacion"; return True
    return False
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def log_message(self, *a): pass
    def _reply(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def _record(self, rid, cls, status, t0, model, ti=None, to=None, cause=""):
        log({"exp": A.exp, "req_id": rid, "t": time.strftime("%H:%M:%S"), "dur_s": round(time.monotonic() - t0, 2), "clase": cls, "modelo": model, "estado": status,
             "tokens_in": ti, "tokens_out": to, "inferencia_acumulada": S["inference_consumidas"], "ejecutando_max": S["ejecutando_max"], "en_espera_max": S["en_espera_max"], "causa": cause}); save()
    def do_GET(self): self._handle("GET")
    def do_POST(self): self._handle("POST")
    def _handle(self, method):
        t0 = time.monotonic()
        with LOCK: S["req"] += 1; rid = S["req"]
        path = self.path.split("?")[0]; key = (method, path); n = int(self.headers.get("Content-Length") or 0)
        if n > 8_000_000: return self._reply(413, {"error": "cuerpo demasiado grande"})
        raw = self.rfile.read(n) if n else b""
        try: body = json.loads(raw) if raw else {}
        except ValueError: body = {}
        model = (body.get("model") or body.get("name")) if isinstance(body, dict) else None
        if key not in META and key != INFER:
            with LOCK: S["violaciones"] += 1
            self._record(rid, "violacion", "ruta_no_autorizada", t0, model, cause=f"{method} {path}"[:80])
            return self._reply(403, {"error": "ruta no autorizada por el proxy"})
        if method == "POST" and model != A.model:
            with LOCK: S["violaciones"] += 1
            self._record(rid, "violacion", "modelo_no_autorizado", t0, str(model)[:40], cause=f"modelo {method} {path}"[:80])
            return self._reply(403, {"error": "modelo no autorizado"})
        if S["violaciones"] > A.max_violations and not S["cancelado"]:
            S["cancelado"] = True; S["causa_cancelacion"] = "demasiadas_violaciones"; save()
        if cancelled() or expired():
            if expired() and not S["cancelado"]: S["cancelado"] = True; S["causa_cancelacion"] = "plazo_agotado"
            with LOCK: S["rechazadas_plazo_o_cancelacion"] += 1
            self._record(rid, "rechazada", "cancelado_o_plazo", t0, model, cause=S["causa_cancelacion"]); return self._reply(503, {"error": "experimento cancelado o plazo agotado"})
        msgs = body.get("messages") if isinstance(body, dict) else None
        if key == INFER and msgs: cls = "inferencia"
        elif key == INFER: cls = "probe"
        else: cls = "meta"
        with LOCK:
            if cls == "inferencia":
                if S["inference_consumidas"] >= A.max_inference:
                    S["rechazadas_presupuesto"] += 1; over = True
                else: S["inference_consumidas"] += 1; over = False; S["_espera"] += 1; S["en_espera_max"] = max(S["en_espera_max"], S["_espera"])
            elif cls == "probe":
                over = S["probes"] >= A.max_probes; S["probes"] += (0 if over else 1); S["rechazadas_presupuesto"] += (1 if over else 0)
            else:
                over = S["meta"] >= A.max_meta; S["meta"] += (0 if over else 1); S["rechazadas_presupuesto"] += (1 if over else 0)
        if over:
            self._record(rid, cls, "rechazada_presupuesto", t0, model, cause="presupuesto_agotado"); return self._reply(429, {"error": "presupuesto del experimento agotado"})
        if cls == "inferencia": SEM.acquire()   # una inferencia simultanea
        try:
            if cls == "inferencia":
                with LOCK: S["_espera"] -= 1; S["_ejec"] += 1; S["ejecutando_max"] = max(S["ejecutando_max"], S["_ejec"])
            self._forward(method, path, raw, cls, rid, t0, model)
        finally:
            if cls == "inferencia":
                with LOCK: S["_ejec"] -= 1
                SEM.release()
    def _forward(self, method, path, raw, cls, rid, t0, model):
        status = "ok"; ti = to = None; tail = b""; cause = ""
        try:
            c = http.client.HTTPConnection(*UP, timeout=5)
            c.request(method, path, body=raw if method == "POST" else None, headers={"Content-Type": "application/json", "Host": f"{UP[0]}:{UP[1]}"})
            r = c.getresponse(); self.send_response(r.status); self.send_header("Content-Type", r.getheader("Content-Type") or "application/json"); self.send_header("Connection", "close"); self.end_headers()
            while True:
                if cancelled() or expired():
                    status = "cancelada_en_curso"; cause = S["causa_cancelacion"] or "plazo_agotado"; S["cancelado"] = True; S["causa_cancelacion"] = cause; break
                try: chunk = r.read1(65536)
                except socket.timeout: continue
                except (http.client.IncompleteRead, ConnectionError, OSError): status = "respuesta_interrumpida"; break
                if not chunk: break
                tail = (tail + chunk)[-8192:]
                try: self.wfile.write(chunk); self.wfile.flush()
                except OSError: status = "cliente_desconectado"; break
            if status == "ok" and r.status >= 400: status = f"http_{r.status}"
            m_in = re.findall(rb'"prompt_tokens"\s*:\s*(\d+)', tail); m_out = re.findall(rb'"completion_tokens"\s*:\s*(\d+)', tail)
            ti = int(m_in[-1]) if m_in else None; to = int(m_out[-1]) if m_out else None
            c.close()
        except Exception as e:
            status = "upstream_no_disponible"; cause = type(e).__name__
            try: self._reply(502, {"error": "upstream no disponible"})
            except OSError: pass
        self._record(rid, cls, status, t0, model, ti, to, cause)
if __name__ == "__main__":
    srv = ThreadingHTTPServer((HOST, A.listen_port), H); srv.daemon_threads = True; save()
    print(f"PROXY {A.exp} {HOST}:{A.listen_port} -> {UP[0]}:{UP[1]} modelo={A.model} presupuesto={A.max_inference} plazo={A.deadline_s}s", flush=True)
    def reaper():
        while True:
            time.sleep(1)
            if time.monotonic() - T0 > A.deadline_s + 30: os._exit(0)
    threading.Thread(target=reaper, daemon=True).start(); srv.serve_forever()
