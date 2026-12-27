"""Sonda de liberacion de memoria: carga qwen2.5-coder:14b (num_ctx 8192, prompt minimo), muestrea RAM
disponible cada 1 s, descarga con keep_alive=0 y sigue muestreando hasta recuperar o 90 s.
Solo loopback, un modelo, sin prefill largo. Guardian: aborta si RAM disponible < 3 GiB."""
import ctypes, http.client, json, sys, time
sys.path.insert(0, r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\benchmarks")
GIB = 1024 ** 3
class M(ctypes.Structure):
    _fields_ = [("l", ctypes.c_ulong), ("ml", ctypes.c_ulong), ("tp", ctypes.c_ulonglong), ("ap", ctypes.c_ulonglong),
                ("tpf", ctypes.c_ulonglong), ("apf", ctypes.c_ulonglong), ("tv", ctypes.c_ulonglong),
                ("av", ctypes.c_ulonglong), ("ax", ctypes.c_ulonglong)]
def av():
    m = M(); m.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.ap / GIB
def post(path, body, t=600):
    c = http.client.HTTPConnection("127.0.0.1", 11434, timeout=t)
    c.request("POST", path, json.dumps(body), {"Content-Type": "application/json"}); r = json.loads(c.getresponse().read()); c.close(); return r
def get_ps():
    c = http.client.HTTPConnection("127.0.0.1", 11434, timeout=30); c.request("GET", "/api/ps")
    r = json.loads(c.getresponse().read()); c.close(); return r.get("models", [])
M_NAME = "qwen2.5-coder:14b"
t0 = time.time(); out = []
def mark(tag): out.append((round(time.time() - t0, 1), tag, round(av(), 2), [m["name"] for m in get_ps()]))
if get_ps(): print("BLOCKED: hay un modelo residente"); sys.exit(1)
if av() < 8: print("BLOCKED: RAM < 8 GiB"); sys.exit(1)
mark("baseline")
r = post("/api/generate", {"model": M_NAME, "prompt": "Responde OK.", "stream": False, "options": {"num_ctx": 8192, "num_predict": 4}})
mark("tras_carga_y_respuesta")
print("load_s", round(r.get("load_duration", 0) / 1e9, 1), "prompt_tokens", r.get("prompt_eval_count"))
ps = get_ps(); print("ps size GiB", [round(m["size"]/GIB, 2) for m in ps], "vram", [round(m["size_vram"]/GIB, 2) for m in ps])
post("/api/generate", {"model": M_NAME, "keep_alive": 0}, 60); t_unload = time.time() - t0
mark("unload_solicitado")
base = out[0][2]
for _ in range(90):
    time.sleep(1); a = av(); out.append((round(time.time() - t0, 1), "liberando", round(a, 2), [m["name"] for m in get_ps()]))
    if a >= base - 1.0 and not out[-1][3]: break
for o in out[::6] + [out[-1]]: print(o)
print("RESUMEN: baseline %.2f GiB | minimo %.2f | caida maxima %.2f GiB | recuperado a %.2f en %.1f s tras unload" %
      (base, min(o[2] for o in out), base - min(o[2] for o in out), out[-1][2], out[-1][0] - t_unload))
