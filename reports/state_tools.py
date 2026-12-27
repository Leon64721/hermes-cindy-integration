"""Estado vigente unico (CURRENT_STATE.json v2) + historial (HISTORY.jsonl) con escritura atomica y validacion de coherencia. Solo biblioteca estandar."""
import datetime, hashlib, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adapters"))
import hma_paths as hp
STATE = os.path.join(hp.REPORTS, "CURRENT_STATE.json"); HISTORY = os.path.join(hp.REPORTS, "HISTORY.jsonl")
REQUIRED = ("schema_version", "updated_at", "current_stage", "current_task", "status", "completed_stages", "active_processes", "verified_configuration", "blockers", "pending_decisions", "next_authorized_action", "last_verified_checkpoint", "references", "operations", "projects")
TERMINAL = {"COMPLETED", "PASS", "FAIL", "CLOSED", "SUPERSEDED"}
def now_iso(): return datetime.datetime.now().astimezone().isoformat(timespec="seconds")
def atomic_write(path, obj_or_text):
    text = obj_or_text if isinstance(obj_or_text, str) else json.dumps(obj_or_text, indent=1, ensure_ascii=False)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f: f.write(text); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)
    if open(path, encoding="utf-8").read() != text: raise IOError("relectura distinta de lo escrito")
def validate(st):
    """Devuelve lista de errores de coherencia ([] = coherente)."""
    e = []
    for k in REQUIRED:
        if k not in st: e.append(f"falta {k}")
    if e: return e
    if st["schema_version"] != 2: e.append("schema_version distinto de 2")
    try:
        dt = datetime.datetime.fromisoformat(st["updated_at"])
        if dt.tzinfo is None: e.append("updated_at sin zona horaria")
    except Exception: e.append("updated_at invalido")
    ops = st["operations"]
    if not isinstance(ops, dict): return e + ["operations no es un objeto"]
    pend_ids = set()
    for p in st["pending_decisions"] + st["blockers"]:
        for o in (p.get("ops") or []): pend_ids.add(o)
        if p.get("id") in ops and ops[p["id"]] in TERMINAL: e.append(f"{p['id']} aparece pendiente y {ops[p['id']]}")
    for o in pend_ids:
        if ops.get(o) in TERMINAL: e.append(f"operacion {o} es {ops[o]} pero figura en pendientes/bloqueos")
    for stage in st["completed_stages"]:
        if ops.get(stage, "COMPLETED") not in TERMINAL: e.append(f"etapa {stage} figura completada pero su operacion es {ops.get(stage)}")
    cur = st["current_stage"]
    if cur in st["completed_stages"]: e.append("current_stage no puede estar en completed_stages")
    for must in ("B08", "B09", "B10", "B11"):
        if ops.get(must) != "COMPLETED": e.append(f"{must} debe constar COMPLETED")
    if ops.get("VIDEOS_10") != "COMPLETED": e.append("los 10 videos deben constar COMPLETED")
    if "pending" in json.dumps(st["projects"].get("videos", {})).lower() and st["projects"]["videos"].get("pendientes_confirmados", 0) not in (0, "0"): e.append("videos con pendientes confirmados inconsistentes")
    return e
def sha256_file(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
