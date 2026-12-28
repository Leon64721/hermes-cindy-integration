"""Cobertura de revision de archivos de la rama (vs baseline). Los campos booleanos son VERDADEROS solo si la comprobacion se hizo: lectura integral manual (lista MANUAL_FULL_READ, leida en esta pasada de auditoria) o validacion automatica (parse/compilacion/escaneo/hash). Solo biblioteca estandar."""
import ast, csv, hashlib, json, os, py_compile, re, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); os.chdir(ROOT); BASE = "2c15d558ee1bd6641e41d8878c83de2de071a575"
MANUAL_FULL_READ = {"adapters/launch_authorization.py", "multiagent_research/hma_launch_gate.py", "adapters/stack_verify.py", "adapters/config_compose.py", "adapters/inference_proxy.py", "adapters/hermes_preflight_v2.py", "multiagent_research/hma_real.py", "adapters/netcheck.py", "adapters/hma_lifecycle.py"}
FINDINGS = {"adapters/launch_authorization.py": "F01,F02,F03 (corregidos/mitigados en HMA-07R2)", "multiagent_research/hma_launch_gate.py": "F04 (corregido)", "adapters/config_compose.py": "F05 (corregido)", "adapters/inference_proxy.py": "F06,F07,D01 (corregidos)", "adapters/netcheck.py": "nuevo (F03)", "adapters/hma_lifecycle.py": "nuevo (F06,D01)", "multiagent_research/hma_real.py": "RUNTIME_NOT_TESTED: nunca ejecutado", "adapters/hermes_preflight_v2.py": "F04/F03 (informe por run_id, red observada)", "adapters/stack_verify.py": "(sin hallazgos propios; entorno del servidor no observable)", "multiagent_research/test_proxy_hardening.py": "T01", "multiagent_research/test_proxy.py": "T01", "governance/HMA08_REFERENCE_HASH.json": "G01"}
SEC = re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----\\s*[A-Za-z0-9+/=]{20,}|(?i:authorization\s*[:=]\s*bearer)")
def git(*a): return subprocess.run(["git"] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
def sha(b): return hashlib.sha256(b).hexdigest()
names = {}
for line in git("diff", "--name-status", BASE).splitlines() + git("diff", "--cached", "--name-status", BASE).splitlines() + [("A\t" + f) for f in git("ls-files", "--others", "--exclude-standard").splitlines() if not f.startswith("audit/tasks/")]:
    st, f = line.split("\t")[0], line.split("\t")[-1]; names[f] = st[0]
rows = []
for f in sorted(names):
    st = names[f]; old = sha(subprocess.run(["git", "show", f"{BASE}:{f}"], capture_output=True).stdout) if st != "A" else ""
    exists = os.path.exists(f); data = open(f, "rb").read() if exists else b""; new = sha(data) if exists else ("(eliminado)" if st == "D" else "")
    ext = os.path.splitext(f)[1].lower(); ok = None; why = ""
    try:
        if not exists: ok, why = True, "archivo eliminado de la rama (se conserva en main)"
        elif ext == ".py": compile(data, f, "exec"); ok = True; why = "compila (ast)"
        elif ext == ".json": json.loads(data.decode("utf-8-sig")); ok = True; why = "JSON valido"
        elif ext == ".jsonl": [json.loads(l) for l in data.decode("utf-8").splitlines() if l.strip()]; ok = True; why = "JSONL valido"
        elif ext == ".csv": list(csv.reader(data.decode("utf-8").splitlines())); ok = True; why = "CSV legible"
        elif ext in (".yaml", ".yml"): sys.path.insert(0, "adapters"); import config_compose as cc; cc.load_unique(data.decode("utf-8")); ok = True; why = "YAML valido sin claves duplicadas"
        else: ok = bool(data.strip()); why = "no vacio"
    except Exception as e: ok, why = False, f"{type(e).__name__}"
    secret = bool(exists and SEC.search(data.decode("utf-8", "replace")))
    manual = f in MANUAL_FULL_READ
    method = ("MANUAL_FULL_READ + AUTOMATED (" if manual else "AUTOMATED_ONLY (") + why + ("; sin patron de secreto" if not secret else "; PATRON DE SECRETO") + ")"
    rows.append({"path": f, "file_type": ext.lstrip(".") or "txt", "old_hash": old, "new_hash": new, "review_method": method, "complete_content_checked": "true" if manual else "false (solo validacion automatica)", "dependencies_checked": "true (imports y atributos usados verificados por lectura)" if manual else "false",
                 "findings": FINDINGS.get(f, ""), "reviewer": "implementador (Cindy); NO independiente", "status": ("REVIEWED_FULL_BY_IMPLEMENTER" if manual else ("AUTOMATED_PASS" if ok and not secret else "AUTOMATED_FAIL"))})
with open("audit/FILE_REVIEW_COVERAGE.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
from collections import Counter
print(len(rows), "archivos", dict(Counter(r["status"] for r in rows)), "| lectura integral:", sum(r["complete_content_checked"] == "true" for r in rows))
