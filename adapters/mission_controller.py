"""Controlador determinista de misiones (HMA-10, extension sencilla del adaptador).
NO toma decisiones cientificas: ejecuta una cola de tareas AUTORIZADAS con presupuesto, recursos, una tarea pesada a la vez,
plazos, cancelacion, reintentos limitados (max 2 por tarea), validacion del entregable, persistencia y recuperacion.
No es un servicio: se invoca desde un proceso del usuario/Cindy y termina. No arranca nada por su cuenta."""
import json, os, threading, time
STATES = ("PENDING", "READY", "RUNNING", "VALIDATING", "COMPLETED", "FAILED", "BLOCKED", "WAITING_FOR_USER_DECISION")
TERMINAL = {"COMPLETED", "FAILED", "BLOCKED", "WAITING_FOR_USER_DECISION"}
MAX_ATTEMPTS = 2   # tope duro: nunca se aumenta automaticamente
def _save(path, obj):
    tmp = path + ".tmp"; open(tmp, "w", encoding="utf-8").write(json.dumps(obj, ensure_ascii=False, indent=1))
    for i in range(12):
        try: os.replace(tmp, path); return
        except PermissionError: time.sleep(0.04)
    raise PermissionError(path)
def _load(path):
    for i in range(8):
        try: return json.load(open(path, encoding="utf-8"))
        except PermissionError: time.sleep(0.05)
    raise PermissionError(path)
def new_mission(path, mission_id, tasks, max_inferences, max_seconds):
    """tasks: [{id, deps?, inferences?(estimadas), timeout_s?}]. Rechaza ids duplicados y dependencias inexistentes o ciclicas."""
    ids = [t["id"] for t in tasks]
    if len(set(ids)) != len(ids): raise ValueError("ids duplicados")
    for t in tasks:
        for d in t.get("deps", []):
            if d not in ids: raise ValueError(f"dependencia inexistente {d}")
    seen = set(); pend = list(tasks)
    while pend:   # orden topologico: detecta ciclos
        prog = [t for t in pend if all(d in seen for d in t.get("deps", []))]
        if not prog: raise ValueError("dependencias ciclicas")
        for t in prog: seen.add(t["id"]); pend.remove(t)
    m = {"id": mission_id, "created": time.time(), "max_inferences": max_inferences, "max_seconds": max_seconds, "used_inferences": 0, "elapsed_s": 0.0, "status": "READY",
         "tasks": [{"id": t["id"], "deps": list(t.get("deps", [])), "state": "PENDING", "attempts": 0, "est_inferences": t.get("inferences", 1), "timeout_s": t.get("timeout_s", 120), "result": None, "error": None, "history": []} for t in tasks]}
    _save(path, m); return m
def recover(m):
    """Una tarea RUNNING/VALIDATING al reabrir es una interrupcion: vuelve a READY consumiendo un intento (sin saltarse el tope)."""
    for t in m["tasks"]:
        if t["state"] in ("RUNNING", "VALIDATING"):
            t["history"].append(f"interrumpida en {t['state']}"); t["state"] = "READY" if t["attempts"] < MAX_ATTEMPTS else "BLOCKED"
            if t["state"] == "BLOCKED": t["error"] = "interrumpida y sin intentos"
    return m
def _by_id(m): return {t["id"]: t for t in m["tasks"]}
def run(path, executors, validators=None, resources=None, cancel_file=None, ram_min_gib=5.0, clock=time.monotonic):
    """executors[id](task_dict) -> {"result":..., "inferences":int} | {"needs_user": "motivo"}; lanza excepcion = fallo del intento.
    validators[id](result) -> (ok, motivo). resources() -> RAM libre GiB. Devuelve la mision persistida."""
    validators = validators or {}; m = recover(_load(path)); t_start = clock(); base_elapsed = m["elapsed_s"]
    def persist(): m["elapsed_s"] = base_elapsed + (clock() - t_start); _save(path, m)
    while True:
        T = _by_id(m)
        for t in m["tasks"]:   # PENDING -> READY cuando las dependencias estan COMPLETED; bloqueo si una dependencia fallo
            if t["state"] == "PENDING":
                ds = [T[d]["state"] for d in t["deps"]]
                if all(s == "COMPLETED" for s in ds): t["state"] = "READY"
                elif any(s in ("FAILED", "BLOCKED") for s in ds): t["state"] = "BLOCKED"; t["error"] = "dependencia fallida"
        ready = [t for t in m["tasks"] if t["state"] == "READY"]
        if not ready: break
        if cancel_file and os.path.exists(cancel_file):
            for t in m["tasks"]:
                if t["state"] in ("PENDING", "READY"): t["state"] = "BLOCKED"; t["error"] = "cancelada"
            m["status"] = "BLOCKED"; persist(); return m
        if base_elapsed + (clock() - t_start) >= m["max_seconds"]:
            for t in ready: t["state"] = "WAITING_FOR_USER_DECISION"; t["error"] = "presupuesto de tiempo agotado"
            m["status"] = "WAITING_FOR_USER_DECISION"; persist(); return m
        t = ready[0]
        if m["used_inferences"] + t["est_inferences"] > m["max_inferences"]:
            t["state"] = "WAITING_FOR_USER_DECISION"; t["error"] = "presupuesto de inferencias agotado (no se amplia automaticamente)"; persist(); continue
        if resources and resources() < ram_min_gib:
            t["state"] = "BLOCKED"; t["error"] = f"RAM libre < {ram_min_gib} GiB"; persist(); continue
        t["state"] = "RUNNING"; t["attempts"] += 1; persist(); out = {}
        def work():
            try: out["v"] = executors[t["id"]](dict(t))
            except Exception as e: out["e"] = f"{type(e).__name__}: {e}"
        th = threading.Thread(target=work, daemon=True); th.start(); th.join(t["timeout_s"])
        if th.is_alive():
            t["history"].append("timeout"); t["error"] = "timeout"; t["state"] = "READY" if t["attempts"] < MAX_ATTEMPTS else "FAILED"; persist(); continue   # el hilo huerfano no se puede matar: se registra
        if "e" in out:
            t["history"].append(out["e"]); t["error"] = out["e"]; t["state"] = "READY" if t["attempts"] < MAX_ATTEMPTS else "FAILED"; persist(); continue
        v = out["v"]; m["used_inferences"] += int(v.get("inferences", 0))
        if "needs_user" in v: t["state"] = "WAITING_FOR_USER_DECISION"; t["error"] = v["needs_user"]; persist(); continue
        t["state"] = "VALIDATING"; persist()
        ok, why = validators.get(t["id"], lambda r: (True, "sin validador"))(v.get("result"))
        if ok: t["state"] = "COMPLETED"; t["result"] = v.get("result"); t["error"] = None
        else:
            t["history"].append("validacion: " + str(why)); t["error"] = str(why); t["state"] = "READY" if t["attempts"] < MAX_ATTEMPTS else "FAILED"
        persist()
    st = {t["state"] for t in m["tasks"]}
    m["status"] = "COMPLETED" if st == {"COMPLETED"} else ("WAITING_FOR_USER_DECISION" if "WAITING_FOR_USER_DECISION" in st else ("FAILED" if "FAILED" in st else "BLOCKED"))
    persist(); return m
