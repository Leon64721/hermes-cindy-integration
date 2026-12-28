"""Escaneo LOCAL de higiene del repositorio (no usa servicios externos). Lee blobs del commit indicado con `git grep` y DESCARTA el contenido de cada coincidencia: solo se registra categoria, archivo, linea aproximada, gravedad y accion.
Uso: python security_scan.py [commit|--worktree]. Salidas: audit/SECURITY_SCAN.md y audit/SECURITY_SCAN.json (sin valores)."""
import collections, json, os, re, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REF = sys.argv[1] if len(sys.argv) > 1 else "2c15d558ee1bd6641e41d8878c83de2de071a575"
PAT = [("TOKEN_CONOCIDO", "CRITICAL", r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}", "revocar y detener toda publicacion"),
       ("CLAVE_PRIVADA", "CRITICAL", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "revocar y detener toda publicacion"),
       ("CREDENCIAL_ASIGNADA", "HIGH", r"(?i)(api[_-]?key|client_secret|passw(or)?d|passwd|access[_-]?token|secret[_-]?key)[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_\-./+]{12,}", "revisar manualmente (suele ser texto de ejemplo o variable)"),
       ("CABECERA_AUTORIZACION", "HIGH", r"(?i)authorization[\"']?\s*[:=]\s*[\"']?(bearer|basic)\s+[A-Za-z0-9._~+/=-]{10,}", "revisar manualmente"),
       ("COOKIE", "HIGH", r"(?i)(set-cookie|cookie)[\"']?\s*:\s*[A-Za-z0-9_.-]+=[A-Za-z0-9%._-]{8,}", "revisar manualmente"),
       ("CORREO_ELECTRONICO", "MEDIUM", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}", "comprobar si es dato personal (ignorar noreply/ejemplos)"),
       ("IDENTIFICADOR_FINANCIERO", "MEDIUM", r"\b7044848\b|(?i)\b(iban|swift)\b\s*[:=]?\s*[A-Z]{2}\d{2}|(?i)(cuenta|account|login)[ _:=#]{1,4}\d{6,}", "retirar del repositorio si es real"),
       ("REFERENCIA_PROYECTO_RESTRINGIDO", "MEDIUM", r"(?i)\bholdout\b|PAPER SQX|MT5 Live|OANDA|REGISTRO_EDGES|MESA DE QUANTS", "comprobar que solo hay nombres, no datos"),
       ("RUTA_USUARIO_WINDOWS", "LOW", r"C:[\\/]+Users[\\/]+LEON6", "sustituir por variables/rutas relativas en documentos publicos (revela nombre de usuario)"),
       ("RUTA_PROYECTO_ABSOLUTA", "LOW", r"E:[\\/]+PROYECTOS", "sustituir por rutas relativas en codigo (portabilidad)"),
       ("IDENTIFICADOR_DE_SESION", "LOW", r"local-[0-9a-f]{40,}", "sintetico; revisar si identifica una sesion real")]
FILE_PAT = re.compile(r"(\.env($|\.)|\.pem$|\.pfx$|\.p12$|\.key$|\.db$|\.sqlite|auth\.json$|cookies?(\.|$)|credentials?(\.|$)|id_rsa)", re.I)
def git(*a): return subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
F = []
if REF == "--staged":
    files = git("diff", "--cached", "--name-only").splitlines()
elif REF == "--worktree":
    files = [l for l in git("ls-files").splitlines()] + [l[3:].strip() for l in git("status", "--porcelain", "-uall").splitlines() if l.startswith("??")]
else: files = git("ls-tree", "-r", "--name-only", REF).splitlines()
for f in files:
    if FILE_PAT.search(os.path.basename(f)): F.append(("ARCHIVO_SENSIBLE_POR_NOMBRE", "HIGH", f, 0, "retirar del repositorio y rotar si contenia secretos"))
    if re.search(r"(^|/)(_ref|_ref_oculta)(/|$)|referencia", f, re.I): F.append(("REFERENCIA_OCULTA_DE_EXPERIMENTO", "LOW", f, 0, "correcta solo si el experimento ya esta congelado (HMA-08 pendiente: NO debe publicarse)"))
for cat, sev, rx, act in PAT:
    cmd = ["git", "-C", ROOT, "grep", "-I", "-n", "-E", "-e", rx] + ([] if REF in ("--worktree", "--staged") else [REF]) + (["--untracked"] if REF == "--worktree" else []) + (["--cached"] if REF == "--staged" else [])
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    for l in out.splitlines():
        m = re.match(r"^(?:[0-9a-f]{40}:)?([^:]+):(\d+):", l)
        if m: F.append((cat, sev, m.group(1), int(m.group(2)), act))      # el contenido de la linea se DESCARTA
agg = collections.defaultdict(lambda: {"n": 0, "lineas": []})
for cat, sev, f, ln, act in F:
    k = (cat, sev, f, act); agg[k]["n"] += 1
    if len(agg[k]["lineas"]) < 3 and ln: agg[k]["lineas"].append(ln)
rows = [{"categoria": c, "gravedad": s, "archivo": f, "ocurrencias": v["n"], "lineas_aprox": v["lineas"], "accion": a} for (c, s, f, a), v in agg.items()]
order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}; rows.sort(key=lambda r: (order[r["gravedad"]], r["categoria"], r["archivo"]))
summ = collections.Counter((r["gravedad"], r["categoria"]) for r in rows)
json.dump({"referencia": REF, "fecha": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "archivos_escaneados": len(files), "resumen": {f"{s}/{c}": n for (s, c), n in summ.items()}, "hallazgos": rows}, open(os.path.join(ROOT, "audit", "SECURITY_SCAN.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("referencia", REF[:12], "archivos", len(files)); [print(f"  {s:8} {c:36} archivos {n}") for (s, c), n in sorted(summ.items(), key=lambda x: (order[x[0][0]], x[0][1]))]

bad = [r for r in rows if r["gravedad"] in ("CRITICAL", "HIGH")]
if REF == "--staged": print("PRE-PUBLICACION:", "BLOQUEADA (hay CRITICAL/HIGH)" if bad else "sin CRITICAL/HIGH"); sys.exit(1 if bad else 0)
