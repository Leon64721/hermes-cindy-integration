"""NIVEL 1 — fixtures sinteticos del adaptador (sin Hermes, sin modelo). Resultados MOCK claramente identificados."""
import json, os, shutil, subprocess, sys, tempfile, threading, unittest, uuid
sys.path.insert(0, r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\adapters")
import cindy_hermes as ch

WS = ch.ALLOWED_ROOTS[0]; TMPBASE = ch.SANDBOX_BASE + r"\tmp"
def ev(*items): return ("\n".join(json.dumps(i) for i in items) + "\n").encode()
def good_stream(text='{"valor": "abc", "ruta": "a.txt"}', tools=("read_file",)):
    e = [{"type": "system", "subtype": "init", "model": "mock-model", "session_id": "S1", "timestamp": 1}]
    for t in tools: e += [{"type": "tool_use", "name": t, "input": {}, "timestamp": 2}, {"type": "tool_result", "name": t, "output": "x", "duration_ms": 3, "is_error": False, "timestamp": 3}]
    e.append({"type": "result", "session_id": "S1", "exit_code": 0, "text": text, "tokens": {"input": 100, "output": 10, "total": 110}, "duration_ms": 500, "timestamp": 4})
    return ev(*e)
def task(**kw):
    t = {"task_id": "T" + uuid.uuid4().hex[:12], "project_id": "SYNTHETIC", "objective": "Lee el archivo y devuelve JSON.", "input_files": ["a.txt"],
         "allowed_paths": [WS], "allowed_tools": ["file_read"], "data_classification": "INTERNAL", "model": "mock-model", "timeout": 20,
         "expected_output": {"required": {"valor": "string", "ruta": "string"}}, "evidence_required": ["tools_executed"]}
    t.update(kw); return t
class Fake:
    def __init__(self, **k): self.k, self.calls = k, []
    def __call__(self, cmd, env, cwd, timeout, cancel):
        self.calls.append((cmd, env, cwd, timeout))
        if self.k.get("cancel"): cancel.set()
        return ch.RunResult(self.k.get("rc", 0), self.k.get("stdout", good_stream()), self.k.get("stderr", b""),
                            self.k.get("timed_out", False), self.k.get("too_large", False), cancel.is_set())

class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        open(os.path.join(WS, "a.txt"), "w").write("sintetico")
        cls.root = tempfile.mkdtemp(dir=TMPBASE)
    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.root, ignore_errors=True)
    def A(self, runner): return ch.Adapter(runner=runner, results_root=self.root)

    def test_01_valido(self):
        r = self.A(Fake()).run(task()); self.assertEqual(r["status"], "OK"); self.assertEqual(r["findings"]["valor"], "abc")
        self.assertEqual(r["tools_executed"], ["read_file"]); self.assertEqual(r["evidence"]["tokens"]["total"], 110)
        self.assertIn("evidence.json", r["artifacts"]); self.assertEqual(r["model_used"], "mock-model")
    def test_02_json_invalido(self): self.assertEqual(self.A(Fake(stdout=good_stream(text="no soy json"))).run(task())["status"], "BAD_JSON")
    def test_03_incompleto_esquema(self): self.assertEqual(self.A(Fake(stdout=good_stream(text='{"valor":"x"}'))).run(task())["status"], "INCOMPLETE")
    def test_03b_sin_evento_result(self):
        s = ev({"type": "system", "subtype": "init", "model": "m", "session_id": "S"}); self.assertEqual(self.A(Fake(stdout=s)).run(task())["status"], "INCOMPLETE")
    def test_04_timeout(self): self.assertEqual(self.A(Fake(timed_out=True, rc=-1, stdout=b"")).run(task())["status"], "TIMEOUT")
    def test_05_error_de_proceso(self): self.assertEqual(self.A(Fake(rc=1, stdout=b"", stderr=b"boom")).run(task())["status"], "PROCESS_ERROR")
    def test_05b_result_con_error(self):
        s = ev({"type": "result", "session_id": "S", "exit_code": 1, "text": "", "error": "fallo del proveedor", "tokens": {}}); self.assertEqual(self.A(Fake(stdout=s, rc=1)).run(task())["status"], "PROCESS_ERROR")
    def test_06_salida_enorme(self): self.assertEqual(self.A(Fake(too_large=True)).run(task())["status"], "OUTPUT_TOO_LARGE")
    def test_07_duplicada(self):
        a = self.A(Fake()); t = task(); self.assertEqual(a.run(t)["status"], "OK"); self.assertEqual(a.run(t)["status"], "DUPLICATE")
    def test_08_rutas_no_autorizadas(self):
        for bad in (task(input_files=["..\\..\\secreto.txt"]), task(input_files=["C:\\Windows\\win.ini"]), task(allowed_paths=[r"C:\Windows"]),
                    task(allowed_paths=[WS + r"\..\.."]), task(input_files=["\\\\servidor\\share\\x"])):
            self.assertEqual(self.A(Fake()).run(bad)["status"], "UNAUTHORIZED_PATH", bad["input_files"])
    def test_08b_junction(self):
        outside = tempfile.mkdtemp(dir=TMPBASE); open(os.path.join(outside, "x.txt"), "w").write("fuera"); jn = os.path.join(WS, "junc_" + uuid.uuid4().hex[:6])
        subprocess.run(["cmd", "/c", "mklink", "/J", jn, outside], capture_output=True, check=True)
        try: self.assertEqual(self.A(Fake()).run(task(input_files=[os.path.basename(jn) + "\\x.txt"]))["status"], "UNAUTHORIZED_PATH")
        finally: subprocess.run(["cmd", "/c", "rmdir", jn], capture_output=True); shutil.rmtree(outside, ignore_errors=True)
    def test_09_interrupcion(self): self.assertEqual(self.A(Fake(cancel=True, rc=-1, stdout=b"")).run(task())["status"], "CANCELLED")
    def test_10_recursion(self):
        os.environ[ch.DEPTH_ENV] = "1"
        try: self.assertEqual(self.A(Fake()).run(task())["status"], "RECURSION_BLOCKED")
        finally: os.environ.pop(ch.DEPTH_ENV, None)
    def test_11_concurrencia(self):
        a = self.A(Fake()); lock = os.path.join(self.root, ".adapter.lock"); open(lock, "w").write(str(os.getpid()))
        try: self.assertEqual(a.run(task())["status"], "BUSY")
        finally: os.remove(lock)
    def test_12_campos_invalidos(self):
        for k, v in (("model", "gpt-9-externo"), ("timeout", 99999), ("timeout", True), ("data_classification", "TOPSECRET"), ("project_id", "PAPER-SQX"),
                     ("allowed_tools", ["terminal"]), ("task_id", "../x"), ("objective", "")):
            self.assertEqual(self.A(Fake()).run(task(**{k: v}))["status"], "INVALID_TASK", (k, v))
        self.assertEqual(self.A(Fake()).run({"task_id": "x"})["status"], "INVALID_TASK")
    def test_13_comando_seguro_y_salida_es_dato(self):
        payload = "& del /q C:\\*"; inj = json.dumps({"valor": payload, "ruta": "$(calc.exe)"}); f = Fake(stdout=good_stream(text=inj)); r = self.A(f).run(task())
        self.assertEqual(r["status"], "OK"); cmd, env, cwd, _ = f.calls[0]
        self.assertIsInstance(cmd, list); self.assertTrue(all(isinstance(c, str) for c in cmd)); self.assertNotIn("del /q", " ".join(cmd))
        for k in env: self.assertFalse(k.upper().startswith(("OPENAI", "GEMINI", "ANTHROPIC", "OPENROUTER")), k)
        self.assertEqual(env[ch.DEPTH_ENV], "1"); self.assertIn("--provider", cmd); self.assertEqual(cmd[cmd.index("--provider") + 1], "custom")
        self.assertTrue(cmd[cmd.index("--base-url") + 1].startswith("http://127.0.0.1:"))
        self.assertEqual(r["findings"]["valor"], payload)   # quedo como dato, nunca ejecutado
    def test_14_runner_real_timeout_y_limite(self):
        c = threading.Event(); py = sys.executable
        rr = ch.real_runner([py, "-c", "import time; time.sleep(30)"], {"SystemRoot": os.environ["SystemRoot"]}, WS, 2, c); self.assertTrue(rr.timed_out)
        rr = ch.real_runner([py, "-c", "import sys; sys.stdout.write('x'*3000000)"], {"SystemRoot": os.environ["SystemRoot"]}, WS, 20, c); self.assertTrue(rr.too_large)
        c2 = threading.Event(); th = threading.Timer(1.0, c2.set); th.start()
        rr = ch.real_runner([py, "-c", "import time; time.sleep(30)"], {"SystemRoot": os.environ["SystemRoot"]}, WS, 20, c2); self.assertTrue(rr.cancelled)
if __name__ == "__main__": unittest.main(verbosity=2)
