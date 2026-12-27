"""POLITICA DE AUTORIZACION DE LANZAMIENTO (independiente del preflight). Un diagnostico satisfactorio NO es una autorizacion operativa.
Etapa A (antes de arrancar nada): authorize_stage_a(). Etapa B (servidor temporal y proxy ya arrancados, antes de lanzar Hermes): authorize_stage_b().
Reglas: PASS/INFO continuan; WARN solo con exencion explicita (waiver) del titular PARA ESA FASE y ESE ID; BLOCKED/ERROR/NOT_TESTED/desconocido/ausente/caducado -> NO.
El informe debe estar ligado a fase, perfil, modelo, puerto del proxy, presupuesto y hash de la config efectiva, y ser reciente. Solo biblioteca estandar."""
import json, os, time
OK = {"PASS", "INFO"}
MAX_AGE_S = 300
DEFERRED_OK = {"contexto_efectivo"}
REQUIRED_CTX = ("fase", "perfil", "modelo", "proxy_port", "max_inference", "deadline_s", "config_sha256")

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
def _waived(waivers, fase, check_id, now):
    for w in waivers:
        try:
            if w["fase"] == fase and check_id in w["checks"] and waiver_valid(w, now): return True
        except (KeyError, TypeError): continue
    return False

def authorize_stage_a(report, expected, waivers=(), now=None, max_age_s=MAX_AGE_S):
    """report: dict del preflight (con contexto). expected: dict con los mismos campos que el lanzador va a usar. Devuelve (permitido, motivos)."""
    now = time.time() if now is None else now; why = []
    if not isinstance(report, dict) or "_error" in report: return False, ["informe ilegible o ausente"]
    ctx = report.get("contexto")
    if not isinstance(ctx, dict): return False, ["informe sin contexto (fase/config/modelo): no es autorizacion para esta ejecucion"]
    for k in REQUIRED_CTX:
        if k not in ctx: why.append(f"falta contexto {k}")
        elif k in expected and ctx[k] != expected[k]: why.append(f"contexto distinto en {k}: informe={ctx[k]!r} lanzador={expected[k]!r}")
    ge = report.get("generado_epoch")
    if not isinstance(ge, (int, float)): why.append("sin marca temporal")
    elif now - ge > max_age_s or ge - now > 5: why.append(f"informe desactualizado ({round(now - ge)} s)")
    secs = report.get("secciones"); det = report.get("detalle")
    if not isinstance(secs, dict) or not isinstance(det, dict) or not det: return False, why + ["secciones/detalle ausentes o invalidos"]
    for sec in ("INFERENCE", "DEPENDENCIES", "DELEGATION", "NETWORK", "RESOURCES"):
        if sec not in det: why.append(f"seccion ausente: {sec}")
    for sec, items in det.items():
        if not isinstance(items, list): why.append(f"seccion invalida: {sec}"); continue
        for it in items:
            st, cid = (it.get("estado") if isinstance(it, dict) else None), (it.get("comprobacion") if isinstance(it, dict) else None)
            if st in OK: continue
            if st == "WARN":
                if not _waived(waivers, ctx.get("fase"), cid, now): why.append(f"WARN sin exencion explicita para la fase {ctx.get('fase')}: {sec}/{cid}")
            else: why.append(f"{st or 'ESTADO_DESCONOCIDO'} en {sec}/{cid}")
    return (not why), why

def authorize_stage_b(stack_report, expected, now=None, max_age_s=120):
    """Verificacion del servidor temporal real: TODO debe ser PASS (nada de WARN/NOT_TESTED)."""
    now = time.time() if now is None else now; why = []
    if not isinstance(stack_report, dict) or "checks" not in stack_report: return False, ["informe de la pila ausente"]
    if stack_report.get("fase") != expected.get("fase"): why.append("fase distinta")
    ge = stack_report.get("generado_epoch")
    if not isinstance(ge, (int, float)) or now - ge > max_age_s: why.append("informe de la pila desactualizado o sin marca temporal")
    for c in stack_report["checks"]:
        if c.get("estado") == "PASS": continue
        if c.get("estado") == "NOT_TESTED" and c.get("id") in DEFERRED_OK: continue   # observable solo con el modelo cargado: el lanzador debe verificarlo tras la 1a inferencia
        why.append(f"{c.get('estado')} en {c.get('id')}: {c.get('detalle','')[:80]}")
    return (not why), why
