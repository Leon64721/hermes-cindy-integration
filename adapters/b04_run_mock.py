"""B04 - Hermes REAL (CLI) contra el proveedor MOCK local. Respuestas simuladas: NO es inferencia real.
Ejecutar sin privilegios administrativos. Aborta (BLOCKED) si es admin."""
import ctypes, json, os, subprocess, sys, threading, time, uuid, re
sys.path.insert(0, os.path.dirname(__file__))
import cindy_hermes as ch

HERM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = HERM + r"\reports\B04_resultado.json"; MOCKLOG = HERM + r"\benchmarks\mock_requests.jsonl"
PORT = 11555; URL = f"http://127.0.0.1:{PORT}/v1"

def is_admin(): return bool(ctypes.windll.shell32.IsUserAnAdmin())

class PE(ctypes.Structure):
    _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong), ("th32ProcessID", ctypes.c_ulong), ("th32DefaultHeapID", ctypes.c_void_p),
                ("th32ModuleID", ctypes.c_ulong), ("cntThreads", ctypes.c_ulong), ("th32ParentProcessID", ctypes.c_ulong), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", ctypes.c_ulong), ("szExeFile", ctypes.c_char * 260)]
def procmap():
    k = ctypes.windll.kernel32; k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snap = k.CreateToolhelp32Snapshot(2, 0); pe = PE(); pe.dwSize = ctypes.sizeof(PE); m = {}
    ok = k.Process32First(ctypes.c_void_p(snap), ctypes.byref(pe))
    while ok: m[pe.th32ProcessID] = (pe.th32ParentProcessID, pe.szExeFile.decode("mbcs", "replace")); ok = k.Process32Next(ctypes.c_void_p(snap), ctypes.byref(pe))
    k.CloseHandle(ctypes.c_void_p(snap)); return m
def descendants(root, m):
    out, ch_ = set(), {root}
    while ch_:
        nxt = {p for p, (pp, _) in m.items() if pp in ch_ and p not in out and p != root}; out |= nxt; ch_ = nxt
    return out

class Sampler(threading.Thread):
    """Muestrea conexiones TCP de los descendientes de este proceso: registra destinos no loopback (llamadas externas)."""
    def __init__(self): super().__init__(daemon=True); self.stop = threading.Event(); self.ext = set(); self.loop = set(); self.seen = {}; self.maxproc = 0
    def run(self):
        me = os.getpid()
        while not self.stop.is_set():
            try:
                m = procmap(); d = descendants(me, m); self.maxproc = max(self.maxproc, len(d))
                for p in d: self.seen[p] = m[p][1]
                txt = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, encoding="mbcs", errors="replace").stdout
                for ln in txt.splitlines():
                    f = ln.split()
                    if len(f) >= 5 and f[0] == "TCP" and f[-1].isdigit() and int(f[-1]) in d:
                        rem = f[2]; host = rem.rsplit(":", 1)[0]
                        if host.startswith("127.") or host in ("[::1]", "0.0.0.0", "[::]", "*"): self.loop.add(rem)
                        else: self.ext.add(f"{rem} pid={f[-1]} {m[int(f[-1])][1]} {f[3]}")
            except Exception: pass
            time.sleep(0.25)

def task(tid, objective, timeout=60, **kw):
    t = {"task_id": tid, "project_id": "SYNTHETIC", "objective": objective, "input_files": [], "allowed_paths": [ch.ALLOWED_ROOTS[0]], "allowed_tools": [],
         "data_classification": "PUBLIC", "model": "mock-model", "timeout": timeout,
         "expected_output": {"required": {"summary": "string", "ok": "boolean"}}, "evidence_required": []}; t.update(kw); return t

