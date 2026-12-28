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
ap.add_argument("--allowed-tools", default=None, help="coma-separada; si se indica, una inferencia cuyo cuerpo anuncie otra herramienta se RECHAZA y cancela el experimento"); ap.add_argument("--digest", default=""); ap.add_argument("--strict", action="store_true", help="HMA-08: exige --digest, --upstream-pid y --allowed-tools; si falta alguno el proxy NO arranca"); ap.add_argument("--close-file", default=None, help="si existe: cierre ordenado NORMAL (rechaza peticiones nuevas, espera a las activas, estado=cerrado, termina)"); ap.add_argument("--upstream-pid", type=int, default=0); ap.add_argument("--max-violations", type=int, default=5); ap.add_argument("--deadline-s", type=float, default=1200.0); ap.add_argument("--cancel-file", default="")
A = ap.parse_args()
HOST = "127.0.0.1"; UP = (HOST, A.upstream_port); T0 = time.monotonic(); LOCK = threading.Lock(); SEM = threading.Semaphore(1)
S = {"exp": A.exp, "inference_consumidas": 0, "inference_max": A.max_inference, "probes": 0, "meta": 0, "violaciones": 0, "rechazadas_presupuesto": 0, "rechazadas_plazo_o_cancelacion": 0,
     "en_espera_max": 0, "ejecutando_max": 0, "_espera": 0, "_ejec": 0, "cancelado": False, "causa_cancelacion": "", "estado": "activo", "req": 0, "inicio": time.strftime("%Y-%m-%dT%H:%M:%S"), "controles": {"strict": bool(A.strict), "digest": bool(A.digest), "upstream_pid": bool(A.upstream_pid), "allowed_tools": bool((A.allowed_tools or "").strip())}}
META = {("GET", "/v1/models"), ("GET", "/api/v1/models"), ("GET", "/api/tags"), ("GET", "/api/version"), ("GET", "/version"), ("GET", "/props"), ("GET", "/v1/props"), ("POST", "/api/show")}; INFER = ("POST", "/v1/chat/completions")   # GET = sondeos de metadatos de solo lectura que Hermes hace al arrancar
FAILSAFE = {"on": False}
def _failsafe(cause):
    FAILSAFE["on"] = True
    if not S["cancelado"]: S["cancelado"] = True; S["causa_cancelacion"] = cause
SAVE_LOCK = threading.Lock()
def save():
    """Guarda el estado de forma atomica. Un lector concurrente (vigilante, verificador) puede impedir un instante el os.replace en Windows (PermissionError TRANSITORIO): se reintenta de forma acotada (12 x 40 ms).
    Un fallo que persiste (disco lleno, ruta invalida, permisos) sigue activando la detencion segura: la integridad del contador se considera perdida."""
    with SAVE_LOCK:
        d = {k: v for k, v in S.items() if not k.startswith("_")}; d["transcurrido_s"] = round(time.monotonic() - T0, 1)
        try:
            tmp = A.state + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f: f.write(json.dumps(d, ensure_ascii=False)); f.flush(); os.fsync(f.fileno())
            for _ in range(12):
                try: os.replace(tmp, A.state); return
                except PermissionError: time.sleep(0.04)
            _failsafe("fallo_al_guardar_estado")
        except Exception: _failsafe("fallo_al_guardar_estado")   # integridad del contador perdida: detener de forma segura
