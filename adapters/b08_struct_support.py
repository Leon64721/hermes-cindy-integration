"""B08 - ¿Hermes transmite response_format (JSON Schema) a Ollama/proveedor? Prueba de extremo a extremo con el MOCK (config temporal con copia de respaldo; se restaura siempre)."""
import json, os, shutil, subprocess, sys, time, uuid, ctypes
sys.path.insert(0, os.path.dirname(__file__)); import cindy_hermes as ch
HERM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); PORT = 11556; cfg = ch.HERMES_HOME + r"\config.yaml"; bak = cfg + ".bak_B08"
if ctypes.windll.shell32.IsUserAnAdmin(): sys.exit("BLOCKED admin")
schema = {"type": "object", "properties": {"resultados": {"type": "array", "minItems": 5, "maxItems": 5, "items": {"type": "object", "properties": {"id": {"type": "string"}, "clasificacion": {"type": "string", "enum": ["ALTO", "MEDIO", "BAJO", "REVISAR"]}, "justificacion": {"type": "string"}}, "required": ["id", "clasificacion", "justificacion"], "additionalProperties": False}}}, "required": ["resultados"], "additionalProperties": False}
shutil.copy(cfg, bak); orig = open(cfg, encoding="utf-8-sig").read(); res = {}
try:
    add = "\ncustom_providers:\n  - name: mock-struct\n    base_url: http://127.0.0.1:%d/v1\n    model: mock-model\n    extra_body:\n      response_format:\n        type: json_schema\n        json_schema:\n          name: clasificacion\n          strict: true\n          schema: %s\n" % (PORT, json.dumps(schema))
    open(cfg, "w", encoding="utf-8").write(orig + add)
    for variante in ("con_extra_body",):
        log = HERM + r"\benchmarks\b08_mock.jsonl"; os.path.exists(log) and os.remove(log)
        srv = subprocess.Popen([sys.executable, "-I", HERM + r"\adapters\mock_openai_server.py", str(PORT), log], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.5)
        ch.LOCAL_BASE_URLS.add(f"http://127.0.0.1:{PORT}/v1")
        t = {"task_id": "B08_" + uuid.uuid4().hex[:8], "project_id": "SYNTHETIC", "objective": "Prueba sintetica B08. [MOCK:ECHO]", "input_files": [], "allowed_paths": [ch.ALLOWED_ROOTS[0]], "allowed_tools": [],
             "data_classification": "PUBLIC", "model": "mock-model", "timeout": 60, "expected_output": {"required": {"summary": "string", "ok": "boolean"}}, "evidence_required": []}
        r = ch.Adapter(base_url=f"http://127.0.0.1:{PORT}/v1").run(t); srv.terminate(); srv.wait(5)
        posts = [json.loads(l) for l in open(log, encoding="utf-8") if '"POST"' in l and "chat/completions" in l]
        res[variante] = {"status_adaptador": r["status"], "posts": len(posts), "claves_cuerpo": posts[0].get("body_keys") if posts else None, "response_format_type": posts[0].get("response_format_type") if posts else None, "n_tools": posts[0].get("n_tools") if posts else None}
finally:
    shutil.copy(bak, cfg)
    res["config_restaurada"] = open(cfg, encoding="utf-8-sig").read() == orig
json.dump(res, open(HERM + r"\reports\B08_soporte_salida_estructurada.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False); print(json.dumps(res, ensure_ascii=False))
