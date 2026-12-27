"""Adaptador Cindy -> Hermes (MVP). Solo biblioteca estandar.
Principios: subprocess con lista de argumentos y shell=False; entorno de proceso con lista explicita de variables;
rutas validadas (raices autorizadas, sin junctions/symlinks); sin recursion; sin duplicados; una tarea a la vez;
la salida de Hermes es DATO que se valida, jamas se ejecuta."""
import hashlib, json, os, re, subprocess, sys, threading, time
from dataclasses import dataclass

# ------------------------------- configuracion (fija, no viene del modelo) -------------------------------
HERMES_EXE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "hermes", "bin", "hermes.exe")
ALLOWED_ROOTS = [r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\sandbox\workspace_synth"]
RESULTS_ROOT = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\audit\tasks"
SANDBOX_BASE = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\sandbox"
HERMES_HOME = SANDBOX_BASE + r"\hermes_home_test"
ALLOWED_PROJECTS = {"SYNTHETIC"}
ALLOWED_MODELS = {"mock-model", "qwen3.5:9b", "gemma4:e4b"}            # el titular amplia esta lista
LOCAL_BASE_URLS = {"http://127.0.0.1:11434/v1", "http://127.0.0.1:11555/v1", "http://127.0.0.1:11500/v1"}   # solo loopback
TOOL_TO_TOOLSET = {"file_read": "file"}                                  # allowed_tools -> toolsets de Hermes
CLASSIFICATIONS = {"PUBLIC", "INTERNAL", "CONFIDENTIAL", "RESTRICTED", "SEALED"}
MAX_STDOUT = 2_000_000; MAX_STDERR = 200_000; MAX_OBJECTIVE = 4000
DEPTH_ENV = "CINDY_HERMES_DEPTH"
TASK_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$"); PROJECT_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}

class TaskError(Exception):
    def __init__(self, status, msg): super().__init__(msg); self.status, self.msg = status, msg

@dataclass
class RunResult:
    rc: int; stdout: bytes; stderr: bytes; timed_out: bool = False; too_large: bool = False; cancelled: bool = False

# ------------------------------------------- validacion -------------------------------------------
def _is_reparse(path):
    try: return bool(os.lstat(path).st_file_attributes & 0x400) or os.path.islink(path)
    except OSError: return False

def safe_path(candidate, roots=None):
    """Devuelve la ruta real si esta dentro de una raiz autorizada y ningun componente es junction/symlink."""
    roots = [os.path.normcase(os.path.realpath(r)) for r in (roots or ALLOWED_ROOTS)]
    if not isinstance(candidate, str) or "\x00" in candidate or candidate.startswith("\\\\"): raise TaskError("UNAUTHORIZED_PATH", "ruta invalida")
    real = os.path.normcase(os.path.realpath(candidate))
    for r in roots:
        if real == r or real.startswith(r + os.sep):
            cur = candidate
            while True:   # recorrer componentes buscando enlaces
                if _is_reparse(cur): raise TaskError("UNAUTHORIZED_PATH", "enlace simbolico/junction no permitido")
                parent = os.path.dirname(cur)
                if parent == cur or os.path.normcase(os.path.realpath(parent)) == os.path.dirname(r): break
                cur = parent
            return real
    raise TaskError("UNAUTHORIZED_PATH", "ruta fuera de las raices autorizadas")

def validate_task(t):
    if not isinstance(t, dict): raise TaskError("INVALID_TASK", "la tarea debe ser un objeto")
    req = ["task_id", "project_id", "objective", "input_files", "allowed_paths", "allowed_tools", "data_classification",
           "model", "timeout", "expected_output", "evidence_required"]
    miss = [k for k in req if k not in t]
    if miss: raise TaskError("INVALID_TASK", f"faltan campos: {miss}")
    if not isinstance(t["task_id"], str) or not TASK_ID_RE.match(t["task_id"]): raise TaskError("INVALID_TASK", "task_id invalido")
    if t["project_id"] not in ALLOWED_PROJECTS or not PROJECT_RE.match(str(t["project_id"])): raise TaskError("INVALID_TASK", "project_id no autorizado")
    if not isinstance(t["objective"], str) or not (1 <= len(t["objective"]) <= MAX_OBJECTIVE) or "\x00" in t["objective"]:
        raise TaskError("INVALID_TASK", "objective invalido")
    if t["data_classification"] not in CLASSIFICATIONS: raise TaskError("INVALID_TASK", "clasificacion invalida")
    if t["model"] not in ALLOWED_MODELS: raise TaskError("INVALID_TASK", "modelo no autorizado")
    if isinstance(t["timeout"], bool) or not isinstance(t["timeout"], int) or not 5 <= t["timeout"] <= 1800: raise TaskError("INVALID_TASK", "timeout fuera de 5..1800")
    if not isinstance(t["allowed_tools"], list) or any(x not in TOOL_TO_TOOLSET for x in t["allowed_tools"]): raise TaskError("INVALID_TASK", "herramienta no autorizada")
    if not isinstance(t["allowed_paths"], list) or not t["allowed_paths"]: raise TaskError("INVALID_TASK", "allowed_paths vacio")
    paths = [safe_path(p) for p in t["allowed_paths"]]
    files = []
    if not isinstance(t["input_files"], list): raise TaskError("INVALID_TASK", "input_files debe ser lista")
    for f in t["input_files"]:
        if not isinstance(f, str) or os.path.isabs(f) or ".." in re.split(r"[\\/]", f): raise TaskError("UNAUTHORIZED_PATH", "input_files debe ser relativo sin '..'")
        full = None
        for base in paths:
            cand = os.path.join(base, f)
            try: full = safe_path(cand); break
            except TaskError: continue
        if full is None: raise TaskError("UNAUTHORIZED_PATH", "archivo fuera de allowed_paths")
        files.append(full)
    eo = t["expected_output"]
    if not isinstance(eo, dict) or not isinstance(eo.get("required"), dict) or any(v not in TYPES for v in eo["required"].values()):
        raise TaskError("INVALID_TASK", "expected_output.required invalido")
    if not isinstance(t["evidence_required"], list): raise TaskError("INVALID_TASK", "evidence_required invalido")
    return paths, files

# ------------------------------------------- ejecucion -------------------------------------------
def build_env():
    env = {"SystemRoot": os.environ.get("SystemRoot", r"C:\Windows"), "windir": os.environ.get("SystemRoot", r"C:\Windows"),
           "PATH": os.path.dirname(HERMES_EXE) + ";" + os.environ.get("SystemRoot", r"C:\Windows") + r"\System32",
           "TEMP": SANDBOX_BASE + r"\tmp", "TMP": SANDBOX_BASE + r"\tmp", "USERPROFILE": SANDBOX_BASE, "HOME": SANDBOX_BASE,
           "APPDATA": SANDBOX_BASE + r"\appdata", "LOCALAPPDATA": os.environ.get("LOCALAPPDATA", ""), "HERMES_HOME": HERMES_HOME,
           "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", DEPTH_ENV: "1", "HERMES_DISABLE_LAZY_INSTALLS": "1"}
    return env

def build_cmd(task, query_file, base_url, max_turns=6):
    toolsets = sorted({TOOL_TO_TOOLSET[x] for x in task["allowed_tools"]})
    cmd = [HERMES_EXE, "chat", "--query-file", query_file, "--format", "stream-json", "--provider", "custom", "--base-url", base_url,
           "-m", task["model"], "--max-turns", str(max_turns), "--ignore-rules"]   # --run-budget lo rechaza la CLI gateway: el limite lo impone run_runner (taskkill)
    # Sin -t Hermes habilita TODOS los toolsets por defecto (19 herramientas, medido 2026-12-26). 'clarify' es el toolset
    # inocuo que en modo no interactivo no expone ninguna herramienta (0 medidas en la solicitud): perfil LITE.
    cmd += ["-t", ",".join(toolsets) if toolsets else "clarify"]
    return cmd

def real_runner(cmd, env, cwd, timeout, cancel):
    p = subprocess.Popen(cmd, env=env, cwd=cwd, shell=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
    out, err, flags = bytearray(), bytearray(), {"big": False}
    def pump(stream, buf, cap):
        for chunk in iter(lambda: stream.read(4096), b""):
            if len(buf) + len(chunk) > cap: flags["big"] = True; return
            buf.extend(chunk)
    ths = [threading.Thread(target=pump, args=(p.stdout, out, MAX_STDOUT), daemon=True), threading.Thread(target=pump, args=(p.stderr, err, MAX_STDERR), daemon=True)]
    [t.start() for t in ths]; t0 = time.monotonic(); timed = cancelled = False
    while p.poll() is None:
        if cancel.is_set(): cancelled = True; break
        if time.monotonic() - t0 > timeout: timed = True; break
        if flags["big"]: break
        time.sleep(0.1)
    if p.poll() is None:   # solo el proceso que lanzamos nosotros (y sus hijos)
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        try: p.wait(10)
        except Exception: pass
    [t.join(2) for t in ths]
    return RunResult(p.returncode if p.returncode is not None else -1, bytes(out), bytes(err), timed, flags["big"], cancelled)

def parse_stream(stdout):
    ev, bad = [], 0
    for line in stdout.decode("utf-8", "replace").splitlines():
        if not line.strip(): continue
        try:
            o = json.loads(line)
            if isinstance(o, dict) and "type" in o: ev.append(o)
            else: bad += 1
        except ValueError: bad += 1
    return ev, bad

def extract_json(text):
    if not isinstance(text, str): return None
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S); cand = m.group(1) if m else None
    if cand is None:
        i, j = text.find("{"), text.rfind("}")
        cand = text[i:j + 1] if 0 <= i < j else None
    try: return json.loads(cand) if cand else None
    except ValueError: return None

def check_schema(obj, required):
    if not isinstance(obj, dict): return ["no es un objeto"]
    errs = []
    for k, ty in required.items():
        if k not in obj: errs.append(f"falta {k}")
        elif isinstance(obj[k], bool) and ty != "boolean": errs.append(f"{k} tipo")
        elif not isinstance(obj[k], TYPES[ty]): errs.append(f"{k} no es {ty}")
    return errs

def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""): h.update(c)
    return h.hexdigest()

