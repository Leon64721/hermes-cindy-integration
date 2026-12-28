"""ETAPA B: verificacion de identidad de la pila TEMPORAL (Ollama temporal + proxy) YA ARRANCADA por el lanzador, antes de lanzar Hermes.
No arranca nada. No usa el servidor principal 11434 como prueba. Cada comprobacion devuelve PASS/BLOCKED/NOT_TESTED; authorize_stage_b exige todo PASS.
Solo biblioteca estandar (netstat/tasklist del sistema para identidad de procesos)."""
import json, os, re, socket, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hma_paths as hp, netcheck, hma_lifecycle as lcy
def approved(): return json.load(open(hp.lab("governance", "approved_model.json"), encoding="utf-8"))
def port_is_free(port):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE if hasattr(socket, "SO_EXCLUSIVEADDRUSE") else socket.SO_REUSEADDR, 1)
    try: s.bind(("127.0.0.1", port)); return True
    except OSError: return False
    finally: s.close()
def listener_pid(port):
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, encoding="mbcs", errors="replace").stdout
    for l in out.splitlines():
        m = re.match(r"\s*TCP\s+127\.0\.0\.1:%d\s+\S+\s+LISTENING\s+(\d+)" % port, l)
        if m: return int(m.group(1))
    return None
def image_of(pid):
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, text=True, encoding="mbcs", errors="replace").stdout
    m = re.match(r'"([^"]+)"', out.strip()); return m.group(1) if m else None
def _get(port, path, timeout=5): return json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=timeout))
def _chk(i, st, d): return {"id": i, "estado": st, "detalle": d}

