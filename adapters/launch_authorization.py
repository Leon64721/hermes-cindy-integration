"""POLITICA DE AUTORIZACION DE LANZAMIENTO (independiente del preflight). Un diagnostico satisfactorio NO es una autorizacion operativa.
Etapa A (antes de arrancar nada): authorize_stage_a(). Etapa B (servidor temporal y proxy ya arrancados, antes de lanzar Hermes): authorize_stage_b().
Reglas: PASS/INFO continuan; WARN solo con exencion explicita (waiver) del titular PARA ESA FASE y ESE ID; BLOCKED/ERROR/NOT_TESTED/desconocido/ausente/caducado -> NO.
El informe debe estar ligado a fase, perfil, modelo, puerto del proxy, presupuesto y hash de la config efectiva, y ser reciente. Solo biblioteca estandar."""
import hashlib, json, os, time
OK = {"PASS", "INFO"}
MAX_AGE_S = 300
DEFERRED_OK = {"contexto_efectivo"}
# CONTRATO DE DATOS (HMA-07R2, corrige F01/F02/F04): el contexto esperado debe traer TODOS estos campos y el informe debe coincidir en cada uno; run_id liga el informe a ESTA ejecucion.
REQUIRED_CTX = ("fase", "perfil", "modelo", "proxy_port", "max_inference", "deadline_s", "config_sha256", "run_id", "endpoint")
# Comprobaciones OBLIGATORIAS de la etapa A: deben estar presentes (una vez o mas) y TODAS en PASS/INFO. Una seccion vacia o sin ellas = denegado.
REQUIRED_A = {
    "INFERENCE": ("privilegios", "ejecutable_hermes", "modelo_en_servidor_principal_11434", "sin_proveedores_externos_en_config", "variables_de_proveedores_que_llegan_a_Hermes"),
    "DEPENDENCIES": ("HERMES_HOME_autorizado", "entorno_python_propio_existe", "sin_sincronizacion_pendiente", "security.allow_lazy_installs", "HERMES_DISABLE_LAZY_INSTALLS_en_entorno_del_adaptador", "plugins_y_catalogos"),
    "DELEGATION": ("config_efectiva_plugins_y_delegacion",),
    "NETWORK": ("aislamiento_de_red_del_SO", "endpoint_de_inferencia"),
    "RESOURCES": ("ram_disponible", "guardian_memoria", "directorio_autorizado", "hermes_exe_y_gateways_residuales"),
}
# F03 (mitigado para el alcance HMA-08A/B): el perfil experimental NUNCA acepta exenciones operativas. El aislamiento debe OBSERVARSE (netcheck), no declararse. Las exenciones siguen existiendo solo para perfiles heredados/pruebas.
PROFILES_WITHOUT_WAIVERS = frozenset({"HERMES-ORCHESTRATOR"})
def _canon(d): return json.dumps(d, sort_keys=True, ensure_ascii=False, default=str)
def seal_report(r):
    """Integridad del informe: sha256 del contenido canonico SIN el campo `integridad`. Detecta ediciones posteriores y archivos truncados. No es una firma (un proceso local podria rehacerlo), pero el informe ademas lleva run_id unico y marca temporal."""
    d = {k: v for k, v in r.items() if k != "integridad"}; out = dict(d); out["integridad"] = hashlib.sha256(_canon(d).encode("utf-8")).hexdigest(); return out
def report_integrity_ok(r): return isinstance(r, dict) and isinstance(r.get("integridad"), str) and seal_report(r)["integridad"] == r["integridad"]

def _load(path):
    try: return json.load(open(path, encoding="utf-8-sig"))
    except Exception as e: return {"_error": repr(e)[:80]}
