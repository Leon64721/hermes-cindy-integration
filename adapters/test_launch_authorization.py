import json, os, sys, tempfile, threading, time, unittest, http.server
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import launch_authorization as la, stack_verify as sv
NOW = 1_800_000_000.0
# Las pruebas HEREDADAS del mecanismo de exenciones usan un perfil heredado (LEGACY): el perfil experimental HERMES-ORCHESTRATOR NO admite exenciones (F03); ver clase C.
EXP = {"fase": "compat", "perfil": "LEGACY-WAIVER-TEST", "modelo": "qwen3.5:9b", "proxy_port": 11592, "max_inference": 4, "deadline_s": 420, "config_sha256": "AAA", "run_id": "r1", "endpoint": "http://127.0.0.1:11592/v1"}
EXP_ORCH = dict(EXP, perfil="HERMES-ORCHESTRATOR")
def rep(**ov):
    det = {sec: [{"comprobacion": cid, "estado": "PASS", "detalle": ""} for cid in ids] for sec, ids in la.REQUIRED_A.items()}   # contrato completo: todas las obligatorias en PASS
    r = {"generado_epoch": NOW - 10, "contexto": dict(EXP), "secciones": {k: "PASS" for k in det}, "detalle": det}; r.update(ov); return r
def with_state(r, sec, st, cid="chk_red"): r["detalle"][sec].append({"comprobacion": cid, "estado": st, "detalle": ""}); return r
def WAIVER(fase, checks, dur=3600, **ov):
    w = {"fase": fase, "checks": checks, "autorizado_por": "titular", "creado_epoch": NOW, "expira_epoch": NOW + dur, "nonce": "a1b2c3d4e5f60718", "frase": la.WAIVER_PHRASE}; w.update(ov); w["sello"] = ov.get("sello", la.waiver_digest(w)); return w
class A(unittest.TestCase):
    def ok(self, r, w=(), exp=EXP): return la.authorize_stage_a(la.seal_report(r) if isinstance(r, dict) and "_error" not in r else r, exp, w, now=NOW)
    def test_todo_pass_autoriza(self): self.assertTrue(self.ok(rep())[0])
    def test_warn_sin_exencion_no_autoriza_aunque_el_codigo_de_salida_fuera_cero(self):
        r = with_state(rep(), "NETWORK", "WARN"); ok, why = self.ok(r); self.assertFalse(ok); self.assertTrue(any("WARN sin exencion" in x for x in why))
    def test_warn_con_exencion_de_la_fase_autoriza_solo_esa_fase(self):
        r = with_state(rep(), "NETWORK", "WARN"); w = [WAIVER("compat", ["chk_red"])]; self.assertTrue(self.ok(r, w)[0])
        exp_p = dict(EXP, fase="pilot", max_inference=8, deadline_s=1200); r2 = with_state(rep(contexto=dict(exp_p)), "NETWORK", "WARN"); self.assertFalse(self.ok(r2, w, exp_p)[0], "la exencion de compat no autoriza el piloto")
    def test_exencion_caducada_o_ajena_no_vale(self):
        r = with_state(rep(), "NETWORK", "WARN"); w = [WAIVER("compat", ["chk_red"], dur=-1)]; self.assertFalse(self.ok(r, w)[0])
        self.assertFalse(self.ok(r, [WAIVER("compat", ["chk_red"], autorizado_por="cindy")])[0]); self.assertFalse(self.ok(r, [WAIVER("compat", ["otro_id"])])[0])
    def test_blocked_error_desconocido_no_se_pueden_eximir(self):
        for st in ("BLOCKED", "ERROR", "NOT_TESTED", "LO_QUE_SEA", None):
            r = with_state(rep(), "INFERENCE", st); self.assertFalse(self.ok(r, [WAIVER("compat", ["chk_red"])])[0], st)
    def test_informe_antiguo_o_futuro(self):
        self.assertFalse(self.ok(rep(generado_epoch=NOW - 4000))[0]); self.assertFalse(self.ok(rep(generado_epoch=NOW + 100))[0]); self.assertFalse(self.ok(rep(generado_epoch=None))[0])
    def test_informe_de_otra_configuracion_no_sirve(self):
        self.assertFalse(self.ok(rep(), exp=dict(EXP, config_sha256="BBB"))[0]); self.assertFalse(self.ok(rep(), exp=dict(EXP, proxy_port=11593))[0]); self.assertFalse(self.ok(rep(), exp=dict(EXP, modelo="otro"))[0])
        self.assertFalse(self.ok(rep(), exp=dict(EXP, fase="pilot"))[0]); self.assertFalse(self.ok(rep(), exp=dict(EXP, max_inference=8))[0])
    def test_informe_sin_contexto_o_ilegible_o_incompleto(self):
        r = rep(); del r["contexto"]; self.assertFalse(self.ok(r)[0]); self.assertFalse(la.authorize_stage_a({"_error": "x"}, EXP, now=NOW)[0]); self.assertFalse(la.authorize_stage_a(None, EXP, now=NOW)[0])
        r = rep(); del r["detalle"]["NETWORK"]; self.assertFalse(self.ok(r)[0]); r = rep(); r["detalle"] = {}; self.assertFalse(self.ok(r)[0])
    def test_el_lanzador_usa_la_politica(self):
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "multiagent_research", "hma_real.py"), encoding="utf-8").read()
        gate = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "multiagent_research", "hma_launch_gate.py"), encoding="utf-8").read()
        self.assertIn("gate.evaluate(MODE)", src); self.assertIn("authorize_stage_b", src); self.assertIn("authorize_stage_a", gate); self.assertNotIn('"BLOCKED" in pfj', src)
        self.assertLess(src.index("gate.evaluate(MODE)"), src.index("subprocess.Popen([hp.OLLAMA_EXE"), "la autorizacion A debe preceder al arranque de cualquier proceso")
        self.assertLess(src.index("authorize_stage_b(sb"), src.index("hproc = subprocess.Popen"), "la etapa B debe preceder al lanzamiento de Hermes")
        self.assertIn("ConfigGuard", src); self.assertIn("--allowed-tools", src); self.assertIn("--digest", src)
    def test_exencion_manipulada_o_sin_sello_se_rechaza(self):
        r = with_state(rep(), "NETWORK", "WARN"); w = WAIVER("compat", ["chk_red"])
        self.assertTrue(self.ok(r, [w])[0])
        self.assertFalse(self.ok(r, [dict(w, expira_epoch=NOW + 99999)])[0])                     # ampliar caducidad rompe el sello
        self.assertFalse(self.ok(r, [{k: v for k, v in w.items() if k != "sello"}])[0])          # sin sello
        self.assertFalse(self.ok(r, [WAIVER("compat", ["chk_red"], frase="otra")])[0])           # frase distinta
        self.assertFalse(self.ok(r, [WAIVER("compat", ["chk_red"], nonce="x")])[0])              # nonce corto
        self.assertFalse(self.ok(r, [WAIVER("compat", ["chk_red"], dur=3 * 24 * 3600)])[0])     # mas de 24 h
    def test_exencion_de_compat_no_vale_para_pilot_y_load_filtra(self):
        r = with_state(rep(), "NETWORK", "WARN"); w = WAIVER("compat", ["chk_red"])
        self.assertFalse(la.authorize_stage_a(la.seal_report(r), dict(EXP, fase="pilot"), [w], now=NOW)[0])
        p = os.path.join(tempfile.mkdtemp(), "w.json"); good = WAIVER("compat", ["chk_red"], dur=3600); bad = {k: v for k, v in good.items() if k != "sello"}
        json.dump({"waivers": [bad]}, open(p, "w")); self.assertEqual(la.load_waivers(p), [])   # sin sello nunca se carga


