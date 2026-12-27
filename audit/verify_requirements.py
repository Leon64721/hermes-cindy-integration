"""Verificador DETERMINISTA de requisitos HMA-07R. No arranca Hermes ni Ollama, no usa red. Lee audit/requirements_spec.py, evalua comprobaciones automaticas contra el repositorio y
TEST_INVENTORY.json, y escribe HMA07R_REQUIREMENTS.json / HMA07R_TRACEABILITY.csv / HMA07R_COMPLIANCE.md.
Independencia: este script lo escribio el implementador => NO es una revision independiente (INDEPENDENT_HUMAN_OR_MODEL_REVIEW_PENDING). Un PASS solo se concede si pasan las comprobaciones automaticas Y el tope (cap) declarado lo permite."""
import csv, fnmatch, glob, json, os, re, socket, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "audit")); sys.path.insert(0, os.path.join(ROOT, "adapters")); sys.path.insert(0, os.path.join(ROOT, "reports"))
import requirements_spec as spec
BASE = "2c15d558ee1bd6641e41d8878c83de2de071a575"
def git(*a): return subprocess.run(["git"] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
def rd(p): return open(os.path.join(ROOT, p), encoding="utf-8", errors="replace").read()
TI = json.load(open("audit/TEST_INVENTORY.json", encoding="utf-8")); TEST = {t["id"]: t["resultado_observado"] for t in TI["pruebas"]}
HEAD_FILES = set(git("ls-tree", "-r", "--name-only", "HEAD").split("\n")); COMMITS = git("rev-list", "--reverse", BASE + "..HEAD").split()
IMPL = COMMITS[0] if COMMITS else "NO_COMMIT"
START = time.mktime(time.strptime("2026-12-27", "%Y-%m-%d"))
def newest(root, skip=("__pycache__", ".git")):
    n = 0
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in skip]
        for f in fs:
            try: n = max(n, os.stat(os.path.join(d, f)).st_mtime)
            except OSError: pass
    return n
def listening(port):
    s = socket.socket(); s.settimeout(0.5)
    try: return s.connect_ex(("127.0.0.1", port)) == 0
    finally: s.close()