WAIVER_PHRASE = "ACEPTO EL RIESGO RESIDUAL DE RED PARA ESTA FASE"
MAX_WAIVER_S = 24 * 3600
def waiver_digest(w):
    """Sello de integridad (sha256 de los campos + frase). NO es una firma criptografica: detecta ediciones accidentales o manuales de fase/checks/caducidad,
    pero no impide que un proceso local con escritura en local/ fabrique una exencion completa. El control real es organizativo: SOLO el titular ejecuta audit/make_waiver.py (confirmacion interactiva)."""
    import hashlib
    c = json.dumps({"fase": w.get("fase"), "checks": sorted(w.get("checks", [])), "expira_epoch": w.get("expira_epoch"), "autorizado_por": w.get("autorizado_por"), "nonce": w.get("nonce"), "frase": w.get("frase")}, sort_keys=True)
    return hashlib.sha256(c.encode("utf-8")).hexdigest()
def waiver_valid(w, now=None):
    now = time.time() if now is None else now
    try:
        return (w.get("autorizado_por") == "titular" and w.get("frase") == WAIVER_PHRASE and isinstance(w.get("nonce"), str) and len(w["nonce"]) >= 16 and w.get("sello") == waiver_digest(w)
                and w["expira_epoch"] > now and w["expira_epoch"] - w.get("creado_epoch", 0) <= MAX_WAIVER_S and w["creado_epoch"] <= now + 60)
    except (KeyError, TypeError, AttributeError): return False
def load_waivers(path):
    d = _load(path) if path and os.path.exists(path) else {}
    return [w for w in (d.get("waivers", []) if isinstance(d, dict) else []) if isinstance(w, dict) and waiver_valid(w)]
def _waived(waivers, fase, check_id, now, perfil=None):
    if perfil in PROFILES_WITHOUT_WAIVERS: return False        # F03: sin exenciones operativas en el perfil experimental
    for w in waivers:
        try:
            if w["fase"] == fase and check_id in w["checks"] and waiver_valid(w, now): return True
        except (KeyError, TypeError): continue
    return False

def authorize_stage_a(report, expected, waivers=(), now=None, max_age_s=MAX_AGE_S):
    """report: dict del preflight (con contexto, integridad y run_id). expected: contexto COMPLETO de la ejecucion actual (REQUIRED_CTX). Devuelve (permitido, motivos). Cualquier dato ausente/desconocido = NO."""
    now = time.time() if now is None else now; why = []
    if not isinstance(expected, dict): return False, ["contexto esperado ausente"]
    miss = [k for k in REQUIRED_CTX if k not in expected or expected[k] in (None, "")]
    if miss: return False, [f"contexto esperado incompleto (faltan {', '.join(miss)}): no se puede comprobar el informe contra esta ejecucion"]
    if not isinstance(report, dict) or "_error" in report: return False, ["informe ilegible o ausente" + (": " + str(report["_error"])[:120] if isinstance(report, dict) else "")]
    if not report_integrity_ok(report): return False, ["integridad del informe no verificable (sin sello o modificado)"]
    ctx = report.get("contexto")
    if not isinstance(ctx, dict): return False, ["informe sin contexto (fase/config/modelo): no es autorizacion para esta ejecucion"]
    for k in REQUIRED_CTX:
        if k not in ctx: why.append(f"falta contexto {k}")
        elif ctx[k] != expected[k]: why.append(f"contexto distinto en {k}: el informe no corresponde a esta ejecucion")
    ge = report.get("generado_epoch")
    if not isinstance(ge, (int, float)): why.append("sin marca temporal")
    elif now - ge > max_age_s or ge - now > 5: why.append(f"informe desactualizado ({round(now - ge)} s)")
    secs = report.get("secciones"); det = report.get("detalle")
    if not isinstance(secs, dict) or not isinstance(det, dict) or not det: return False, why + ["secciones/detalle ausentes o invalidos"]
    perfil = expected.get("perfil")
    for sec, req in REQUIRED_A.items():
        items = det.get(sec)
        if not isinstance(items, list) or not items: why.append(f"seccion ausente o vacia: {sec}"); continue
        have = {it.get("comprobacion"): [] for it in items if isinstance(it, dict)}
        for it in items:
            if isinstance(it, dict): have[it.get("comprobacion")].append(it.get("estado"))
        for cid in req:
            if cid not in have: why.append(f"comprobacion obligatoria ausente: {sec}/{cid}")
    for sec, items in det.items():
        if not isinstance(items, list): why.append(f"seccion invalida: {sec}"); continue
        for it in items:
            st, cid = (it.get("estado") if isinstance(it, dict) else None), (it.get("comprobacion") if isinstance(it, dict) else None)
            if st in OK: continue
            if st == "WARN":
                if not _waived(waivers, ctx.get("fase"), cid, now, perfil): why.append(f"WARN sin exencion explicita para la fase {ctx.get('fase')}: {sec}/{cid}" + (" (el perfil experimental no admite exenciones)" if perfil in PROFILES_WITHOUT_WAIVERS else ""))
            else: why.append(f"{st or 'ESTADO_DESCONOCIDO'} en {sec}/{cid}")
    return (not why), why