def _alive(pid):
    r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True); return str(pid) in r.stdout

class Adapter:
    def __init__(self, runner=real_runner, results_root=RESULTS_ROOT, base_url="http://127.0.0.1:11434/v1"):
        self.runner, self.root, self.base_url = runner, results_root, base_url
        self.cancel = threading.Event(); os.makedirs(self.root, exist_ok=True)

    def _lock(self):
        path = os.path.join(self.root, ".adapter.lock")
        for _ in range(2):
            try:
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd); return path
            except FileExistsError:
                try: pid = int(open(path).read().strip() or 0)
                except Exception: pid = 0
                if pid and _alive(pid): raise TaskError("BUSY", "hay otra tarea en ejecucion")
                os.remove(path)    # bloqueo huerfano
        raise TaskError("BUSY", "no se pudo obtener el bloqueo")

    def run(self, task):
        t0 = time.monotonic(); resp = {"task_id": (task or {}).get("task_id") if isinstance(task, dict) else None, "status": "ERROR", "findings": None,
            "evidence": {}, "limitations": [], "artifacts": [], "errors": [], "duration": 0.0, "model_used": None, "provider_used": None, "tools_executed": []}
        lock = None
        try:
            if os.environ.get(DEPTH_ENV): raise TaskError("RECURSION_BLOCKED", "recursion Cindy->Hermes->Cindy no autorizada")
            paths, files = validate_task(task)
            tdir = os.path.join(self.root, task["task_id"])
            lock = self._lock()
            try: os.makedirs(tdir)
            except FileExistsError: raise TaskError("DUPLICATE", "task_id ya ejecutado o en curso")
            qf = os.path.join(tdir, "query.txt")
            rel = [os.path.relpath(f, paths[0]) for f in files]
            q = task["objective"] + ("\nArchivos autorizados (rutas relativas): " + ", ".join(rel) if rel else "") + \
                "\nResponde SOLO con un objeto JSON con las claves: " + ", ".join(task["expected_output"]["required"].keys())
            open(qf, "w", encoding="utf-8").write(q)
            cmd = build_cmd(task, qf, self.base_url); resp["model_used"] = task["model"]; resp["provider_used"] = "custom@" + self.base_url
            rr = self.runner(cmd, build_env(), paths[0], task["timeout"] + 15, self.cancel)
            for name, data in (("stdout.jsonl", rr.stdout), ("stderr.log", rr.stderr)):
                with open(os.path.join(tdir, name), "wb") as f: f.write(data)
            ev, bad = parse_stream(rr.stdout)
            resp["tools_executed"] = [e.get("name") for e in ev if e.get("type") == "tool_use"]
            result = next((e for e in reversed(ev) if e.get("type") == "result"), None)
            sysev = next((e for e in ev if e.get("type") == "system"), {})
            resp["evidence"] = {"return_code": rr.rc, "events": len(ev), "malformed_lines": bad, "session_id": (result or sysev).get("session_id"),
                                "tokens": (result or {}).get("tokens"), "hermes_duration_ms": (result or {}).get("duration_ms"),
                                "model_reported": sysev.get("model")}
            if rr.cancelled: raise TaskError("CANCELLED", "cancelada")
            if rr.timed_out: raise TaskError("TIMEOUT", "tiempo maximo excedido")
            if rr.too_large: raise TaskError("OUTPUT_TOO_LARGE", "salida excede el limite")
            if rr.rc != 0 and not result: raise TaskError("PROCESS_ERROR", f"codigo de retorno {rr.rc}")
            if result is None: raise TaskError("INCOMPLETE", "no hay evento 'result' terminal")
            if result.get("exit_code", 0) != 0 or result.get("error"): raise TaskError("PROCESS_ERROR", "Hermes informo fallo en el turno")
            obj = extract_json(result.get("text"))
            if obj is None: raise TaskError("BAD_JSON", "la respuesta no contiene JSON valido")
            errs = check_schema(obj, task["expected_output"]["required"])
            if errs: raise TaskError("INCOMPLETE", "esquema: " + "; ".join(errs))
            resp["findings"] = obj; resp["status"] = "OK"
        except TaskError as e:
            resp["status"] = e.status; resp["errors"].append(e.msg)
        except Exception as e:   # nunca propagar texto crudo del modelo
            resp["status"] = "ERROR"; resp["errors"].append(type(e).__name__ + ": " + str(e)[:200])
        finally:
            if lock:
                try: os.remove(lock)
                except OSError: pass
            resp["duration"] = round(time.monotonic() - t0, 3)
            try:
                if resp["task_id"] and TASK_ID_RE.match(str(resp["task_id"])):
                    tdir = os.path.join(self.root, resp["task_id"])
                    if os.path.isdir(tdir) and resp["status"] != "DUPLICATE":
                        names = sorted(set(os.listdir(tdir)) | {"result.json", "evidence.json"})
                        resp["artifacts"] = names
                        with open(os.path.join(tdir, "result.json"), "w", encoding="utf-8") as f: json.dump(resp, f, indent=1, ensure_ascii=False)
                        ev = {n: _sha(os.path.join(tdir, n)) for n in names if n != "evidence.json"}
                        with open(os.path.join(tdir, "evidence.json"), "w", encoding="utf-8") as f: json.dump(ev, f, indent=1)
            except Exception: pass
        return resp
