"""Ejecuta las 95 pruebas locales (sin Hermes real, sin red externa, sin hma_real.py) y construye TEST_INVENTORY.json: una fila por prueba con metadatos estaticos (ast) y resultado observado.
Los 12 casos de test_proxy.py (custom) se leen de su salida PASS/FAIL. Solo biblioteca estandar."""
import ast, importlib.util, io, json, os, re, subprocess, sys, time, unittest
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FILES = ["adapters/test_hma07r2.py", "multiagent_research/test_integrado_simulado.py", "adapters/test_adapter_fixtures.py", "adapters/test_memguard.py", "adapters/test_regresion_lite.py", "adapters/test_config_compose.py", "adapters/test_launch_authorization.py", "multiagent_research/test_incidente_hma07.py", "multiagent_research/test_proxy_hardening.py", "reports/test_state.py"]
COMP = {"test_hma07r2": "HMA-07R2 regresiones F01-F07/T01", "test_integrado_simulado": "simulacion integrada (MOCK)", "test_adapter_fixtures": "adaptador", "test_memguard": "guardian", "test_regresion_lite": "perfil LITE", "test_config_compose": "configuracion", "test_launch_authorization": "autorizacion", "test_incidente_hma07": "incidente HMA-07", "test_proxy_hardening": "proxy (robustez)", "test_state": "estado", "test_proxy": "proxy (16 originales)"}
def static(path):
    src = open(os.path.join(ROOT, path), encoding="utf-8").read(); t = ast.parse(src); out = {}
    for c in ast.walk(t):
        if isinstance(c, ast.ClassDef):
            for f in c.body:
                if isinstance(f, ast.FunctionDef) and f.name.startswith("test"):
                    body = ast.get_source_segment(src, f) or ""
                    out[f.name] = {"docstring": ast.get_docstring(f), "n_asserts": sum(1 for n in ast.walk(f) if isinstance(n, ast.Assert)) + len(re.findall(r"self\.assert\w+", body)), "usa_mock": bool(re.search(r"Fake|Mock|Decoy|mock_|Up\b|fake", body + src[:3000])), "proceso_real": bool(re.search(r"subprocess|Popen", body)), "red_loopback": bool(re.search(r"127\.0\.0\.1|urlopen|http", body)), "escribe_archivos": bool(re.search(r"open\([^)]*[\"'][wa]|write_text|atomic_write|os\.replace", body)), "tipo": "negativa" if re.search(r"assertFalse|assertRaises|assertNotIn|assertNotEqual|rechaza|no_|sin_|bloquea|denega", f.name + body[:400]) else "positiva", "lineas": f.end_lineno - f.lineno + 1}
    return out
class Res(unittest.TextTestResult):
    def __init__(s, *a, **k): super().__init__(*a, **k); s.rows = {}; s._t0 = {}
    def startTest(s, test): s._t0[test.id()] = time.monotonic(); super().startTest(test)
    def _rec(s, test, st, msg=""): s.rows[test.id()] = {"estado": st, "duracion_s": round(time.monotonic() - s._t0.get(test.id(), time.monotonic()), 3), "mensaje": msg[:300]}
    def addSuccess(s, t): super().addSuccess(t); s._rec(t, "PASS")
    def addFailure(s, t, e): super().addFailure(t, e); s._rec(t, "FAIL", str(e[1]))
    def addError(s, t, e): super().addError(t, e); s._rec(t, "ERROR", str(e[1]))
    def addSkip(s, t, r): super().addSkip(t, r); s._rec(t, "SKIPPED", r)
