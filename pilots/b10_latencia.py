"""B10 - Latencia de Hermes por fases con el proveedor MOCK (sin inferencia: aisla la sobrecarga de Hermes+adaptador). Solo loopback, sin modelo.
Fases observables (relojes de pared, sin solapes):
  pre  = t_peticion_en_proveedor - t_inicio_adaptador   (preparacion del adaptador + arranque de la CLI de Hermes + config + gateway + contrato hasta la 1.a solicitud al proveedor)
  post = t_fin_adaptador - t_peticion_en_proveedor       (respuesta MOCK instantanea + procesado por Hermes + cierre + parseo/validacion del adaptador)
Toma FRIA: se espera a que el gateway autoiniciado del sandbox salga solo por inactividad (600 s; no se finaliza ningun proceso). Despues 1 fria + 6 calientes."""
import ctypes, json, os, subprocess, sys, time, uuid
sys.path.insert(0, r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\adapters")
import cindy_hermes as ch
HERM = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES"; P = HERM + r"\pilots"; PORT = 11557
if ctypes.windll.shell32.IsUserAnAdmin(): sys.exit("BLOCKED admin")
def gw():
    try: return json.load(open(ch.HERMES_HOME + r"\gateway_state.json", encoding="utf-8-sig")).get("gateway_state")
    except Exception: return None
def main():
    t_wait0 = time.time()
    while gw() == "running" and time.time() - t_wait0 < 1200: time.sleep(10)
    print("gateway:", gw(), "espera", int(time.time() - t_wait0), "s", flush=True)
    log = P + r"\raw\b10_mock.jsonl"
    if os.path.exists(log): os.remove(log)
    srv = subprocess.Popen([sys.executable, "-I", HERM + r"\adapters\mock_openai_server.py", str(PORT), log], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.5)
    ch.LOCAL_BASE_URLS.add(f"http://127.0.0.1:{PORT}/v1"); ad = ch.Adapter(base_url=f"http://127.0.0.1:{PORT}/v1"); res = []
    pad = json.dumps([{"id": f"R{i}", "importe": 100 * i, "pais": "ES"} for i in range(5)])
    try:
        for k in range(7):
            n0 = sum(1 for l in open(log, encoding="utf-8")) if os.path.exists(log) else 0
            task = {"task_id": f"B10_{k}_{uuid.uuid4().hex[:5]}", "project_id": "SYNTHETIC", "objective": "Latencia sintetica B10 [MOCK:ECHO] " + pad * 3, "input_files": [], "allowed_paths": [ch.ALLOWED_ROOTS[0]], "allowed_tools": [],
                    "data_classification": "PUBLIC", "model": "mock-model", "timeout": 120, "expected_output": {"required": {"summary": "string", "ok": "boolean"}}, "evidence_required": []}
            t0 = time.time(); m0 = time.monotonic(); r = ch.Adapter(base_url=f"http://127.0.0.1:{PORT}/v1").run(task); t1 = time.time(); m1 = time.monotonic()
            posts = [json.loads(l) for l in open(log, encoding="utf-8") if '"POST"' in l and "chat/completions" in l]; new = posts[-1] if posts else None
            res.append({"toma": "FRIA" if k == 0 and gw() is not None else "CALIENTE", "n": k, "total_s": round(m1 - m0, 2), "pre_s": round(new["t"] - t0, 2) if new else None, "post_s": round(t1 - new["t"], 2) if new else None,
                        "status": r["status"], "duracion_adaptador_s": r.get("duration")})
            print(res[-1], flush=True)
    finally:
        srv.terminate()
    cal = [x for x in res if x["toma"] == "CALIENTE" and x["pre_s"] is not None]
    out = {"fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "tomas": res, "caliente_pre_mediana_s": sorted(x["pre_s"] for x in cal)[len(cal) // 2] if cal else None, "caliente_post_mediana_s": sorted(x["post_s"] for x in cal)[len(cal) // 2] if cal else None,
           "caliente_total_mediana_s": sorted(x["total_s"] for x in cal)[len(cal) // 2] if cal else None}
    json.dump(out, open(HERM + r"\reports\B10_latencia_mock.json", "w", encoding="utf-8"), indent=1); print("B10 listo")
main()