def verify_stack(fase, ollama_port, proxy_port, ollama_pid, proxy_pid, model="qwen3.5:9b", expected_ctx=65536, launcher_env=None, main_port=11434, state_path=None, expected_budget=None, run_id=None, net_runner=None, image_fn=None):
    """ollama_pid/proxy_pid: PIDs que el PROPIO lanzador creo (Popen.pid). Devuelve informe con checks."""
    C = []
    ap = approved()
    for nm, pt, pid in (("ollama_temporal", ollama_port, ollama_pid), ("proxy", proxy_port, proxy_pid)):
        if pt == main_port: C.append(_chk(f"{nm}_no_es_el_principal", "BLOCKED", f"puerto {pt} es el del servidor principal")); continue
        lp = listener_pid(pt)
        C.append(_chk(f"{nm}_puerto_{pt}_en_escucha_loopback", "PASS" if lp else "BLOCKED", f"PID {lp}" if lp else "nadie escucha en 127.0.0.1"))
        C.append(_chk(f"{nm}_PID_es_el_que_creo_el_lanzador", "PASS" if lp == pid else "BLOCKED", f"escucha {lp}, lanzado {pid} (proceso ajeno o hijo distinto)" if lp != pid else f"PID {pid}"))
    img = (image_fn or image_of)(ollama_pid) if ollama_pid else None
    C.append(_chk("ollama_temporal_es_ollama.exe", "PASS" if img and img.lower().startswith("ollama") else "BLOCKED", str(img)))
    try:
        tags = {m["name"]: m for m in _get(ollama_port, "/api/tags")["models"]}
        dig = tags.get(model, {}).get("digest"); C.append(_chk("modelo_digest_completo", "PASS" if dig == ap["digest_sha256"] else "BLOCKED", f"{(dig or 'ausente')[:16]}... vs aprobado {ap['digest_sha256'][:16]}... (64 hex comparados)"))
        extra = sorted(set(tags) - {model}); C.append(_chk("sin_otros_modelos_en_servidor_temporal_info", "PASS", f"{len(extra)} otros modelos visibles (no cargados); solo se usa {model}"))
    except Exception as e: C.append(_chk("modelo_digest_completo", "BLOCKED", "servidor temporal no responde /api/tags: " + type(e).__name__))
    try:
        ps = _get(ollama_port, "/api/ps").get("models", []); names = [m.get("name") for m in ps]
        C.append(_chk("solo_el_modelo_aprobado_cargado", "PASS" if set(names) <= {model} else "BLOCKED", f"cargados: {names or 'ninguno aun'}"))
        ctxs = [m.get("context_length") for m in ps if m.get("name") == model]
        if ctxs and ctxs[0] is not None: C.append(_chk("contexto_efectivo", "PASS" if ctxs[0] == expected_ctx else "BLOCKED", f"{ctxs[0]} vs {expected_ctx}"))
        else: C.append(_chk("contexto_efectivo", "NOT_TESTED", "el modelo aun no esta cargado: el contexto efectivo solo es observable con el modelo cargado (se mide tras la primera inferencia)"))
    except Exception as e: C.append(_chk("solo_el_modelo_aprobado_cargado", "BLOCKED", "no se pudo leer /api/ps: " + type(e).__name__))
    le = launcher_env or {}
    for k, v in (("OLLAMA_NUM_PARALLEL", "1"), ("OLLAMA_MAX_LOADED_MODELS", "1"), ("OLLAMA_CONTEXT_LENGTH", str(expected_ctx)), ("OLLAMA_HOST", f"127.0.0.1:{ollama_port}")):
        C.append(_chk(f"entorno_del_servidor_{k}", "PASS" if le.get(k) == v else "BLOCKED", f"{le.get(k)!r} (fijado por el lanzador; NO verificable desde fuera del proceso)"))
    try:
        r = urllib.request.urlopen(f"http://127.0.0.1:{proxy_port}/v1/models", timeout=3); C.append(_chk("proxy_responde", "PASS" if r.status == 200 else "BLOCKED", f"HTTP {r.status}"))
    except Exception as e: C.append(_chk("proxy_responde", "BLOCKED", type(e).__name__))
    if state_path:
        try:
            st = lcy.read_state(state_path); ok = st.get("inference_consumidas", 99) == 0 and not st.get("cancelado") and (expected_budget is None or st.get("inference_max") == expected_budget) and st.get("estado") in ("activo", None)
            C.append(_chk("proxy_presupuesto_intacto_al_iniciar", "PASS" if ok else "BLOCKED", f"consumidas {st.get('inference_consumidas')}/{st.get('inference_max')}, estado {st.get('estado')}, cancelado {st.get('cancelado')}"))
        except Exception as e: C.append(_chk("proxy_presupuesto_intacto_al_iniciar", "BLOCKED", "estado del proxy ilegible: " + type(e).__name__))
    # F07: controles obligatorios activos en el proxy (digest, PID del upstream, herramientas permitidas, modo estricto) segun el estado que el propio proxy escribe
    try:
        ctl = lcy.read_state(state_path).get("controles", {}) if state_path else {}
        miss = [k for k in ("strict", "digest", "upstream_pid", "allowed_tools") if ctl.get(k) is not True]
        C.append(_chk("proxy_controles_obligatorios_activos", "PASS" if not miss else "BLOCKED", "estricto con digest, PID del upstream y herramientas permitidas" if not miss else f"controles NO activos: {', '.join(miss)}"))
    except Exception as e: C.append(_chk("proxy_controles_obligatorios_activos", "BLOCKED", "estado del proxy ilegible: " + type(e).__name__))
    # F03: el aislamiento se OBSERVA (tabla de rutas activa), no se declara ni se exime
    nr = netcheck.observe(net_runner); C.append(_chk("red_sin_ruta_por_defecto", "PASS" if nr["estado"] == "PASS" else "BLOCKED", nr["detalle"]))
    return {"fase": fase, "run_id": run_id, "generado_epoch": time.time(), "checks": C}

def post_run_verify(ollama_chat_posts, proxy_state, hermes_reported_model=None, model="qwen3.5:9b"):
    """DESPUES de la ejecucion: toda inferencia paso por el proxy y llego al servidor temporal (conteos cruzados)."""
    C = []; n = proxy_state.get("inference_consumidas")
    C.append(_chk("ruta_efectiva_de_inferencia", "PASS" if ollama_chat_posts == n else "BLOCKED", f"POST chat en el log de Ollama temporal {ollama_chat_posts} == inferencias del proxy {n}"))
    C.append(_chk("sin_violaciones_inesperadas", "PASS" if proxy_state.get("violaciones", 0) == 0 else "INFO", f"{proxy_state.get('violaciones')} peticiones rechazadas (clasificar una a una)"))
    if hermes_reported_model is not None: C.append(_chk("modelo_efectivo_segun_Hermes", "PASS" if hermes_reported_model == model else "BLOCKED", str(hermes_reported_model)))
    return C
