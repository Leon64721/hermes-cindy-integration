"""HERMES_PREFLIGHT - comprobacion ligera de solo lectura antes de delegar en Hermes. No carga modelos, no descarga, no instala, no escribe fuera de reports/.
Uso: python hermes_preflight.py   -> imprime PASS / WARN / FAIL por comprobacion y escribe reports/PREFLIGHT_ultimo.json. Codigo de salida 0 solo si no hay FAIL."""
import ctypes, json, os, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
import memguard as mg, cindy_hermes as ch
H = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); OLLAMA = "http://127.0.0.1:11434"; MODEL = "qwen3.5:9b"; DIGEST12 = "56671c2ab938"
R = []
def add(n, st, d): R.append({"comprobacion": n, "estado": st, "detalle": d})
def get(url):
    return json.load(urllib.request.urlopen(url, timeout=5))

add("privilegios", "FAIL" if ctypes.windll.shell32.IsUserAnAdmin() else "PASS", "proceso sin administrador" if not ctypes.windll.shell32.IsUserAnAdmin() else "ELEVADO: no usar Hermes")
add("ejecutable_hermes", "PASS" if os.path.isfile(ch.HERMES_EXE) else "FAIL", ch.HERMES_EXE)
try:
    v = subprocess.run([ch.HERMES_EXE, "--version"], env=ch.build_env(), capture_output=True, timeout=60, stdin=subprocess.DEVNULL).stdout.decode("utf-8", "replace")
    add("version_hermes", "PASS" if "1.1.1" in v else "WARN", (v.strip().splitlines() or ["?"])[0][:80] + "  (esperada 1.1.1; si cambia, revalidar B04/B05)")
except Exception as e: add("version_hermes", "FAIL", repr(e)[:80])
add("perfil_aislado", "PASS" if os.path.isfile(ch.HERMES_HOME + r"\config.yaml") else "FAIL", ch.HERMES_HOME)
try:
    cfg = open(ch.HERMES_HOME + r"\config.yaml", encoding="utf-8-sig").read().lower()
    bad = [k for k in ("fallback", "openai.com", "anthropic", "openrouter", "api.nous") if k in cfg]
    add("sin_proveedores_externos_en_config", "FAIL" if bad else "PASS", ",".join(bad) or "sin referencias externas en config.yaml del sandbox")
except Exception as e: add("sin_proveedores_externos_en_config", "FAIL", repr(e)[:80])
try:
    tags = {m["name"]: m["digest"] for m in get(OLLAMA + "/api/tags")["models"]}
    ok = tags.get(MODEL, "").startswith(DIGEST12)
    add("modelo_disponible", "PASS" if ok else "FAIL", f"{MODEL} digest {'coincide' if ok else 'AUSENTE o distinto'}")
    add("endpoint_local", "PASS", OLLAMA + " (loopback)")
except Exception as e: add("endpoint_local", "FAIL", "Ollama no responde: " + repr(e)[:60])
heredadas = sorted(k for k in os.environ if k.upper().split("_")[0] in ("OPENAI", "ANTHROPIC", "GEMINI", "OPENROUTER", "NOUS"))
add("variables_proveedores_en_entorno_de_cindy", "INFO" if heredadas else "PASS", ("presentes (solo nombres): " + ",".join(heredadas) + ". Justificadas: otros proyectos las usan; no se tocan") if heredadas else "ninguna")
llegan = sorted(k for k in ch.build_env() if k.upper().split("_")[0] in ("OPENAI", "ANTHROPIC", "GEMINI", "OPENROUTER", "NOUS", "GOOGLE"))
add("variables_que_llegan_a_adaptador_hermes_gateway", "FAIL" if llegan else "PASS", ("LLEGAN: " + ",".join(llegan)) if llegan else "ninguna (entorno explicito del adaptador; el gateway lo hereda del cliente Hermes)")
add("herramientas_autorizadas", "PASS" if ch.TOOL_TO_TOOLSET == {"file_read": "file"} else "WARN", f"toolsets permitidos {sorted(set(ch.TOOL_TO_TOOLSET.values()))}; perfil por defecto -t clarify (0 herramientas)")
a = mg.read_windows()[0]
add("ram_disponible", "PASS" if a >= 8 else ("WARN" if a >= 6 else "FAIL"), f"{a:.1f} GiB (>=8 para qwen3.5:9b con ctx 64k)")
add("guardian_memoria", "PASS" if mg.classify(a) == mg.NORMAL else "WARN", f"clasificacion actual {mg.classify(a)}; modulo importable")
add("directorio_autorizado", "PASS" if os.path.isdir(ch.ALLOWED_ROOTS[0]) else "FAIL", ch.ALLOWED_ROOTS[0])
lock = ch.RESULTS_ROOT + r"\.adapter.lock"
add("tarea_anterior_en_curso", "WARN" if os.path.exists(lock) else "PASS", "bloqueo del adaptador presente (revisar PID)" if os.path.exists(lock) else "sin bloqueo")
try:
    gs = json.load(open(ch.HERMES_HOME + r"\gateway_state.json", encoding="utf-8-sig"))
    vivo = subprocess.run(["tasklist", "/FI", "PID eq %s" % gs.get("pid"), "/NH"], capture_output=True, text=True, encoding="mbcs", errors="replace").stdout
    gw_vivo = str(gs.get("pid")) in vivo and gs.get("gateway_state") != "stopped"
    propio = "--idle-exit" in " ".join(gs.get("argv", [])) and os.path.normcase(gs.get("hermes_home", "")) == os.path.normcase(ch.HERMES_HOME)
    otros = subprocess.run(["tasklist", "/FI", "IMAGENAME eq hermes.exe", "/NH"], capture_output=True, text=True, encoding="mbcs", errors="replace").stdout.count("hermes.exe")
    if gw_vivo and propio: add("gateway_hermes", "INFO", "gateway propio del sandbox con --idle-exit (sale solo tras 600 s sin actividad): estado %s" % gs.get("gateway_state"))
    elif gw_vivo: add("gateway_hermes", "WARN", "gateway vivo que NO coincide con el sandbox/idle-exit: no finalizar; investigar")
    else: add("gateway_hermes", "PASS", "sin gateway activo (ultimo: %s)" % gs.get("exit_reason"))
    add("hermes_exe_residuales", "WARN" if otros else "PASS", "%d hermes.exe en ejecucion" % otros if otros else "ninguno")
except FileNotFoundError: add("gateway_hermes", "PASS", "sin gateway_state.json")
except Exception as e: add("gateway_hermes", "WARN", repr(e)[:80])
try:
    ps = get(OLLAMA + "/api/ps")["models"]; add("modelos_cargados_en_ollama", "WARN" if ps else "PASS", ",".join(m["name"] for m in ps) or "ninguno (memoria libre)")
except Exception: pass
est = "FAIL" if any(r["estado"] == "FAIL" for r in R) else ("WARN" if any(r["estado"] == "WARN" for r in R) else "PASS")
out = {"fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "estado_global": est, "comprobaciones": R}
json.dump(out, open(H + r"\reports\PREFLIGHT_ultimo.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for r in R: print(f"{r['estado']:5} {r['comprobacion']:38} {r['detalle']}")
print("HERMES_PREFLIGHT:", est); sys.exit(1 if est == "FAIL" else 0)
