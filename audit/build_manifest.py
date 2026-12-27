"""Inventario y analisis ESTATICO del repositorio (no ejecuta ningun archivo del repo). Base: archivos versionados en el commit publicado (baseline) + diferencias con el arbol de trabajo.
Salida: audit/REPOSITORY_MANIFEST.json y los datos para audit/REPOSITORY_AUDIT.md. Solo biblioteca estandar (ast, re, hashlib, subprocess->git)."""
import ast, collections, hashlib, json, os, re, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); BASELINE = "2c15d558ee1bd6641e41d8878c83de2de071a575"
def git(*a):
    return subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
def classify(p):
    b = os.path.basename(p); pl = p.lower()
    if pl.startswith("multiagent_research/docs_oficiales/") or pl.startswith("multiagent_research/papers/"): return "EXTERNAL_DOCUMENTATION"
    if pl.startswith("sandbox/workspace_synth/"): return "SYNTHETIC_INPUT"
    if "/_ref/" in pl or "/_ref_oculta/" in pl: return "EXPERIMENT_RESULT"
    if b in (".gitignore",) or pl.endswith((".yaml", ".yml")) or pl.startswith(("profiles/", "templates/")): return "CONFIGURATION"
    if b.startswith("test_") or "/test_" in pl: return "TEST"
    if pl.endswith((".py", ".ps1")): return "SOURCE_CODE"
    if pl.endswith(".md"): return "DOCUMENTATION"
    if pl.startswith(("audit/tasks/",)) or pl.endswith((".log", ".jsonl", ".err", ".txt.err")) or "stdout" in b: return "GENERATED_ARTIFACT"
    if pl.endswith((".json", ".csv", ".txt")) : return "EXPERIMENT_RESULT" if pl.startswith(("pilots/", "benchmarks/", "reports/", "multiagent_research/")) else "UNKNOWN"
    return "UNKNOWN"
def analyze_py(path):
    src = open(path, encoding="utf-8", errors="replace").read(); out = {"lineas": src.count("\n") + 1}
    try: t = ast.parse(src)
    except SyntaxError as e: out["error_sintaxis"] = str(e)[:60]; return out
    imps = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Import): imps.update(a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module: imps.add(n.module.split(".")[0])
    out["imports"] = sorted(imps); L = src.lower()
    out["procesos_externos"] = "subprocess" in imps; out["red"] = bool(imps & {"urllib", "http", "socket", "requests", "httpx"}); out["escribe_archivos"] = bool(re.search(r"open\([^)]*['\"][wa]b?['\"]|\.write\(|os\.replace|shutil\.(copy|move)|os\.remove|makedirs", src))
    out["timeouts"] = "timeout" in L or "deadline" in L; out["cancelacion"] = bool(re.search(r"cancel|taskkill|terminate|kill\(", L)); out["restauracion"] = bool(re.search(r"restor|restaur|finally:|\.bak", L))
    out["manejo_errores"] = "try:" in src and "except" in src; out["rutas_absolutas"] = len(re.findall(r"[A-Za-z]:\\\\?\\?(PROYECTOS|Users|Program)", src))
    return out
def analyze_ps1(path):
    s = open(path, encoding="utf-8", errors="replace").read(); L = s.lower()
    return {"lineas": s.count("\n") + 1, "procesos_externos": bool(re.search(r"start-process|& |invoke-expression|iex ", L)), "red": bool(re.search(r"invoke-webrequest|invoke-restmethod|webclient|curl|ollama pull", L)), "escribe_archivos": bool(re.search(r"out-file|set-content|add-content|>>|> ", L)),
            "timeouts": "timeout" in L or "waitforexit" in L, "cancelacion": bool(re.search(r"stop-process|kill", L)), "restauracion": "finally" in L, "manejo_errores": "try" in L and "catch" in L, "admin_check": "isinrole" in L or "administrator" in L}
files = [f for f in git("ls-tree", "-r", "--name-only", BASELINE).splitlines() if f]; cur = set(git("ls-files").splitlines())
status = {}
for line in git("status", "--porcelain", "-uall").splitlines(): status[line[3:].strip().strip('"')] = line[:2]
tests = {os.path.basename(f) for f in files if os.path.basename(f).startswith("test_")}
M = {"baseline_commit": BASELINE, "rama": git("branch", "--show-current").strip(), "head": git("rev-parse", "HEAD").strip(), "generado": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "archivos": []}
by_class = collections.Counter(); by_dir = collections.Counter(); size_dir = collections.Counter()
for f in files:
    p = os.path.join(ROOT, f); present = os.path.exists(p); c = classify(f); d = f.split("/")[0] if "/" in f else "."; sz = os.path.getsize(p) if present else 0
    e = {"ruta": f, "clase": c, "bytes": sz, "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest() if present else None, "en_arbol_de_trabajo": present, "estado_git": status.get(f, "")}
    if present and f.endswith(".py") and c in ("SOURCE_CODE", "TEST"): e["analisis"] = analyze_py(p)
    elif present and f.endswith(".ps1"): e["analisis"] = analyze_ps1(p)
    if c == "SOURCE_CODE" and f.endswith(".py"): stem = os.path.splitext(os.path.basename(f))[0]; e["prueba_asociada"] = sorted(t for t in tests if stem.replace("hma_", "").split("_")[0] in t)[:3]
    M["archivos"].append(e); by_class[c] += 1; by_dir[d] += 1; size_dir[d] += sz
M["resumen"] = {"versionados_en_baseline": len(files), "versionados_ahora": len(cur), "por_clase": dict(by_class), "archivos_por_directorio": dict(by_dir), "bytes_por_directorio": dict(size_dir)}
new_after = sorted(f for f in cur if f not in set(files)); mod = sorted(f for f, s_ in status.items() if f in set(files) and s_.strip() in ("M", "MM", "AM", "D", "RM")); untracked = sorted(f for f, s_ in status.items() if s_ == "??")
M["despues_del_push"] = {"versionados_nuevos_desde_baseline": new_after, "modificados": mod, "no_versionados_nuevos": untracked}
M["excluidos_por_gitignore"] = sorted(git("ls-files", "--others", "--ignored", "--exclude-standard", "--directory").splitlines())
json.dump(M, open(os.path.join(ROOT, "audit", "REPOSITORY_MANIFEST.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps(M["resumen"], ensure_ascii=False)[:900]); print("nuevos:", len(new_after), "modificados:", len(mod), "no versionados:", len(untracked), "excluidos:", len(M["excluidos_por_gitignore"]))