def check(c):
    k = c[0]; a = c[1:]
    try:
        if k == "exists": return os.path.exists(a[0]), a[0]
        if k == "absent_glob": g = glob.glob(a[0]); return not g, f"{a[0]} -> {len(g)} coincidencias"
        if k == "glob_exists": g = glob.glob(a[0]); return bool(g), f"{a[0]} -> {len(g)}"
        if k == "contains": return a[1] in rd(a[0]), f"'{a[1][:40]}' en {a[0]}"
        if k == "not_contains": return a[1] not in rd(a[0]), f"'{a[1][:40]}' ausente en {a[0]}"
        if k == "notin_git": return a[0] not in HEAD_FILES, f"{a[0]} no versionado en HEAD"
        if k == "git_ignored": return subprocess.run(["git", "check-ignore", "-q", a[0]]).returncode == 0, f"{a[0]} ignorado"
        if k == "git_branch": return subprocess.run(["git", "rev-parse", "--verify", "-q", a[0]], capture_output=True).returncode == 0, a[0]
        if k == "git_main_is": return git("rev-parse", "main").strip() == a[0], "main == baseline"
        if k == "git_count_baseline": n = len([x for x in git("ls-tree", "-r", "--name-only", BASE).split("\n") if x]); return n == a[0], f"{n} archivos en baseline"
        if k == "git_no_new_in": ns = [l for l in git("diff", "--name-status", BASE, "HEAD", "--", a[0]).split("\n") if l.startswith("A")]; return not ns, f"{len(ns)} archivos nuevos en {a[0]}"
        if k == "git_baseline_contains": return a[1] in git("show", f"{BASE}:{a[0]}"), f"baseline:{a[0]} contiene '{a[1][:30]}'"
        if k == "json_ok": json.loads(rd(a[0])); return True, a[0]
        if k == "hash_hex": return bool(re.fullmatch(r"[0-9a-f]{64}", json.loads(rd(a[0])).get(a[1], ""))), f"{a[1]} sha256"
        if k == "order_in_file": s = rd(a[0]); return 0 <= s.find(a[1]) < s.find(a[2]), f"'{a[1][:25]}' antes de '{a[2][:25]}'"
        if k == "no_listener": return not listening(a[0]), f"puerto {a[0]} libre"
        if k == "no_process": o = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {a[0]}", "/NH"], capture_output=True, text=True, encoding="mbcs", errors="replace").stdout; return a[0].lower() not in o.lower(), f"{a[0]} no activo"
        if k == "admin_false":
            import ctypes; return not ctypes.windll.shell32.IsUserAnAdmin(), "proceso sin administrador"
        if k == "hermes_src_unmodified": p = os.path.join(os.environ["LOCALAPPDATA"], "hermes", "hermes-agent"); n = newest(p); return n < START, f"archivo mas reciente: {time.strftime('%Y-%m-%d %H:%M', time.localtime(n))}"
        if k == "ollama_models_unchanged": n = newest(r"E:\Ollama_Models"); return n < START, f"mtime mas reciente {time.strftime('%Y-%m-%d', time.localtime(n))}"
        if k == "scan_clean": d = json.load(open("audit/SECURITY_SCAN.json", encoding="utf-8")); b = [h for h in d["hallazgos"] if h["gravedad"] in ("CRITICAL", "HIGH")]; return not b, f"{len(b)} CRITICAL/HIGH ({d['referencia'][:12]})"
        if k == "manifest_ok": d = json.load(open("audit/REPOSITORY_MANIFEST.json", encoding="utf-8")); return len(d["archivos"]) == a[0] and all(e.get("clase") for e in d["archivos"]), f"{len(d['archivos'])} entradas"
        if k == "yaml_single_agent":
            import config_compose as cc; cfg = cc.load_unique(rd(a[0])); return isinstance(cfg.get("agent"), dict), "una unica seccion agent (load_unique no detecto duplicados)"
        if k == "tiempos_ok":
            import config_compose as cc; T = cc.TIEMPOS; return (T["compat"]["max_inference"], T["compat"]["proxy_deadline_s"], T["pilot"]["max_inference"], T["pilot"]["proxy_deadline_s"]) == (4, 420, 8, 1200), "4/420 y 8/1200"
        if k == "violations_are": n = sum(1 for l in open(a[0], encoding="utf-8") if json.loads(l).get("clase") == "violacion"); return n == a[1], f"{n} violaciones"
        if k == "state_valid":
            import state_tools as st; e = st.validate(json.load(open("reports/CURRENT_STATE.json", encoding="utf-8"))); return not e, f"errores: {e}"
        if k == "state_has_projects": d = json.load(open("reports/CURRENT_STATE.json", encoding="utf-8")); return {"hermes", "videos", "papers"} <= set(d["projects"]), "hermes/videos/papers"
        if k in ("policy_a_empty_rejected", "policy_a_expected_incomplete_rejected", "policy_b_empty_rejected"):
            import launch_authorization as la; now_ = time.time(); ctx = {"fase": "compat", "perfil": "p", "modelo": "m", "proxy_port": 1, "max_inference": 4, "deadline_s": 420, "config_sha256": "a"}
            if k == "policy_b_empty_rejected": ok_, _ = la.authorize_stage_b({"fase": "compat", "generado_epoch": now_, "checks": []}, {"fase": "compat"}, now=now_); return (not ok_), "informe de pila vacio " + ("rechazado" if not ok_ else "ACEPTADO (fail-open)")
            rep = {"contexto": ctx, "generado_epoch": now_, "secciones": {}, "detalle": {s_: [] for s_ in ("INFERENCE", "DEPENDENCIES", "DELEGATION", "NETWORK", "RESOURCES")}}
            if k == "policy_a_empty_rejected": ok_, _ = la.authorize_stage_a(rep, dict(ctx), now=now_); return (not ok_), "secciones vacias " + ("rechazadas" if not ok_ else "ACEPTADAS (fail-open)")
            rep["detalle"] = {s_: [{"estado": "PASS", "comprobacion": "c"}] for s_ in rep["detalle"]}; ok_, _ = la.authorize_stage_a(rep, {"fase": "compat"}, now=now_); return (not ok_), "expected incompleto " + ("rechazado" if not ok_ else "ACEPTADO (fail-open)")
        if k == "waiver_bound_to":
            import inspect, launch_authorization as la; return a[0] in inspect.getsource(la.waiver_digest), f"sello de la exencion incluye '{a[0]}'"
        if k == "gate_checks_returncode":
            src = rd("multiagent_research/hma_launch_gate.py"); return "returncode" in src.split("def run_preflight")[1].split("def evaluate")[0], "run_preflight comprueba el codigo de salida"
        if k == "no_abs_paths": bad = [f for f in a[0] if re.search(r"E:\\\\?PROYECTOS|C:\\\\?Users|LEON6", rd(f))]; return not bad, f"{len(bad)} archivos con ruta absoluta {bad}"
    except Exception as e: return False, f"{k}: excepcion {type(e).__name__}: {e}"
    return False, f"comprobacion desconocida {k}"