def required_stack_ids(ollama_port, proxy_port):
    return tuple([f"ollama_temporal_puerto_{ollama_port}_en_escucha_loopback", "ollama_temporal_PID_es_el_que_creo_el_lanzador", f"proxy_puerto_{proxy_port}_en_escucha_loopback", "proxy_PID_es_el_que_creo_el_lanzador",
                  "ollama_temporal_es_ollama.exe", "modelo_digest_completo", "solo_el_modelo_aprobado_cargado", "contexto_efectivo", "entorno_del_servidor_OLLAMA_NUM_PARALLEL", "entorno_del_servidor_OLLAMA_MAX_LOADED_MODELS",
                  "entorno_del_servidor_OLLAMA_CONTEXT_LENGTH", "entorno_del_servidor_OLLAMA_HOST", "proxy_responde", "proxy_presupuesto_intacto_al_iniciar", "proxy_controles_obligatorios_activos", "red_sin_ruta_por_defecto"])

def authorize_stage_b(stack_report, expected, now=None, max_age_s=120):
    """Verificacion del servidor temporal real: TODAS las comprobaciones obligatorias presentes y en PASS (solo `contexto_efectivo` puede estar NOT_TESTED hasta cargar el modelo).
    `expected` debe traer fase, run_id, ollama_port y proxy_port; el informe debe ser de ESTA ejecucion. Informe vacio, sin comprobaciones obligatorias o ajeno = NO."""
    now = time.time() if now is None else now; why = []
    if not isinstance(expected, dict) or any(expected.get(k) in (None, "") for k in ("fase", "run_id", "ollama_port", "proxy_port")): return False, ["contexto esperado de la etapa B incompleto (fase, run_id, ollama_port, proxy_port)"]
    if not isinstance(stack_report, dict) or not isinstance(stack_report.get("checks"), list) or not stack_report["checks"]: return False, ["informe de la pila ausente o vacio"]
    if stack_report.get("fase") != expected["fase"]: why.append("fase distinta")
    if stack_report.get("run_id") != expected["run_id"]: why.append("el informe de la pila no corresponde a esta ejecucion (run_id)")
    ge = stack_report.get("generado_epoch")
    if not isinstance(ge, (int, float)) or now - ge > max_age_s or ge - now > 5: why.append("informe de la pila desactualizado o sin marca temporal")
    have = {}
    for c in stack_report["checks"]:
        if isinstance(c, dict): have.setdefault(c.get("id"), []).append(c)
    for cid in required_stack_ids(expected["ollama_port"], expected["proxy_port"]):
        if cid not in have: why.append(f"comprobacion obligatoria ausente: {cid}")
    for c in stack_report["checks"]:
        if not isinstance(c, dict): why.append("entrada de comprobacion invalida"); continue
        if c.get("estado") == "PASS": continue
        if c.get("estado") == "NOT_TESTED" and c.get("id") in DEFERRED_OK: continue   # observable solo con el modelo cargado: el lanzador debe verificarlo tras la 1a inferencia
        why.append(f"{c.get('estado')} en {c.get('id')}: {str(c.get('detalle',''))[:80]}")
    return (not why), why
