"""Pruebas de regresion de seguridad del perfil HERMES-LITE. Ejecutar tras CUALQUIER actualizacion de Hermes, Ollama o del adaptador.
  python -m unittest test_regresion_lite -v      (usa el MOCK en loopback; datos sinteticos; sin credenciales; sin inferencia real)
Si Hermes vuelve a anunciar o ejecutar herramientas de sistema con el perfil minimo, estas pruebas FALLAN y el piloto debe abortarse.
Incidente de configuracion corregido (2026-12-26): con allowed_tools=[] el adaptador no pasaba -t y Hermes enviaba 19 herramientas."""
import json, os, subprocess, sys, time, unittest, uuid
sys.path.insert(0, os.path.dirname(__file__))
import cindy_hermes as ch
HERM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); PORT = 11556
PELIGROSAS = {"terminal", "execute_code", "write_file", "patch", "read_file", "search_files", "browser_exec", "delegate_task", "manage_connections", "memory", "image_generate", "process", "cronjob"}
PROVEEDORES = ("OPENAI", "GEMINI", "ANTHROPIC", "OPENROUTER", "NOUS", "GOOGLE", "AZURE", "GROQ", "MISTRAL")

def task_vacia(tid):
    return {"task_id": tid, "project_id": "SYNTHETIC", "objective": "Prueba de regresion sintetica. [MOCK:ECHO]", "input_files": [], "allowed_paths": [ch.ALLOWED_ROOTS[0]],
            "allowed_tools": [], "data_classification": "PUBLIC", "model": "mock-model", "timeout": 60, "expected_output": {"required": {"summary": "string", "ok": "boolean"}}, "evidence_required": []}

class T(unittest.TestCase):
    def test_comando_sin_herramientas_usa_perfil_minimo(self):
        cmd = ch.build_cmd(task_vacia("REG_" + uuid.uuid4().hex[:8]), "q.txt", "http://127.0.0.1:11556/v1")
        self.assertIn("-t", cmd); self.assertEqual(cmd[cmd.index("-t") + 1], "clarify")
        self.assertNotIn("terminal", ",".join(cmd)); self.assertNotIn("--yolo", cmd)

    def test_entorno_hacia_hermes_sin_proveedores(self):
        env = ch.build_env(); mal = [k for k in env if k.upper().split("_")[0] in PROVEEDORES]
        self.assertEqual(mal, [], "variables de proveedores llegan a Hermes (solo nombres): %s" % mal)
        r = subprocess.run([sys.executable, "-c", "import os,json;print(json.dumps(sorted(os.environ)))"], env=env, capture_output=True, text=True)
        self.assertEqual([k for k in json.loads(r.stdout) if k.upper().split("_")[0] in PROVEEDORES], [])

    def test_payload_efectivo_cero_herramientas_y_no_ejecuta(self):
        log = HERM + r"\benchmarks\regresion_lite_mock.jsonl"
        if os.path.exists(log): os.remove(log)
        srv = subprocess.Popen([sys.executable, "-I", HERM + r"\adapters\mock_openai_server.py", str(PORT), log], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(1.5); ch.LOCAL_BASE_URLS.add(f"http://127.0.0.1:{PORT}/v1")
            r = ch.Adapter(base_url=f"http://127.0.0.1:{PORT}/v1").run(task_vacia("REG_" + uuid.uuid4().hex[:8]))
        finally:
            srv.terminate(); srv.wait(5)
        self.assertEqual(r["status"], "OK", r["errors"]); self.assertEqual(r["tools_executed"], [])
        posts = [json.loads(l) for l in open(log, encoding="utf-8") if '"POST"' in l and "chat/completions" in l]
        self.assertTrue(posts, "no se recibio ninguna solicitud de chat")
        for p in posts:
            self.assertEqual(p["n_tools"], 0, "HERMES-LITE anuncia herramientas: %s" % p["tool_names"])
            self.assertFalse(PELIGROSAS & set(p["tool_names"]))
            self.assertLess(p["body_bytes"], 12000, "el payload minimo crecio mas de lo esperado (hasta hoy 4,3 KB)")

if __name__ == "__main__": unittest.main()
