"""MOCK de DELEGACION (HMA-07). Solo loopback, datos sinteticos, NO es inferencia real.
Guion: el padre (peticion que anuncia delegate_task y aun sin resultados de herramienta) responde con una llamada real a delegate_task
con 2 tareas ([ROL:EVIDENCIA] y [ROL:CIFRAS]); los hijos responden texto segun su rol; el padre, ya con resultados, consolida.
Registra por peticion las herramientas ANUNCIADAS, el rol detectado y la concurrencia en vuelo. No registra cabeceras de autorizacion."""
import hashlib, json, sys, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HOST, PORT = "127.0.0.1", int(sys.argv[1]); LOG = sys.argv[2]; DELAY = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
_lock = threading.Lock(); _inflight = {"n": 0, "max": 0}
def log(rec):
    with _lock, open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
def texts(msgs):
    out = []
    for m in msgs or []:
        c = m.get("content"); out.append(c if isinstance(c, str) else json.dumps(c, ensure_ascii=False))
    return "\n".join(out)
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _send(self, code, b, ctype="application/json"):
        b = b if isinstance(b, bytes) else json.dumps(b).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"): self._send(200, {"object": "list", "data": [{"id": "mock-model", "object": "model"}]})
        else: self._send(404, {"error": "no"})
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); raw = self.rfile.read(n) if n else b""
        try: body = json.loads(raw or b"{}")
        except ValueError: body = {}
        msgs = body.get("messages", []); allt = texts(msgs); tools = [t.get("function", {}).get("name") for t in (body.get("tools") or [])]
        has_tool_result = any(m.get("role") == "tool" for m in msgs)
        sysm = next((m.get("content") for m in msgs if m.get("role") == "system"), "") or ""
        with _lock: _inflight["n"] += 1; _inflight["max"] = max(_inflight["max"], _inflight["n"]); cur = _inflight["n"]
        try:
            if "delegate_task" in tools and not has_tool_result: role = "PADRE_PLAN"
            elif "delegate_task" in tools: role = "PADRE_CONSOLIDA"
            elif "[ROL:EVIDENCIA]" in allt: role = "HIJO_EVIDENCIA"
            elif "[ROL:CIFRAS]" in allt: role = "HIJO_CIFRAS"
            else: role = "META_POST" if "/chat/completions" not in self.path else "OTRO"
            rec = {"t": time.time(), "path": self.path, "role": role, "model": body.get("model"), "stream": bool(body.get("stream")), "n_tools": len(tools), "tool_names": tools,
                   "n_messages": len(msgs), "system_sha12": hashlib.sha256(str(sysm).encode()).hexdigest()[:12], "system_bytes": len(str(sysm).encode()), "has_auth_header": "Authorization" in self.headers,
                   "inflight_at_start": cur, "reasoning_effort": body.get("reasoning_effort"), "body_keys": sorted(body.keys()), "response_format_type": (body.get("response_format") or {}).get("type") if isinstance(body.get("response_format"), dict) else None, "n_tool_msgs": sum(1 for m in msgs if m.get("role") == "tool")}
            time.sleep(DELAY)
            call = None
            if role == "PADRE_PLAN":
                call = {"tasks": [{"goal": "[ROL:EVIDENCIA] Localiza en el contexto la cifra de rentabilidad del informe sintetico y cita el fragmento.", "context": "Informe sintetico F1: 'La estrategia ganó el 52% de las operaciones.'"},
                                  {"goal": "[ROL:CIFRAS] Recalcula el porcentaje de aciertos con los datos dados.", "context": "Datos sinteticos: 48 operaciones ganadoras de 100."}]}
                text = ""
            elif role == "HIJO_EVIDENCIA": text = "EVIDENCIA: el informe afirma 52% de operaciones ganadoras (fragmento F1)."
            elif role == "HIJO_CIFRAS": text = "CIFRAS: 48 de 100 es 48%, no 52%."
            elif role == "PADRE_CONSOLIDA":
                tool_txt = "\n".join(str(m.get("content")) for m in msgs if m.get("role") == "tool")
                text = json.dumps({"consolidado": "contradiccion entre 52% (informe) y 48% (recalculo)", "evidencia_visto": "EVIDENCIA" in tool_txt, "cifras_visto": "CIFRAS" in tool_txt}, ensure_ascii=False)
            else: text = "ok"
            rec["responde_tool_call"] = bool(call); log(rec)
            base = {"id": "mock-d", "created": int(time.time()), "model": "mock-model"}
            usage = {"prompt_tokens": max(1, len(raw) // 4), "completion_tokens": 20, "total_tokens": max(1, len(raw) // 4) + 20}
            def ch(delta, fin=None): return ("data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": delta, "finish_reason": fin}]}) + "\n\n").encode()
            if body.get("stream"):
                if call:
                    out = ch({"role": "assistant", "content": None, "tool_calls": [{"index": 0, "id": "call_hma07", "type": "function", "function": {"name": "delegate_task", "arguments": ""}}]}) + \
                          ch({"tool_calls": [{"index": 0, "function": {"arguments": json.dumps(call, ensure_ascii=False)}}]}) + ch({}, "tool_calls")
                else: out = ch({"role": "assistant", "content": ""}) + ch({"content": text}) + ch({}, "stop")
                out += ("data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": [], "usage": usage}) + "\n\n").encode() + b"data: [DONE]\n\n"
                self._send(200, out, "text/event-stream")
            else:
                msg = {"role": "assistant", "content": text or None}
                if call: msg["tool_calls"] = [{"id": "call_hma07", "type": "function", "function": {"name": "delegate_task", "arguments": json.dumps(call, ensure_ascii=False)}}]
                self._send(200, {**base, "object": "chat.completion", "choices": [{"index": 0, "message": msg, "finish_reason": "tool_calls" if call else "stop"}], "usage": usage})
        finally:
            with _lock: _inflight["n"] -= 1
            if self.path.endswith("/__max"): pass
if __name__ == "__main__":
    srv = ThreadingHTTPServer((HOST, PORT), H); srv.daemon_threads = True
    def dump():
        while True:
            time.sleep(0.2); open(LOG + ".maxinflight", "w").write(str(_inflight["max"]))
    threading.Thread(target=dump, daemon=True).start()
    print("MOCK-DELEGACION", HOST, PORT, flush=True); srv.serve_forever()
