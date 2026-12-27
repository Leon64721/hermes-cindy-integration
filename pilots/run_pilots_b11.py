"""Ejecuta Grupos B (Ollama directo) y C (Hermes-LITE) sobre los casos SINTETICOS publicos de PILOT-002/003/004.
Servidor Ollama TEMPORAL en 11500 (FA + KV q8_0 + ctx 65536, parallel 1), guardian de memoria activo, una solicitud a la vez.
Reanudable: guarda cada resultado en raw/<grupo>_<caso>.json. No lee la referencia oculta. Un unico reintento solo por error de FORMATO (se guardan ambos intentos).
Uso: python run_pilots.py [B] [C]   (por defecto ambos)"""
import json, os, sys, time, uuid, subprocess, urllib.request, ctypes
sys.path.insert(0, r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\adapters")
import cindy_hermes as ch, memguard as mg
HERM = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES"; P = HERM + r"\pilots"; PORT = 11500; MODEL = "qwen3.5:9b"; GIB = 1024 ** 3
os.makedirs(P + r"\b11\raw", exist_ok=True)
if ctypes.windll.shell32.IsUserAnAdmin(): sys.exit("BLOCKED: admin")
pub = json.load(open(P + r"\b11\public\casos_publicos.json", encoding="utf-8"))
FORMATO = ('Responde EXCLUSIVAMENTE con un objeto JSON, sin texto adicional ni bloques de codigo, con esta forma: {"hallazgos":[{"id_fragmento":"<id>","evidencia":"<cita literal y corta del fragmento>",'
           '"problema":"<explicacion breve>","categoria":"<categoria>","gravedad":"alta|media|baja","correccion":"<correccion sugerida>","confianza":<0 a 1>,"requiere_fuente":true|false}]}. '
           'Si no hay problemas, devuelve {"hallazgos":[]}. Reporta SOLO problemas reales; no reportes fragmentos correctos. La evidencia debe ser una cita literal del fragmento.')
def prompt(piloto, caso):
    if piloto == "p002":
        cab = ("Eres revisor de transcripciones de videos tecnicos de trading cuantitativo (el texto proviene de subtitulos automaticos). Revisa cada fragmento y detecta errores numericos, porcentajes incorrectos, "
               "nombres tecnicos mal transcritos, confusion entre indicadores, negaciones omitidas o invertidas, referencias temporales contradictorias, parametros que cambian respecto a lo dicho antes y datos ambiguos. "
               "Categorias permitidas: numerico, porcentaje, termino, indicador, negacion, temporal, parametro, ambiguo.\n")
        cuerpo = "\n".join(f"{f['id']}: {f['texto']}" for f in caso["fragmentos"])
    elif piloto == "p003":
        cab = ("Eres revisor metodologico de textos de investigacion cuantitativa. Para cada fragmento con un problema, clasificalo en una de estas categorias: ERROR_CONFIRMADO (error comprobable con el propio texto), "
               "RIESGO_METODOLOGICO (practica que puede sesgar el resultado), SUPUESTO_SIN_DEMOSTRAR (se asume sin evidencia), INFO_INSUFICIENTE (falta informacion para evaluar). No reportes fragmentos metodologicamente correctos. "
               "El campo 'categoria' debe ser exactamente una de esas cuatro etiquetas.\n")
        cuerpo = "\n".join(f"{f['id']}: {f['texto']}" for f in caso["fragmentos"])
    else:
        cab = ("Eres revisor de codigo Python de un laboratorio de estadistica y trading. NO ejecutes nada. Revisa cada funcion y detecta errores funcionales: indices, desplazamientos temporales (look-ahead), comparaciones, valores predeterminados, "
               "inicializacion, unidades, redondeo, estadistica, interpretacion de resultados de una API, casos vacios y errores silenciosos. Usa como id_fragmento el NOMBRE de la funcion con el problema. Reporta SOLO funciones cuyo comportamiento VIOLA su especificacion; las sugerencias opcionales de robustez, estilo o rendimiento NO son defectos y no deben reportarse.\n")
        cuerpo = "ESPECIFICACION:\n" + caso.get("especificacion", "") + "\n\nCODIGO:\n" + caso["codigo"]
    return cab + FORMATO + "\n\nTEXTO A REVISAR:\n" + cuerpo
def parse(txt):
    try: return json.loads(txt)
    except Exception: pass
    import re
    m = re.search(r"\{.*\}", txt, re.S)
    if m:
        try: return json.loads(m.group(0))
        except Exception: return None
def valido(o): return isinstance(o, dict) and isinstance(o.get("hallazgos"), list) and all(isinstance(h, dict) and "id_fragmento" in h and "evidencia" in h for h in o["hallazgos"])
def ollama_chat(pr):
    body = {"model": MODEL, "stream": False, "think": False, "messages": [{"role": "user", "content": pr}], "options": {"temperature": 0.2}}
    t0 = time.time(); r = json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}), timeout=600)); d = time.time() - t0
    ns = lambda k: round(r.get(k, 0) / 1e9, 2)
    return r["message"]["content"], {"total_s": round(d, 1), "carga_s": ns("load_duration"), "prefill_s": ns("prompt_eval_duration"), "gen_s": ns("eval_duration"), "tok_in": r.get("prompt_eval_count"), "tok_out": r.get("eval_count"),
                                    "tok_s_gen": round(r.get("eval_count", 0) / max(r.get("eval_duration", 1) / 1e9, 1e-9), 1)}
