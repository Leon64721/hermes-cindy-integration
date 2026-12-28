"""SIMULACION INTEGRADA (HMA-07R2 §8). Estado: MOCK_VERIFIED, NO es una ejecucion real: ni Hermes real, ni Ollama real, ni qwen3.5:9b, ni hma_real.py.
Usa los componentes REALES de nuestra integracion (puerta de lanzamiento, politica A/B, config estructurada, ConfigGuard, stack_verify, inference_proxy como proceso, hma_lifecycle) frente a:
 - un Ollama FALSO (servidor loopback en este proceso) con respuestas sinteticas deterministas;
 - un 'Hermes' MOCK (cliente HTTP) que hace de coordinador y dos trabajadores;
 - un preflight SIMULADO (el informe lo escribe un ejecutor inyectado) y una tabla de rutas SINTETICA para la red.
Identidad del proveedor SIMULADA: la imagen del proceso se inyecta como 'ollama.exe'. Las comprobaciones del perfil real NO se debilitan: se prueban tambien los casos que deben DENEGAR."""
import copy, http.client, json, os, subprocess, sys, tempfile, threading, time, unittest, http.server
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "adapters"))
import config_compose as cc, hma_launch_gate as gate, hma_lifecycle as lc, launch_authorization as la, stack_verify as sv, netcheck as nc, hma_paths as hp, _ports
NOW = time.time(); DIG = sv.approved()["digest_sha256"]; PROXY = os.path.join(HERE, "..", "adapters", "inference_proxy.py"); MODEL = "qwen3.5:9b"
V4_OFF = "Rutas activas:\n 127.0.0.0 255.0.0.0 En vinculo 127.0.0.1 331\n 192.168.1.0 255.255.255.0 En vinculo 192.168.1.5 281\n"
V4_ON = V4_OFF + " 0.0.0.0 0.0.0.0 192.168.1.1 192.168.1.5 25\n"
BASE = "_config_version: 61\nplugins:\n  enabled: [google, hermes-mobile-app-connector, qqbot, weixin]\n  disabled: []\n_default_plugins_installed: [google, hermes-mobile-app-connector, qqbot, weixin]\nmodel: {provider: auto}\nagent:\n  run_budget_seconds: 300\n"
RECORDS = [{"id": f"R{i}", "valor": v} for i, v in enumerate([48, 52, 100, 7, 63], 1)]      # datos sinteticos; la referencia se calcula en Python, fuera del 'modelo'
def reference(records): return sorted(r["id"] for r in records if r["valor"] > 50)
CALLS = []
class FakeOllama(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _j(self, o, code=200): b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._j({"models": [{"name": MODEL, "digest": DIG}]} if self.path == "/api/tags" else ({"models": []} if self.path == "/api/ps" else {"data": []}))
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}"); last = body["messages"][-1]["content"]; CALLS.append(last[:8])
        if last.startswith("PLAN"): msg = {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "delegate_task", "arguments": json.dumps({"tasks": ["documental", "cuantitativo"]})}}]}
        elif last.startswith("WORKER"): msg = {"role": "assistant", "content": json.dumps({"ids": reference(RECORDS)})}       # respuesta SIMULADA determinista
        else: msg = {"role": "assistant", "content": json.dumps({"consolidado": reference(RECORDS), "fuentes": 2})}
        self._j({"model": MODEL, "choices": [{"message": msg}], "usage": {"prompt_tokens": 11, "completion_tokens": 7}})
def synthetic_home():
    d = tempfile.mkdtemp(prefix="home_sim_"); open(os.path.join(d, "config.yaml"), "w", encoding="utf-8", newline="").write(BASE); return d
def fake_preflight(variant="ok"):
    """Ejecutor inyectado (NO arranca nada): escribe el informe sellado como lo haria hermes_preflight_v2."""
    def run(cmd, timeout):
        a = {cmd[i]: cmd[i + 1] for i in range(len(cmd) - 1) if cmd[i].startswith("--")}
        if variant == "rc3": return 3
        if variant == "nofile": return 0
        ctx = {"fase": a["--phase"], "perfil": a["--profile"], "modelo": a["--model"], "proxy_port": int(a["--proxy-port"]), "max_inference": int(a["--max-inference"]), "deadline_s": int(a["--deadline-s"]), "config_sha256": a["--config-sha256"], "run_id": a["--run-id"], "endpoint": a["--endpoint"]}
        if variant == "otro_run": ctx["run_id"] = "otra-ejecucion"
        det = {sec: [{"comprobacion": c, "estado": "PASS", "detalle": ""} for c in ids] for sec, ids in la.REQUIRED_A.items()}
        if variant == "red_warn": [c.__setitem__("estado", "WARN") for c in det["NETWORK"] if c["comprobacion"] == "aislamiento_de_red_del_SO"]
        gen = time.time() - (10_000 if variant == "stale" else 0)
        json.dump(la.seal_report({"generado_epoch": gen, "contexto": ctx, "secciones": {k: "PASS" for k in det}, "detalle": det}), open(a["--out"], "w", encoding="utf-8")); return 0
    return run