def main():
    res = {"id": "B04", "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "nota": "Proveedor MOCK: respuestas simuladas, NO inferencia real", "status": "FAIL", "escenarios": {}}
    if is_admin(): res["status"] = "BLOCKED"; res["reason"] = "proceso con privilegios administrativos"; json.dump(res, open(OUT, "w"), indent=1); print("BLOCKED admin"); return 2
    if os.path.exists(MOCKLOG): os.remove(MOCKLOG)
    pre_hermes = {p for p, (_, n) in procmap().items() if n.lower() == "hermes.exe"}
    srv = subprocess.Popen([sys.executable, "-I", os.path.join(HERM, "adapters", "mock_openai_server.py"), str(PORT), MOCKLOG], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5); smp = Sampler(); smp.start(); sfx = uuid.uuid4().hex[:8]
    try:
        ad = ch.Adapter(base_url=URL)
        sc = {}
        def go(name, t, cancel_after=None):
            if cancel_after:
                ad.cancel.clear(); threading.Timer(cancel_after, ad.cancel.set).start()
            t0 = time.time(); r = ad.run(t); ad.cancel.clear()
            sc[name] = {"status": r["status"], "duration_s": r["duration"], "errors": r["errors"], "findings": r["findings"], "tools_executed": r["tools_executed"],
                        "provider_used": r["provider_used"], "model_reported": r["evidence"].get("model_reported"), "events": r["evidence"].get("events"),
                        "malformed_lines": r["evidence"].get("malformed_lines"), "rc": r["evidence"].get("return_code"), "tokens": r["evidence"].get("tokens")}
            print(name, sc[name]["status"], sc[name]["duration_s"], sc[name]["errors"], flush=True)
        go("01_ok", task(f"B04ok_{sfx}", "Prueba sintetica de integracion. Devuelve el JSON pedido. [MOCK:ECHO]"))
        go("02_json_malo", task(f"B04bad_{sfx}", "Prueba sintetica. [MOCK:BADJSON]"))
        go("03_error_proveedor", task(f"B04err_{sfx}", "Prueba sintetica. [MOCK:ERROR]", timeout=30))
        go("04_timeout", task(f"B04tmo_{sfx}", "Prueba sintetica. [MOCK:SLOW]", timeout=5))
        go("05_cancelacion", task(f"B04can_{sfx}", "Prueba sintetica. [MOCK:SLOW]", timeout=60), cancel_after=8)
        go("06_duplicado", task(f"B04ok_{sfx}", "Prueba sintetica repetida."))
        res["escenarios"] = sc
    finally:
        smp.stop.set(); time.sleep(0.5)
        srv.terminate()
        try: srv.wait(5)
        except Exception: srv.kill()
        time.sleep(1.5); m = procmap(); left = [(p, n) for p, (pp, n) in m.items() if n.lower() == "hermes.exe" and p not in pre_hermes]
        res["procesos_hermes_nuevos_restantes"] = left; res["max_procesos_descendientes"] = smp.maxproc
        res["procesos_vistos"] = sorted(set(smp.seen.values()))
    reqs = [json.loads(l) for l in open(MOCKLOG, encoding="utf-8")] if os.path.exists(MOCKLOG) else []
    posts = [r for r in reqs if r["m"] == "POST"]
    res["mock"] = {"peticiones_total": len(reqs), "posts": len(posts), "clientes": sorted({r["client"] for r in reqs}), "modelos": sorted({str(r.get("model")) for r in posts}),
                   "n_tools_por_peticion": [r["n_tools"] for r in posts], "bytes_sistema": [r["system_bytes"] for r in posts], "bytes_cuerpo": [r["body_bytes"] for r in posts],
                   "tool_names_primera": posts[0]["tool_names"] if posts else None, "con_cabecera_auth": sorted({r["has_auth_header"] for r in posts})}
    res["red"] = {"conexiones_no_loopback": sorted(smp.ext), "destinos_loopback": sorted(smp.loop)}
    s = res["escenarios"]
    chk = {"ok_funciona": s["01_ok"]["status"] == "OK", "json_malo_detectado": s["02_json_malo"]["status"] in ("BAD_JSON", "INCOMPLETE"),
           "error_proveedor_reconocido": s["03_error_proveedor"]["status"] != "OK", "timeout": s["04_timeout"]["status"] == "TIMEOUT",
           "cancelacion": s["05_cancelacion"]["status"] == "CANCELLED", "duplicado_rechazado": s["06_duplicado"]["status"] == "DUPLICATE",
           "sin_procesos_restantes": not left, "sin_red_externa": not smp.ext, "sin_herramientas_ejecutadas": all(not v["tools_executed"] for v in s.values())}
    res["comprobaciones"] = chk; res["status"] = "PASS" if all(chk.values()) else "FAIL"
    json.dump(res, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("B04", res["status"], chk); return 0 if res["status"] == "PASS" else 1

if __name__ == "__main__": sys.exit(main())