class FakeOllama(http.server.BaseHTTPRequestHandler):
    digest = sv.approved()["digest_sha256"]; ps = []
    def log_message(self, *a): pass
    def do_GET(self):
        body = {"/api/tags": {"models": [{"name": "qwen3.5:9b", "digest": type(self).digest}]}, "/api/ps": {"models": type(self).ps}, "/v1/models": {"data": []}}.get(self.path)
        b = json.dumps(body or {}).encode(); self.send_response(200 if body is not None else 404); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
class B(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama); cls.port = cls.srv.server_address[1]; threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown()
    ENV = {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_CONTEXT_LENGTH": "65536"}
    def run_sv(self, **kw):
        env = dict(self.ENV, OLLAMA_HOST=f"127.0.0.1:{self.port}"); return sv.verify_stack("compat", self.port, self.port, os.getpid(), os.getpid(), launcher_env=env, run_id="r1", **kw)
    def test_digest_incorrecto_bloquea(self):
        FakeOllama.digest = "0" * 64; r = self.run_sv(); FakeOllama.digest = sv.approved()["digest_sha256"]
        self.assertTrue(any(c["id"] == "modelo_digest_completo" and c["estado"] == "BLOCKED" for c in r["checks"])); self.assertFalse(la.authorize_stage_b(r, {"fase": "compat", "run_id": "r1", "ollama_port": self.port, "proxy_port": self.port})[0])
    def test_pid_ajeno_bloquea(self):
        env = dict(self.ENV, OLLAMA_HOST=f"127.0.0.1:{self.port}"); r = sv.verify_stack("compat", self.port, self.port, 999999, 999999, launcher_env=env)
        self.assertTrue(any(c["estado"] == "BLOCKED" and "PID" in c["id"] for c in r["checks"]))
    def test_otro_modelo_cargado_bloquea(self):
        FakeOllama.ps = [{"name": "gemma4:31b"}]; r = self.run_sv(); FakeOllama.ps = []; self.assertTrue(any(c["id"] == "solo_el_modelo_aprobado_cargado" and c["estado"] == "BLOCKED" for c in r["checks"]))
    def test_contexto_diferido_y_erroneo(self):
        r = self.run_sv(); c = [x for x in r["checks"] if x["id"] == "contexto_efectivo"][0]; self.assertEqual(c["estado"], "NOT_TESTED")
        FakeOllama.ps = [{"name": "qwen3.5:9b", "context_length": 4096}]; r2 = self.run_sv(); FakeOllama.ps = []; self.assertEqual([x for x in r2["checks"] if x["id"] == "contexto_efectivo"][0]["estado"], "BLOCKED")
    def test_puerto_principal_rechazado_y_entorno_incorrecto(self):
        r = sv.verify_stack("compat", 11434, 11592, os.getpid(), os.getpid(), launcher_env={}); self.assertTrue(any(c["estado"] == "BLOCKED" for c in r["checks"]))
    def test_post_run_cruza_conteos(self):
        self.assertEqual(sv.post_run_verify(4, {"inference_consumidas": 4, "violaciones": 3})[0]["estado"], "PASS"); self.assertEqual(sv.post_run_verify(5, {"inference_consumidas": 4})[0]["estado"], "BLOCKED")
    def test_puertos_libres(self):
        self.assertFalse(sv.port_is_free(self.port)); self.assertEqual(sv.listener_pid(self.port), os.getpid())

if __name__ == "__main__": unittest.main(verbosity=1)