def tests_status(spec_str):
    if not spec_str: return None, ""
    allr = []; missing = []
    for pat in [x.strip() for x in spec_str.split(",") if x.strip()]:
        ids = [i for i in TEST if fnmatch.fnmatch(i, pat)]
        if not ids: missing.append(pat)
        allr += [TEST[i] for i in ids]
    if missing: return False, f"patrones sin prueba: {missing}"
    return all(r == "PASS" for r in allr), f"{len(allr)} pruebas, {sum(r == 'PASS' for r in allr)} PASS"
now = time.strftime("%Y-%m-%dT%H:%M:%S%z"); out = []
for r in spec.L:
    det = []; ok = True
    for c in r["auto"]:
        g, msg = check(tuple(c)); det.append(("OK " if g else "FALLA ") + msg); ok &= g
    tg, tmsg = tests_status(r["test_ids"])
    if tg is not None: det.append(("OK " if tg else "FALLA ") + tmsg); ok &= bool(tg)
    result = "FAIL" if not ok else r["cap"]
    if result == "PASS" and not r["auto"] and tg is None and r["evidence_level"] in ("SELF_ATTESTED", "EXTERNAL_PENDING"): result = "PARTIAL"
    reviewer = "verify_requirements.py (determinista, escrito por el implementador)"
    indep = "NO_INDEPENDIENTE (script del implementador); revision independiente previa: audit/AUDITOR_HMA07R.md (subagente, version anterior a las 7 correcciones); INDEPENDENT_HUMAN_OR_MODEL_REVIEW_PENDING (Monica)"
    out.append({**{k: v for k, v in r.items() if k != "auto"}, "result": result, "checks_ejecutados": det, "implementation_commit": IMPL, "reviewer": reviewer, "review_independence": indep, "last_verified_at": now})
json.dump({"generado": now, "baseline": BASE, "implementation_commit": IMPL, "head": git("rev-parse", "HEAD").strip(), "total": len(out), "requisitos": out}, open("audit/HMA07R_REQUIREMENTS.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
F = ["requirement_id", "source_section", "requirement_summary", "requirement_type", "priority", "acceptance_criteria", "implementation_files", "evidence_files", "test_ids", "result", "evidence_level", "implementation_commit", "reviewer", "review_independence", "limitation", "corrective_action", "last_verified_at"]
with open("audit/HMA07R_TRACEABILITY.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=F, extrasaction="ignore"); w.writeheader(); [w.writerow(r) for r in out]
from collections import Counter
C = Counter(r["result"] for r in out); fails = [r for r in out if r["result"] == "FAIL"]
print("requisitos", len(out), dict(C)); [print("FAIL", r["requirement_id"], r["checks_ejecutados"]) for r in fails]