def log(rec):
    try:
        with LOCK, open(A.log, "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception: _failsafe("fallo_al_escribir_evidencia")
def expired(): return time.monotonic() - T0 > A.deadline_s
def closing(): return bool(A.close_file) and os.path.exists(A.close_file)
def cancelled():
    if S["cancelado"] or FAILSAFE["on"]: return True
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
        if closing():
            with LOCK: S["rechazadas_plazo_o_cancelacion"] += 1
            self._record(rid, "rechazada", "cierre_solicitado", t0, model, cause="cierre_ordenado"); return self._reply(503, {"error": "cierre ordenado solicitado por el lanzador"})
        if key == INFER and A.allowed_tools is not None and isinstance(body, dict):
            allowed = {x for x in A.allowed_tools.split(",") if x}; names = []
            for t_ in (body.get("tools") or []):
                try: names.append(t_["function"]["name"])
                except Exception: names.append("?")
            extra = sorted(set(names) - allowed)
            if extra:   # herramienta no autorizada anunciada al modelo: violacion de seguridad -> se cancela el experimento (solo se registran los NOMBRES)
                with LOCK: S["violaciones"] += 1; S["cancelado"] = True; S["causa_cancelacion"] = "herramienta_no_autorizada"
                self._record(rid, "violacion", "herramienta_no_autorizada", t0, model, cause=",".join(extra)[:80]); return self._reply(403, {"error": "herramienta no autorizada"})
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
        if cls == "inferencia":
            while not SEM.acquire(timeout=0.5):   # una inferencia simultanea; la espera en cola es CANCELABLE
                if cancelled() or expired():
                    if expired() and not S["cancelado"]: S["cancelado"] = True; S["causa_cancelacion"] = "plazo_agotado"
                    with LOCK: S["_espera"] -= 1; S["rechazadas_plazo_o_cancelacion"] += 1
                    self._record(rid, cls, "cancelada_en_cola", t0, model, cause=S["causa_cancelacion"]); return self._reply(503, {"error": "cancelada mientras esperaba turno"})
            if cancelled() or expired():   # se libero el turno pero el experimento ya esta cancelado: NO se envia al modelo
                with LOCK: S["_espera"] -= 1; S["rechazadas_plazo_o_cancelacion"] += 1
                SEM.release(); self._record(rid, cls, "cancelada_en_cola", t0, model, cause=S["causa_cancelacion"] or "plazo_agotado"); return self._reply(503, {"error": "cancelada antes de enviarse"})
        try:
            if cls == "inferencia":
                with LOCK: S["_espera"] -= 1; S["_ejec"] += 1; S["ejecutando_max"] = max(S["ejecutando_max"], S["_ejec"])
            self._forward(method, path, raw, cls, rid, t0, model)
        finally:
            if cls == "inferencia":
                with LOCK: S["_ejec"] -= 1
                SEM.release()
    def _forward(self, method, path, raw, cls, rid, t0, model):
        status = "ok"; ti = to = None; tail = b""; cause = ""; seen_model = None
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
                if cls == "inferencia" and not seen_model:
                    mm = re.search(rb'"model"\s*:\s*"([^"]+)"', chunk)
                    if mm: seen_model = mm.group(1).decode("utf-8", "replace")
                    if mm and seen_model != A.model:
                        status = "modelo_de_respuesta_distinto"; cause = f"{seen_model[:40]}"; S["cancelado"] = True; S["causa_cancelacion"] = "modelo_de_respuesta_distinto"; break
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
def netstat_listener(port):
    import subprocess
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, encoding="mbcs", errors="replace").stdout
    for l in out.splitlines():
        m = re.match(r"\s*TCP\s+127\.0\.0\.1:%d\s+\S+\s+LISTENING\s+(\d+)" % port, l)
        if m: return int(m.group(1))
def startup_checks():
    if A.strict:
        faltan = [n for n, v in (("--digest", A.digest), ("--upstream-pid", A.upstream_pid), ("--allowed-tools", (A.allowed_tools or "").strip())) if not v]
        if faltan: print("RECHAZADO: modo estricto sin " + ", ".join(faltan), flush=True); sys.exit(6)
    """Falla CERRADO: sin estado sucio previo (no se reinicia el presupuesto), identidad del upstream y digest completo del modelo."""
    if os.path.exists(A.state):
        try: prev = json.load(open(A.state, encoding="utf-8"))
        except Exception: prev = {"estado": "ilegible"}
        if prev.get("estado") != "cerrado": print(f"RECHAZADO: estado previo '{prev.get('estado')}' sin cierre ordenado; no se reinicia el presupuesto (archivar manualmente)", flush=True); sys.exit(3)
    if A.upstream_pid and netstat_listener(A.upstream_port) != A.upstream_pid: print("RECHAZADO: el puerto upstream no pertenece al proceso Ollama autorizado", flush=True); sys.exit(4)
    if A.digest:
        try:
            c = http.client.HTTPConnection(*UP, timeout=5); c.request("GET", "/api/tags"); tags = json.loads(c.getresponse().read()); c.close()
            dg = [m.get("digest") for m in tags.get("models", []) if m.get("name") == A.model]
        except Exception: dg = []
        if dg != [A.digest]: print("RECHAZADO: digest del modelo no coincide con el aprobado", flush=True); sys.exit(5)
def closer():
    """Cierre ordenado: tras cancelacion/plazo, cuando no hay peticiones en curso ni en cola, marca estado 'cerrado' y termina el proceso."""
    t_c = None
    while True:
        time.sleep(0.5)
        if (cancelled() or expired() or closing()) and t_c is None: t_c = time.monotonic(); S["estado"] = "cerrando"; save()
        if t_c is not None and time.monotonic() - t_c > (1 if (closing() and not cancelled() and not expired()) else 5) and S["_ejec"] == 0 and S["_espera"] == 0:
            S["estado"] = "cerrado"; save(); os._exit(0)
if __name__ == "__main__":
    startup_checks()
    srv = ThreadingHTTPServer((HOST, A.listen_port), H); srv.daemon_threads = True; save(); threading.Thread(target=closer, daemon=True).start()
    print(f"PROXY {A.exp} {HOST}:{A.listen_port} -> {UP[0]}:{UP[1]} modelo={A.model} presupuesto={A.max_inference} plazo={A.deadline_s}s", flush=True)
    def reaper():
        while True:
            time.sleep(1)
            if time.monotonic() - T0 > A.deadline_s + 30:
                S["estado"] = "cerrado"; S["_ejec"] = S["_espera"] = 0; save(); os._exit(0)
    threading.Thread(target=reaper, daemon=True).start(); srv.serve_forever()