class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.up = _ports.free_port(); cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", cls.up), FakeOllama); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.home = synthetic_home(); cls.local = tempfile.mkdtemp(prefix="local_sim_"); cls._ch, cls._lc = gate.ch.HERMES_HOME, hp.LOCAL; gate.ch.HERMES_HOME = cls.home; hp.LOCAL = cls.local
        gate.WAIVERS = os.path.join(cls.local, "waivers.json")
    @classmethod
    def tearDownClass(cls):
        gate.ch.HERMES_HOME, hp.LOCAL = cls._ch, cls._lc
        try: cls.srv.shutdown()
        except Exception: pass
    def proxy(self, extra, listen=None, deadline=60):
        tmp = tempfile.mkdtemp(prefix="px_"); st = os.path.join(tmp, "s.json"); cf = os.path.join(tmp, "close"); cn = os.path.join(tmp, "cancel"); listen = listen or _ports.free_port()
        cmd = [sys.executable, "-I", PROXY, "--listen-port", str(listen), "--upstream-port", str(self.up), "--model", MODEL, "--exp", "SIM", "--log", os.path.join(tmp, "l.jsonl"), "--state", st, "--max-inference", "4", "--deadline-s", str(deadline), "--cancel-file", cn, "--close-file", cf] + extra
        p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            if os.path.exists(st) or p.poll() is not None: break
            time.sleep(0.2)
        self.assertIsNone(p.poll(), "el proxy debe arrancar"); return p, st, cf, cn, listen
    STRICT = ["--strict", "--digest", DIG, "--upstream-pid", str(os.getpid()), "--allowed-tools", "delegate_task"]
    def call(self, port, text, tools=None):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=20); b = {"model": MODEL, "messages": [{"role": "user", "content": text}]}
        if tools: b["tools"] = [{"type": "function", "function": {"name": t}} for t in tools]
        try: c.request("POST", "/v1/chat/completions", body=json.dumps(b), headers={"Content-Type": "application/json"}); r = c.getresponse(); return r.status, r.read()
        except OSError: return 503, b""
    def stack(self, p, listen, st, run_id="sim-1", net=V4_OFF):
        env = {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_CONTEXT_LENGTH": "65536", "OLLAMA_HOST": f"127.0.0.1:{self.up}"}
        return sv.verify_stack("compat", self.up, listen, os.getpid(), p.pid, launcher_env=env, state_path=st, expected_budget=4, run_id=run_id, image_fn=lambda pid: "ollama.exe", net_runner=lambda fam: net if fam == 4 else "")

class F04_gate(Base):
    def ev(self, variant, run_id=None): return gate.evaluate("compat", now=time.time(), runner=fake_preflight(variant), run_id=run_id)
    def test_flujo_correcto_autoriza_con_preflight_de_esta_ejecucion(self):
        ok, why, rep, b = self.ev("ok"); self.assertTrue(ok, why); self.assertEqual(rep["contexto"]["run_id"], b["expected"]["run_id"]); self.assertTrue(os.path.exists(os.path.join(self.local, f"preflight_{b['expected']['run_id']}.json")))
    def test_subproceso_con_codigo_invalido_deniega(self): ok, why, *_ = self.ev("rc3"); self.assertFalse(ok); self.assertTrue(any("codigo de salida" in w for w in why))
    def test_sin_informe_de_esta_ejecucion_deniega_y_no_reutiliza_un_historico(self):
        hist = la.seal_report({"generado_epoch": time.time(), "contexto": {}, "secciones": {}, "detalle": {}}); json.dump(hist, open(os.path.join(hp.REPORTS, "PREFLIGHT_v2_ultimo.json") if False else os.path.join(self.local, "PREFLIGHT_v2_ultimo.json"), "w"))
        ok, why, *_ = self.ev("nofile"); self.assertFalse(ok); self.assertTrue(any("no genero el informe" in w for w in why))
    def test_informe_anterior_al_lanzamiento_deniega(self): ok, why, *_ = self.ev("stale"); self.assertFalse(ok); self.assertTrue(any("anterior al lanzamiento" in w for w in why))
    def test_informe_de_otra_ejecucion_deniega(self): ok, why, *_ = self.ev("otro_run"); self.assertFalse(ok); self.assertTrue(any("no corresponde a esta ejecucion" in w for w in why))
    def test_red_con_aviso_deniega_sin_exencion_posible(self):
        json.dump({"waivers": []}, open(gate.WAIVERS, "w")); ok, why, *_ = self.ev("red_warn"); self.assertFalse(ok); self.assertTrue(any("no admite exenciones" in w for w in why))
    def test_dos_ejecuciones_tienen_run_id_y_archivo_distintos(self):
        a = self.ev("ok")[3]["expected"]["run_id"]; b = self.ev("ok")[3]["expected"]["run_id"]; self.assertNotEqual(a, b)
    def test_config_candidata_invalida_no_llega_al_preflight(self):
        open(os.path.join(self.home, "config.yaml"), "w", newline="").write(BASE + "agent:\n  reasoning_effort: none\n")
        try: ok, why, rep, b = self.ev("ok")
        finally: open(os.path.join(self.home, "config.yaml"), "w", newline="").write(BASE)
        self.assertFalse(ok); self.assertTrue(any("no se pudo componer" in w for w in why), why)
class Integrado(Base):
    def test_ciclo_completo_normal(self):
        ok, why, rep, b = gate.evaluate("compat", now=time.time(), runner=fake_preflight("ok")); self.assertTrue(ok, why); run_id = b["expected"]["run_id"]       # A
        cfgp = os.path.join(self.home, "config.yaml"); antes = open(cfgp, "rb").read(); cg = cc.ConfigGuard(cfgp)
        with cg:
            cg.write_text(b["text"]); self.assertEqual(cc.validate_effective(cc.load_unique(open(cfgp, encoding="utf-8").read()), 11592, "compat"), [])
            p, st, cf, cn, lp = self.proxy(self.STRICT); closed = None
            try:
                sb = self.stack(p, lp, st, run_id); okb, whyb = la.authorize_stage_b(sb, lc.stage_b_expected("compat", run_id, self.up, lp)); self.assertTrue(okb, whyb)    # B (identidad SIMULADA)
                CALLS.clear(); s1, o1 = self.call(lp, "PLAN objetivo sintetico", ["delegate_task"]); s2, _ = self.call(lp, "WORKER documental"); s3, _ = self.call(lp, "WORKER cuantitativo"); s4, o4 = self.call(lp, "FINAL consolidar", ["delegate_task"])
                self.assertEqual([s1, s2, s3, s4], [200, 200, 200, 200]); self.assertIn("delegate_task", o1.decode()); s5, _ = self.call(lp, "WORKER extra"); self.assertEqual(s5, 429, "la quinta (sobre el presupuesto 4) se rechaza")
                stt = lc.read_state(st); self.assertEqual((stt["inference_consumidas"], stt["rechazadas_presupuesto"], stt["ejecutando_max"]), (4, 1, 1)); self.assertEqual(CALLS, ["PLAN obj", "WORKER d", "WORKER c", "FINAL co"])
                final = json.loads(json.loads(o4)["choices"][0]["message"]["content"]); self.assertEqual(final["consolidado"], reference(RECORDS), "la referencia se calculo en Python, independiente del 'modelo' simulado")
            finally: closed = lc.finish_proxy(p, cf, st, timeout_s=20)
            self.assertTrue(closed["cerrado_ordenado"] and not closed["forzado"], closed)
        self.assertEqual(open(cfgp, "rb").read(), antes); self.assertTrue(cg.identical)                                                                   # restauracion identica
        out = os.path.join(tempfile.mkdtemp(), "resultado.json"); json.dump({"id": "SIM", "status": "MOCK_VERIFIED", "proxy": stt, "cierre": closed}, open(out, "w")); self.assertEqual(json.load(open(out))["proxy"]["inference_consumidas"], 4)   # persistencia
    def test_etapa_B_deniega_si_faltan_controles_o_hay_ruta_o_run_id_ajeno(self):
        p, st, cf, cn, lp = self.proxy([])      # proxy SIN modo estricto
        try:
            sb = self.stack(p, lp, st); ok, why = la.authorize_stage_b(sb, lc.stage_b_expected("compat", "sim-1", self.up, lp)); self.assertFalse(ok); self.assertTrue(any("proxy_controles_obligatorios_activos" in w for w in why))
        finally: lc.finish_proxy(p, cf, st, timeout_s=15)
        p, st, cf, cn, lp = self.proxy(self.STRICT)
        try:
            ok, why = la.authorize_stage_b(self.stack(p, lp, st, net=V4_ON), lc.stage_b_expected("compat", "sim-1", self.up, lp)); self.assertFalse(ok); self.assertTrue(any("red_sin_ruta_por_defecto" in w for w in why))
            ok, why = la.authorize_stage_b(self.stack(p, lp, st), lc.stage_b_expected("compat", "otra", self.up, lp)); self.assertFalse(ok)
        finally: lc.finish_proxy(p, cf, st, timeout_s=15)
    def test_herramienta_no_autorizada_cancela_y_el_cierre_es_ordenado(self):
        p, st, cf, cn, lp = self.proxy(self.STRICT)
        try:
            s, _ = self.call(lp, "PLAN x", ["terminal"]); self.assertEqual(s, 403); self.assertEqual(self.call(lp, "WORKER y")[0], 503, "tras la violacion todo se rechaza")
            stt = lc.read_state(st); self.assertTrue(stt["cancelado"]); self.assertEqual(stt["causa_cancelacion"], "herramienta_no_autorizada"); self.assertEqual(stt["inference_consumidas"], 0)
        finally: r = lc.finish_proxy(p, cf, st, timeout_s=20)
        self.assertTrue(r["cerrado_ordenado"], r)
    def test_cancelacion_por_archivo_y_cierre(self):
        p, st, cf, cn, lp = self.proxy(self.STRICT)
        try:
            self.assertEqual(self.call(lp, "PLAN a", ["delegate_task"])[0], 200); open(cn, "w").write("x"); self.assertEqual(self.call(lp, "WORKER b")[0], 503)
            self.assertEqual(lc.read_state(st)["causa_cancelacion"], "archivo_de_cancelacion")
        finally: r = lc.finish_proxy(p, cf, st, timeout_s=20)
        self.assertTrue(r["cerrado_ordenado"], r)
    def test_plazo_total_agotado(self):
        p, st, cf, cn, lp = self.proxy(self.STRICT, deadline=3)
        try:
            time.sleep(4); self.assertEqual(self.call(lp, "PLAN a", ["delegate_task"])[0], 503); self.assertEqual(lc.read_state(st)["causa_cancelacion"], "plazo_agotado")
        finally: r = lc.finish_proxy(p, cf, st, timeout_s=20)
        self.assertTrue(r["cerrado_ordenado"], r)
    def test_proveedor_caido_cuenta_presupuesto_y_no_hay_fallback(self):
        s2 = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama); port2 = s2.server_address[1]; threading.Thread(target=s2.serve_forever, daemon=True).start()
        tmp = tempfile.mkdtemp(); st = os.path.join(tmp, "s.json"); cf = os.path.join(tmp, "c"); lp = _ports.free_port()
        p = subprocess.Popen([sys.executable, "-I", PROXY, "--listen-port", str(lp), "--upstream-port", str(port2), "--model", MODEL, "--exp", "SIMD", "--log", os.path.join(tmp, "l"), "--state", st, "--max-inference", "4", "--deadline-s", "60", "--close-file", cf], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                if os.path.exists(st): break
                time.sleep(0.2)
            s2.shutdown(); s2.server_close(); CALLS.clear(); code, _ = self.call(lp, "PLAN z", ["delegate_task"]); self.assertEqual(code, 502); self.assertEqual(CALLS, [], "no se fue a otro proveedor (el Ollama falso principal no recibio nada)")
            for _ in range(30):
                if lc.read_state(st)["inference_consumidas"] == 1: break
                time.sleep(0.1)
            self.assertEqual(lc.read_state(st)["inference_consumidas"], 1)
        finally: lc.finish_proxy(p, cf, st, timeout_s=20)
    def test_restauracion_tras_excepcion_durante_la_ejecucion(self):
        cfgp = os.path.join(self.home, "config.yaml"); antes = open(cfgp, "rb").read(); cg = cc.ConfigGuard(cfgp)
        try:
            with cg: cg.write_text("x: 1\n"); raise RuntimeError("fallo simulado del coordinador")
        except RuntimeError: pass
        self.assertEqual(open(cfgp, "rb").read(), antes); self.assertTrue(cg.identical)
    def test_el_lanzador_real_usa_los_mismos_controles(self):
        src = open(os.path.join(HERE, "hma_real.py"), encoding="utf-8").read()
        for tok in ('"--strict"', '"--close-file"', "lc.finish_proxy", "lc.stage_b_expected", "run_id=RUN_ID", '"--allowed-tools"', '"--digest"', '"--upstream-pid"', "netcheck.observe", "red_reconectada_o_no_observable"): self.assertIn(tok, src, tok)
        self.assertLess(src.index("gate.evaluate(MODE)"), src.index("subprocess.Popen([hp.OLLAMA_EXE")); self.assertLess(src.index("authorize_stage_b(sb"), src.index("hproc = subprocess.Popen"))
if __name__ == "__main__": unittest.main(verbosity=1)