def hermes_run(ad, pr, tid):
    task = {"task_id": tid, "project_id": "SYNTHETIC", "objective": pr, "input_files": [], "allowed_paths": [ch.ALLOWED_ROOTS[0]], "allowed_tools": [], "data_classification": "PUBLIC", "model": MODEL, "timeout": 420,
            "expected_output": {"required": {"hallazgos": "array"}}, "evidence_required": []}
    t0 = time.time(); r = ad.run(task); d = round(time.time() - t0, 1)
    return r, {"total_s": d, "tokens": r["evidence"].get("tokens"), "status": r["status"], "herramientas_ejecutadas": r["tools_executed"], "modelo": r["evidence"].get("model_reported")}
def main():
    grupos = [g for g in sys.argv[1:] if g in ("B", "C")] or ["B", "C"]
    if mg.read_windows()[0] < 8.0: sys.exit("BLOCKED RAM < 8 GiB")
    env = {"SystemRoot": os.environ["SystemRoot"], "PATH": os.environ["SystemRoot"] + r"\System32", "LOCALAPPDATA": os.environ["LOCALAPPDATA"], "USERPROFILE": os.environ["USERPROFILE"], "OLLAMA_HOST": f"127.0.0.1:{PORT}",
           "OLLAMA_MODELS": r"E:\Ollama_Models", "OLLAMA_VULKAN": "true", "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0", "OLLAMA_CONTEXT_LENGTH": "65536"}
    srv = subprocess.Popen([r"C:\Users\LEON6\AppData\Local\Programs\Ollama\ollama.exe", "serve"], env=env, stdout=open(P + r"\b11\raw\ollama_server.log", "wb"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    ad = ch.Adapter(base_url=f"http://127.0.0.1:{PORT}/v1"); guard = mg.MemGuard(on_cancel=ad.cancel.set, interval=0.3, log_path=P + r"\b11\raw\memguard.json")
    try:
        for _ in range(40):
            time.sleep(1)
            try: urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=2); break
            except Exception: pass
        guard.start(); n = 0
        for piloto in ("p002", "p003", "p004"):
            for caso in pub[piloto]:
                cid = caso["caso"]
                for g in grupos:
                    out = P + rf"\b11\raw\{g}_{cid}.json"
                    if os.path.exists(out): continue
                    if not guard.allow_new_step(): print("guardian: detener"); return
                    pr = prompt(piloto, caso); intentos = []
                    for k in range(2):  # 1 intento + maximo 1 reintento por error de FORMATO
                        p2 = pr if k == 0 else pr + "\n\nAVISO: tu respuesta anterior no fue un JSON valido con la forma pedida. Devuelve solo el JSON valido."
                        if g == "B":
                            try: txt, m = ollama_chat(p2); err = None
                            except Exception as e: txt, m, err = "", {}, repr(e)[:80]
                        else:
                            r, m = hermes_run(ad, p2, f"{g}{cid}_{k}_{uuid.uuid4().hex[:5]}"); f = r.get("findings"); txt = json.dumps(f, ensure_ascii=False) if f else ""; err = None if r["status"] == "OK" else r["status"]
                        o = parse(txt) if txt else None; ok = valido(o)
                        intentos.append({"intento": k + 1, "valido": ok, "error": err, "metricas": m, "crudo": txt[:6000]})
                        if ok or err and err not in ("BAD_JSON",) and g == "C": break
                    final = next((i for i in intentos if i["valido"]), None)
                    json.dump({"grupo": g, "caso": cid, "intentos": intentos, "hallazgos": parse(final["crudo"])["hallazgos"] if final else None, "reintento_usado": len(intentos) > 1, "primer_intento_valido": intentos[0]["valido"]}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                    n += 1; print(g, cid, [(i["valido"], i["metricas"].get("total_s")) for i in intentos], "RAM", round(mg.read_windows()[0], 1), flush=True)
    finally:
        guard.stop()
        try: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/generate", data=json.dumps({"model": MODEL, "keep_alive": 0}).encode(), headers={"Content-Type": "application/json"}), timeout=20).read()
        except Exception: pass
        srv.terminate()
        try: srv.wait(10)
        except Exception: subprocess.run(["taskkill", "/PID", str(srv.pid), "/T", "/F"], capture_output=True)
if __name__ == "__main__": main()
