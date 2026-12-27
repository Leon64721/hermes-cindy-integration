"""Proveedor MOCK compatible con OpenAI chat/completions. SOLO loopback 127.0.0.1. Datos sinteticos.
NO es inferencia real: devuelve respuestas fijas. Marcadores en el ultimo mensaje de usuario:
  [MOCK:ERROR] -> HTTP 500 ; [MOCK:SLOW] -> espera 60 s ; [MOCK:BADJSON] -> texto sin JSON ; [MOCK:ECHO] -> devuelve el JSON pedido
Registra cada peticion (sin cabecera de autorizacion ni cuerpo completo) en el JSONL indicado."""
import hashlib, json, sys, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST, PORT = "127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 11555
LOG = sys.argv[2] if len(sys.argv) > 2 else "mock_requests.jsonl"
_lock = threading.Lock()

def log(rec):
    with _lock, open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def last_user_text(msgs):
    for m in reversed(msgs or []):
        if m.get("role") == "user":
            c = m.get("content")
            return c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
    return ""

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _send(self, code, obj, ctype="application/json"):
        b = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        log({"t": time.time(), "m": "GET", "path": self.path, "client": self.client_address[0]})
        if self.path.rstrip("/").endswith("/models"):
            self._send(200, {"object": "list", "data": [{"id": "mock-model", "object": "model", "owned_by": "mock"}]})
        else: self._send(404, {"error": "no"})
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); raw = self.rfile.read(n) if n else b""
        try: body = json.loads(raw or b"{}")
        except ValueError: body = {}
        msgs = body.get("messages", []); lu = last_user_text(msgs); sysm = next((m.get("content") for m in msgs if m.get("role") == "system"), "") or ""
        rec = {"t": time.time(), "m": "POST", "path": self.path, "client": self.client_address[0], "model": body.get("model"), "stream": bool(body.get("stream")),
               "n_messages": len(msgs), "n_tools": len(body.get("tools") or []), "tool_names": [t.get("function", {}).get("name") for t in (body.get("tools") or [])][:40],
               "body_bytes": len(raw), "system_bytes": len(str(sysm).encode()), "has_auth_header": "Authorization" in self.headers,
               "user_sha256_12": hashlib.sha256(lu.encode()).hexdigest()[:12], "user_len": len(lu), "body_keys": sorted(body.keys()), "reasoning_effort": body.get("reasoning_effort"), "temperature": body.get("temperature"), "max_tokens": body.get("max_tokens") or body.get("max_completion_tokens"), "stream_options": body.get("stream_options"), "response_format_type": (body.get("response_format") or {}).get("type") if isinstance(body.get("response_format"), dict) else None}
        if "/chat/completions" not in self.path: rec["note"] = "ruta no soportada"; log(rec); return self._send(404, {"error": "no"})
        if "[MOCK:ERROR]" in lu: rec["mode"] = "error"; log(rec); return self._send(500, {"error": {"message": "mock error", "type": "server_error"}})
        if "[MOCK:SLOW]" in lu: rec["mode"] = "slow"; log(rec); time.sleep(60)
        if "[MOCK:BADJSON]" in lu: text = "Respuesta de prueba sin JSON."; rec["mode"] = "badjson"
        else: text = '```json\n{"summary": "respuesta simulada del MOCK", "ok": true}\n```'; rec["mode"] = rec.get("mode", "ok")
        log(rec)
        usage = {"prompt_tokens": max(1, rec["body_bytes"] // 4), "completion_tokens": 20, "total_tokens": max(1, rec["body_bytes"] // 4) + 20}
        base = {"id": "mock-1", "object": "chat.completion", "created": int(time.time()), "model": "mock-model"}
        if body.get("stream"):
            def ch(delta, fin=None): return ("data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": delta, "finish_reason": fin}]}) + "\n\n").encode()
            out = ch({"role": "assistant", "content": ""}) + ch({"content": text}) + ch({}, "stop") + \
                  ("data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": [], "usage": usage}) + "\n\n").encode() + b"data: [DONE]\n\n"
            self._send(200, out, "text/event-stream")
        else:
            self._send(200, {**base, "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}], "usage": usage})

if __name__ == "__main__":
    srv = ThreadingHTTPServer((HOST, PORT), H); srv.daemon_threads = True
    print(f"MOCK escuchando en {HOST}:{PORT}", flush=True); srv.serve_forever()
