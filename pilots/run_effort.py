"""Optimizacion oficial: agent.reasoning_effort=none en el config del SANDBOX (copia de respaldo, se restaura siempre). Grupo 'C0' = Hermes-LITE sin razonamiento, mismos casos P2-01..06 y P3-01..06."""
import json, os, shutil, sys, time, uuid, subprocess, urllib.request, ctypes
sys.path.insert(0, r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\adapters"); sys.path.insert(0, os.path.dirname(__file__))
import run_pilots as rp, cindy_hermes as ch, memguard as mg
cfg = ch.HERMES_HOME + r"\config.yaml"; bak = cfg + ".bak_effort"; orig = open(cfg, encoding="utf-8-sig").read(); shutil.copy(cfg, bak)
env = {"SystemRoot": os.environ["SystemRoot"], "PATH": os.environ["SystemRoot"] + r"\System32", "LOCALAPPDATA": os.environ["LOCALAPPDATA"], "USERPROFILE": os.environ["USERPROFILE"], "OLLAMA_HOST": f"127.0.0.1:{rp.PORT}",
       "OLLAMA_MODELS": r"E:\Ollama_Models", "OLLAMA_VULKAN": "true", "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0", "OLLAMA_CONTEXT_LENGTH": "65536"}
srv = None
try:
    import re
    new = re.sub(r"(?m)^agent:\s*$", "agent:\n  reasoning_effort: none", orig, count=1) if re.search(r"(?m)^agent:\s*$", orig) else orig + "\nagent:\n  reasoning_effort: none\n"
    open(cfg, "w", encoding="utf-8").write(new)
    srv = subprocess.Popen([r"C:\Users\LEON6\AppData\Local\Programs\Ollama\ollama.exe", "serve"], env=env, stdout=open(rp.P + r"\raw\ollama_server_effort.log", "wb"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    for _ in range(40):
        time.sleep(1)
        try: urllib.request.urlopen(f"http://127.0.0.1:{rp.PORT}/api/version", timeout=2); break
        except Exception: pass
    ad = ch.Adapter(base_url=f"http://127.0.0.1:{rp.PORT}/v1"); guard = mg.MemGuard(on_cancel=ad.cancel.set, interval=0.3, log_path=rp.P + r"\raw\memguard_effort.json"); guard.start()
    for piloto in ("p002", "p003"):
        for caso in rp.pub[piloto]:
            if not guard.allow_new_step(): break
            pr = rp.prompt(piloto, caso); r, m = rp.hermes_run(ad, pr, f"C0{caso['caso']}_{uuid.uuid4().hex[:5]}"); f = r.get("findings"); txt = json.dumps(f, ensure_ascii=False) if f else ""
            o = rp.parse(txt) if txt else None; ok = rp.valido(o)
            json.dump({"grupo": "C0", "caso": caso["caso"], "intentos": [{"intento": 1, "valido": ok, "error": None if r["status"] == "OK" else r["status"], "metricas": m, "crudo": txt[:6000]}], "hallazgos": o["hallazgos"] if ok else None, "reintento_usado": False, "primer_intento_valido": ok},
                      open(rp.P + rf"\raw\C0_{caso['caso']}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("C0", caso["caso"], ok, m["total_s"], m.get("tokens"), flush=True)
    guard.stop()
finally:
    shutil.copy(bak, cfg); print("config restaurada identica:", open(cfg, encoding="utf-8-sig").read() == orig)
    if srv:
        try: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{rp.PORT}/api/generate", data=json.dumps({"model": rp.MODEL, "keep_alive": 0}).encode(), headers={"Content-Type": "application/json"}), timeout=20).read()
        except Exception: pass
        srv.terminate()
        try: srv.wait(10)
        except Exception: subprocess.run(["taskkill", "/PID", str(srv.pid), "/T", "/F"], capture_output=True)