inv = []; t_all = time.monotonic()
# test_proxy.py (custom) se ejecuta PRIMERO: sus puertos 11573-11589 solapan con los de test_proxy_hardening (11581-11583). En una ejecucion en el mismo proceso, los servidores de esa prueba siguen vivos y los casos 08 y 09 fallan por colision de puertos (defecto de aislamiento de las PRUEBAS, no del proxy; ver TEST_INVENTORY_run_con_colision_de_puertos.json)
t0 = time.monotonic(); out = subprocess.run([sys.executable, "-W", "ignore", os.path.join(ROOT, "multiagent_research", "test_proxy.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT, timeout=900).stdout; dur = round(time.monotonic() - t0, 1)
casos = re.findall(r"^(PASS|FAIL)\s+(\S+)\s*-?\s*(.*)$", out, re.M)
for st_, name, det in casos:
    inv.append({"id": "test_proxy::" + name, "archivo": "multiagent_research/test_proxy.py", "funcion": name, "componente": COMP["test_proxy"], "tipo_ejecucion": "script_custom", "objetivo": name.replace("_", " "), "resultado_esperado": "PASS", "resultado_observado": st_, "duracion_s": None, "mensaje": det[:200], "n_asserts": None, "usa_mock": True, "proceso_real": True, "red_loopback": True, "escribe_archivos": True, "tipo_prueba": "mixta", "lineas": None, "nota": f"duracion del script completo: {dur} s"})
for f in FILES:
    mod = os.path.splitext(os.path.basename(f))[0]; st = static(f); sys.path.insert(0, os.path.join(ROOT, os.path.dirname(f)))
    spec = importlib.util.spec_from_file_location(mod, os.path.join(ROOT, f)); m = importlib.util.module_from_spec(spec); sys.modules[mod] = m; spec.loader.exec_module(m)
    suite = unittest.defaultTestLoader.loadTestsFromModule(m); r = unittest.TextTestRunner(stream=io.StringIO(), resultclass=Res, verbosity=0).run(suite)
    for tid, row in r.result.rows.items() if hasattr(r, "result") else r.rows.items():
        name = tid.split(".")[-1]; s = st.get(name, {})
        inv.append({"id": f"{mod}::{name.replace('test_', '', 1)}", "archivo": f, "funcion": name, "componente": COMP[mod], "tipo_ejecucion": "unittest", "objetivo": s.get("docstring") or name.replace("test_", "").replace("_", " "), "resultado_esperado": "PASS",
                    "resultado_observado": row["estado"], "duracion_s": row["duracion_s"], "mensaje": row["mensaje"], "n_asserts": s.get("n_asserts"), "usa_mock": s.get("usa_mock"), "proceso_real": s.get("proceso_real"), "red_loopback": s.get("red_loopback"), "escribe_archivos": s.get("escribe_archivos"), "tipo_prueba": s.get("tipo"), "lineas": s.get("lineas")})
# T01: independencia de orden. Los servidores de test_proxy_hardening (en ESTE proceso) siguen vivos: se re-ejecuta test_proxy.py DESPUES y debe pasar igual (antes fallaban 08 y 09 por colision de puertos).
out2 = subprocess.run([sys.executable, "-W", "ignore", os.path.join(ROOT, "multiagent_research", "test_proxy.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT, timeout=900).stdout
casos2 = re.findall(r"^(PASS|FAIL)\s+(\S+)", out2, re.M); orden_inverso = {"casos": len(casos2), "pass": sum(1 for x in casos2 if x[0] == "PASS"), "fail": [n for st_, n in casos2 if st_ == "FAIL"]}
tot = len(inv); c = {}
for r in inv: c[r["resultado_observado"]] = c.get(r["resultado_observado"], 0) + 1
summary = {"generado": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "total": tot, "por_resultado": c, "duracion_total_s": round(time.monotonic() - t_all, 1), "historico_comunicado": 95, "ejecucion_previa_hma07r": 97, "orden_inverso_test_proxy_tras_hardening": orden_inverso, "nota_orden": "T01 corregido en HMA-07R2: puertos efimeros; ya no hay dependencia de orden (ver orden_inverso_test_proxy_tras_hardening)"}
sin_assert = [r["id"] for r in inv if r["tipo_ejecucion"] == "unittest" and not r["n_asserts"]]
json.dump({"resumen": summary, "pruebas_sin_aserciones": sin_assert, "pruebas": inv}, open(os.path.join(ROOT, "audit", "TEST_INVENTORY.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps(summary, ensure_ascii=False)); print("sin aserciones:", sin_assert)
