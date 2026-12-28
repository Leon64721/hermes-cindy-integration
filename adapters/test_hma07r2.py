"""Regresiones HMA-07R2: F01/F02 (autorizacion estricta), F03 (sin exenciones en el perfil experimental), F04 (preflight por ejecucion), F05 (config efectiva), F06/F07 (proxy), red observada y puertos (T01).
Solo datos SINTETICOS, loopback y servidores simulados. No arranca Hermes ni Ollama reales."""
import copy, json, os, subprocess, sys, tempfile, time, unittest, http.server, threading
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "multiagent_research"))
import launch_authorization as la, stack_verify as sv, config_compose as cc, netcheck as nc, hma_lifecycle as lc, _ports
NOW = 1_800_000_000.0
EXP = {"fase": "compat", "perfil": "HERMES-ORCHESTRATOR", "modelo": "qwen3.5:9b", "proxy_port": 11592, "max_inference": 4, "deadline_s": 420, "config_sha256": "AAA", "run_id": "run-1", "endpoint": "http://127.0.0.1:11592/v1"}
def rep(ctx=None, mut=None):
    det = {sec: [{"comprobacion": c, "estado": "PASS", "detalle": ""} for c in ids] for sec, ids in la.REQUIRED_A.items()}
    r = {"generado_epoch": NOW - 5, "contexto": dict(ctx or EXP), "secciones": {k: "PASS" for k in det}, "detalle": det}
    if mut: mut(r)
    return la.seal_report(r)
def A(r, exp=EXP, w=()): return la.authorize_stage_a(r, exp, w, now=NOW)
def stack(run_id="run-1", op=11500, pp=11592, mut=None):
    chk = [{"id": i, "estado": "PASS", "detalle": ""} for i in la.required_stack_ids(op, pp)]
    for c in chk:
        if c["id"] == "contexto_efectivo": c["estado"] = "NOT_TESTED"
    r = {"fase": "compat", "run_id": run_id, "generado_epoch": NOW - 5, "checks": chk}
    if mut: mut(r)
    return r
EXPB = {"fase": "compat", "run_id": "run-1", "ollama_port": 11500, "proxy_port": 11592}

class F01_F02_F03(unittest.TestCase):
    def test_base_completa_autoriza(self): self.assertTrue(A(rep())[0]); self.assertTrue(la.authorize_stage_b(stack(), EXPB, now=NOW)[0])
    def test_F01_etapa_B_vacia_o_con_un_solo_check_rechazada(self):
        self.assertFalse(la.authorize_stage_b({"fase": "compat", "run_id": "run-1", "generado_epoch": NOW, "checks": []}, EXPB, now=NOW)[0])
        one = stack(); one["checks"] = one["checks"][:1]; ok, why = la.authorize_stage_b(one, EXPB, now=NOW); self.assertFalse(ok); self.assertTrue(any("obligatoria ausente" in w for w in why))
        self.assertFalse(la.authorize_stage_b(None, EXPB, now=NOW)[0]); self.assertFalse(la.authorize_stage_b({"checks": "x"}, EXPB, now=NOW)[0])
    def test_F01_cada_comprobacion_obligatoria_de_la_pila_es_necesaria(self):
        for cid in la.required_stack_ids(11500, 11592):
            r = stack(mut=lambda x, cid=cid: x.__setitem__("checks", [c for c in x["checks"] if c["id"] != cid])); self.assertFalse(la.authorize_stage_b(r, EXPB, now=NOW)[0], cid)
    def test_F01_informe_de_la_pila_de_otra_ejecucion_o_puertos(self):
        self.assertFalse(la.authorize_stage_b(stack(run_id="otra"), EXPB, now=NOW)[0]); self.assertFalse(la.authorize_stage_b(stack(), dict(EXPB, run_id=None), now=NOW)[0])
        self.assertFalse(la.authorize_stage_b(stack(), dict(EXPB, ollama_port=11501), now=NOW)[0], "los ids obligatorios dependen de los puertos esperados")
    def test_F01_un_estado_distinto_de_PASS_en_la_pila_bloquea(self):
        for st in ("BLOCKED", "WARN", "NOT_TESTED", "ERROR", None):
            r = stack(mut=lambda x, st=st: [c.__setitem__("estado", st) for c in x["checks"] if c["id"] == "proxy_responde"]); self.assertFalse(la.authorize_stage_b(r, EXPB, now=NOW)[0], str(st))
    def test_F02_secciones_vacias_rechazadas(self):
        def vacias(r): r["detalle"] = {s: [] for s in ("INFERENCE", "DEPENDENCIES", "DELEGATION", "NETWORK", "RESOURCES")}
        ok, why = A(rep(mut=vacias)); self.assertFalse(ok); self.assertTrue(any("ausente o vacia" in w for w in why))
    def test_F02_cada_comprobacion_obligatoria_de_la_etapa_A_es_necesaria(self):
        for sec, ids in la.REQUIRED_A.items():
            for cid in ids:
                r = rep(mut=lambda x, sec=sec, cid=cid: x["detalle"].__setitem__(sec, [c for c in x["detalle"][sec] if c["comprobacion"] != cid] or [{"comprobacion": "relleno", "estado": "PASS"}])); self.assertFalse(A(r)[0], f"{sec}/{cid}")
    def test_F02_expected_incompleto_o_ausente_rechazado(self):
        r = rep(); self.assertFalse(A(r, {"fase": "compat"})[0]); self.assertFalse(A(r, None)[0]); self.assertFalse(A(r, {})[0])
        for k in la.REQUIRED_CTX: self.assertFalse(A(r, {x: v for x, v in EXP.items() if x != k})[0], k); self.assertFalse(A(r, dict(EXP, **{k: ""}))[0], k)
    def test_F02_el_contexto_de_cada_campo_debe_coincidir(self):
        for k in la.REQUIRED_CTX:
            self.assertFalse(A(rep(), dict(EXP, **{k: "otro" if isinstance(EXP[k], str) else EXP[k] + 1}))[0], f"campo {k}")
    def test_F02_informe_sin_sello_modificado_o_futuro_o_antiguo(self):
        r = rep(); x = dict(r); x.pop("integridad"); self.assertFalse(A(x)[0])
        y = copy.deepcopy(r); y["detalle"]["NETWORK"][0]["estado"] = "PASS"; y["contexto"]["run_id"] = "otro"; self.assertFalse(A(y)[0])      # tocado sin re-sellar
        z = copy.deepcopy(r); z["generado_epoch"] = NOW - 10_000; self.assertFalse(A(la.seal_report(z))[0]); z["generado_epoch"] = NOW + 100; self.assertFalse(A(la.seal_report(z))[0])
    def test_F02_cualquier_estado_no_pass_en_cualquier_comprobacion_deniega(self):
        for st in ("WARN", "BLOCKED", "ERROR", "NOT_TESTED", "DESCONOCIDO", None):
            self.assertFalse(A(rep(mut=lambda x, st=st: x["detalle"]["RESOURCES"][0].__setitem__("estado", st)))[0], str(st))
    def test_F03_el_perfil_experimental_ignora_una_exencion_valida(self):
        def red_warn(r): [c.__setitem__("estado", "WARN") for c in r["detalle"]["NETWORK"] if c["comprobacion"] == "aislamiento_de_red_del_SO"]
        w = {"fase": "compat", "checks": ["aislamiento_de_red_del_SO"], "autorizado_por": "titular", "creado_epoch": NOW, "expira_epoch": NOW + 3600, "nonce": "a1b2c3d4e5f60718", "frase": la.WAIVER_PHRASE}; w["sello"] = la.waiver_digest(w)
        self.assertTrue(la.waiver_valid(w, NOW), "la exencion es valida como objeto; aun asi no se aplica a este perfil")
        ok, why = A(rep(mut=red_warn), EXP, [w]); self.assertFalse(ok); self.assertTrue(any("no admite exenciones" in x for x in why))
        leg = dict(EXP, perfil="LEGACY"); self.assertTrue(A(rep(leg, red_warn), leg, [w])[0], "un perfil heredado conserva el mecanismo (limitaciones documentadas)")
    def test_F03_aislamiento_solo_pasa_si_la_red_se_observa_sin_ruta_por_defecto(self):
        self.assertEqual(nc.classify(V4_OFF, "")["estado"], "PASS"); self.assertEqual(nc.classify(V4_ON, "")["estado"], "WARN")

V4_OFF = "Rutas activas:\n 127.0.0.0 255.0.0.0 En vinculo 127.0.0.1 331\n 192.168.1.0 255.255.255.0 En vinculo 192.168.1.5 281\nRutas persistentes:\n 0.0.0.0 0.0.0.0 192.168.1.1 192.168.1.5 25\n"
V4_ON = V4_OFF.replace("Rutas persistentes:", " 0.0.0.0 0.0.0.0 192.168.1.1 192.168.1.5 25\nRutas persistentes:")
V6_ON = "Rutas activas:\n 13 281 ::/0 fe80::1\n 1 331 ::1/128 En vinculo\n"
class Red(unittest.TestCase):
    def test_sin_ruta_por_defecto_pasa_y_la_persistente_no_cuenta(self): r = nc.classify(V4_OFF, ""); self.assertEqual((r["estado"], r["defecto_v4"]), ("PASS", 0))
    def test_ruta_por_defecto_activa_es_warn(self): self.assertEqual(nc.classify(V4_ON, "")["estado"], "WARN"); self.assertEqual(nc.classify(V4_ON, "")["defecto_v4"], 1)
    def test_ipv6_por_defecto_es_warn_aunque_ipv4_este_cortada(self): r = nc.classify(V4_OFF, V6_ON); self.assertEqual((r["estado"], r["defecto_v6"]), ("WARN", 1))
    def test_formato_desconocido_o_vacio_no_es_evidencia(self):
        for t in ("", "basura", "Active Routes:\n"): self.assertEqual(nc.classify(t, "")["estado"], "BLOCKED", repr(t))
    def test_observe_acepta_un_ejecutor_sintetico(self): self.assertEqual(nc.observe(lambda fam: V4_OFF if fam == 4 else "")["estado"], "PASS")
    def test_no_modifica_nada(self):
        src = open(os.path.join(HERE, "netcheck.py"), encoding="utf-8").read(); self.assertNotIn("netsh", src); self.assertNotIn("Set-", src); self.assertNotIn("route add", src); self.assertNotIn("route delete", src); self.assertNotIn("socket", src)

BASE = """_config_version: 61
plugins:
  enabled: [google, hermes-mobile-app-connector, qqbot, weixin]
  disabled: []
_default_plugins_installed: [google, hermes-mobile-app-connector, qqbot, weixin]
model: {provider: auto}
agent:
  run_budget_seconds: 300
"""
def good(phase="compat"):
    _, cfg = cc.compose(BASE, cc.overlay_for(phase, 11592), disable=cc.PLUGINS_A_DESACTIVAR); return cfg
class F05(unittest.TestCase):
    def test_config_valida_en_ambas_fases(self):
        for ph in ("compat", "pilot"): self.assertEqual(cc.validate_effective(good(ph), 11592, ph), [], ph)
    def test_cada_defecto_se_detecta(self):
        muts = {"clave raiz": lambda c: c.update(toolsets=["terminal"]), "mcp": lambda c: c.update(mcp_servers={"x": {}}), "tres trabajadores": lambda c: c["delegation"].update(max_tasks_per_call=3),
                "oneshot 3": lambda c: c["delegation"].update(oneshot_max_children=3), "concurrencia 2": lambda c: c["delegation"].update(max_concurrent_children=2), "profundidad 2": lambda c: c["delegation"].update(max_spawn_depth=2),
                "mcp heredado": lambda c: c["delegation"].update(inherit_mcp_toolsets=True), "reasoning": lambda c: c["agent"].update(reasoning_effort="medium"), "sin run_budget": lambda c: c["agent"].pop("run_budget_seconds"),
                "run_budget de otra fase": lambda c: c["agent"].update(run_budget_seconds=999), "plugin habilitado": lambda c: c["plugins"].update(enabled=["qqbot"]), "plugin sin desactivar": lambda c: c["plugins"].update(disabled=["google"]),
                "lazy installs": lambda c: c["security"].update(allow_lazy_installs=True), "catalogo": lambda c: c["model_catalog"].update(enabled=True), "updates.check": lambda c: c["updates"].update(check=True), "otro modelo": lambda c: c["model"].update(default="gemma4:31b"),
                "proveedor": lambda c: c["model"].update(provider="openrouter"), "url principal": lambda c: c["model"].update(base_url="http://127.0.0.1:11434/v1"), "otra url": lambda c: c["model"].update(base_url="http://127.0.0.1:9999/v1"),
                "fallback": lambda c: c.update(fallback_model={"x": 1}), "autoactualizacion": lambda c: c["plugins"].update(auto_apply=True), "timeout de hijo": lambda c: c["delegation"].update(child_timeout_seconds=1),
                "hijos sin limite": lambda c: c["delegation"].pop("max_iterations")}
        for n, m in muts.items():
            c = good(); m(c); self.assertTrue(cc.validate_effective(c, 11592, "compat"), n)
    def test_una_sola_seccion_agent_conserva_run_budget_y_detecta_duplicado(self):
        text, cfg = cc.compose(BASE, cc.overlay_for("compat", 11592), disable=cc.PLUGINS_A_DESACTIVAR); self.assertEqual(text.count("\nagent:"), 1 if not text.startswith("agent:") else 1); self.assertIn("run_budget_seconds", cfg["agent"])
        self.assertTrue(cc.find_duplicates(BASE + "agent:\n  reasoning_effort: none\n"), "la concatenacion antigua se detecta")
    def test_sin_modificar_la_config_global(self):
        d = tempfile.mkdtemp(); p = os.path.join(d, "config.yaml"); open(p, "w", encoding="utf-8", newline="").write(BASE); a = open(p, "rb").read()
        with cc.ConfigGuard(p) as g: g.write_text("x: 1\n")
        self.assertEqual(open(p, "rb").read(), a)

class Fake(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _j(self, o, code=200): b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._j({"models": [{"name": "qwen3.5:9b", "digest": DIG}]} if self.path == "/api/tags" else {"data": []})
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); self.rfile.read(n); self._j({"model": "qwen3.5:9b", "choices": [{"message": {"content": "{}"}}], "usage": {"prompt_tokens": 3, "completion_tokens": 2}})
DIG = sv.approved()["digest_sha256"]; PROXY = os.environ.get("HMA_TEST_PROXY") or os.path.join(HERE, "inference_proxy.py")
def start_proxy(extra, upstream_port, listen):
    tmp = tempfile.mkdtemp(prefix="r2_"); st = os.path.join(tmp, "s.json"); cf = os.path.join(tmp, "close")
    cmd = [sys.executable, "-I", PROXY, "--listen-port", str(listen), "--upstream-port", str(upstream_port), "--model", "qwen3.5:9b", "--exp", "R2", "--log", os.path.join(tmp, "l.jsonl"), "--state", st, "--max-inference", "4", "--deadline-s", "120"] + extra(cf)
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT), st, cf
class F06_F07(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.up = _ports.free_port(); cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", cls.up), Fake); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown()
    def test_F07_modo_estricto_exige_digest_pid_y_herramientas(self):
        for faltan in (["--digest"], ["--upstream-pid"], ["--allowed-tools"], ["--digest", "--upstream-pid", "--allowed-tools"]):
            def extra(cf, faltan=faltan):
                full = {"--digest": DIG, "--upstream-pid": str(os.getpid()), "--allowed-tools": "delegate_task"}; a = ["--strict"]
                for k, v in full.items():
                    if k not in faltan: a += [k, v]
                return a
            p, st, cf = start_proxy(extra, self.up, _ports.free_port()); out = p.communicate(timeout=20)[0].decode("utf-8", "replace")
            self.assertEqual(p.returncode, 6, faltan); self.assertIn("modo estricto", out)
    def test_F07_estricto_completo_arranca_y_declara_sus_controles(self):
        lp = _ports.free_port(); p, st, cf = start_proxy(lambda cf: ["--strict", "--digest", DIG, "--upstream-pid", str(os.getpid()), "--allowed-tools", "delegate_task", "--close-file", cf], self.up, lp)
        try:
            for _ in range(50):
                if os.path.exists(st) or p.poll() is not None: break
                time.sleep(0.2)
            self.assertIsNone(p.poll()); self.assertEqual(lc.read_state(st)["controles"], {"strict": True, "digest": True, "upstream_pid": True, "allowed_tools": True})
            self.assertTrue(lc.finish_proxy(p, cf, st, timeout_s=15)["cerrado_ordenado"])
        finally:
            if p.poll() is None: p.kill()
    def test_F07_digest_incorrecto_o_pid_ajeno_impide_arrancar(self):
        p, st, cf = start_proxy(lambda cf: ["--strict", "--digest", "0" * 64, "--upstream-pid", str(os.getpid()), "--allowed-tools", "delegate_task"], self.up, _ports.free_port()); p.communicate(timeout=20); self.assertEqual(p.returncode, 5)
        p, st, cf = start_proxy(lambda cf: ["--strict", "--digest", DIG, "--upstream-pid", "999999", "--allowed-tools", "delegate_task"], self.up, _ports.free_port()); p.communicate(timeout=20); self.assertEqual(p.returncode, 4)
    def test_F06_cierre_ordenado_normal_deja_estado_cerrado_y_permite_la_siguiente_ejecucion(self):
        lp = _ports.free_port(); p, st, cf = start_proxy(lambda cf: ["--close-file", cf], self.up, lp)
        for _ in range(50):
            if os.path.exists(st): break
            time.sleep(0.2)
        r = lc.finish_proxy(p, cf, st, timeout_s=15); self.assertTrue(r["cerrado_ordenado"], r); self.assertFalse(r["forzado"]); self.assertEqual(lc.read_state(st)["estado"], "cerrado"); self.assertIsNotNone(p.poll())
        p2 = subprocess.Popen([sys.executable, "-I", PROXY, "--listen-port", str(_ports.free_port()), "--upstream-port", str(self.up), "--model", "qwen3.5:9b", "--exp", "R2b", "--log", st + ".l", "--state", st, "--close-file", cf + "2"]); time.sleep(2)
        try: self.assertIsNone(p2.poll(), "un estado 'cerrado' no bloquea la ejecucion siguiente (y el contador vuelve a empezar solo desde ese estado)")
        finally: p2.kill()
    def test_F06_si_no_cierra_se_finaliza_solo_el_proceso_propio_y_se_registra(self):
        d = tempfile.mkdtemp(); st = os.path.join(d, "s.json"); json.dump({"estado": "activo"}, open(st, "w")); p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        r = lc.finish_proxy(p, os.path.join(d, "c"), st, timeout_s=1.0); self.assertTrue(r["forzado"]); self.assertFalse(r["cerrado_ordenado"]); self.assertIsNotNone(p.poll())
    def test_F06_durante_el_cierre_las_peticiones_nuevas_se_rechazan(self):
        import http.client
        lp = _ports.free_port(); p, st, cf = start_proxy(lambda cf: ["--close-file", cf], self.up, lp)
        try:
            for _ in range(50):
                if os.path.exists(st): break
                time.sleep(0.2)
            open(cf, "w").write("x"); time.sleep(0.4); c = http.client.HTTPConnection("127.0.0.1", lp, timeout=5)
            try: c.request("POST", "/v1/chat/completions", body=json.dumps({"model": "qwen3.5:9b", "messages": [{"role": "user", "content": "x"}]}), headers={"Content-Type": "application/json"}); code = c.getresponse().status
            except OSError: code = 503
            self.assertEqual(code, 503)
        finally:
            if p.poll() is None: p.kill()

    def test_F06_un_lector_concurrente_no_provoca_la_detencion_segura_del_proxy(self):
        """Regresion del defecto hallado en HMA-07R2: en Windows un lector del estado podia impedir el os.replace y el proxy se auto-cancelaba ('fallo_al_guardar_estado'); el vigilante tambien abortaba por 'estado ilegible'."""
        import http.client
        lp = _ports.free_port(); p, st, cf = start_proxy(lambda cf: ["--close-file", cf, "--max-meta", "200"], self.up, lp); stop = threading.Event(); reads = [0]
        for _ in range(50):
            if os.path.exists(st): break
            time.sleep(0.2)
        def hammer():
            while not stop.is_set():
                try: open(st, encoding="utf-8").read(); reads[0] += 1
                except OSError: pass
                time.sleep(0.002)      # ~500 lecturas/s: 500 veces mas que el vigilante real (1 Hz)
        th = threading.Thread(target=hammer, daemon=True); th.start()
        try:
            for _ in range(60):
                c = http.client.HTTPConnection("127.0.0.1", lp, timeout=5); c.request("GET", "/v1/models"); c.getresponse().read(); c.close()
            time.sleep(0.5); stop.set(); th.join(2); s = lc.read_state(st)
            self.assertFalse(s.get("cancelado"), f"el proxy se cancelo por un lector concurrente: {s.get('causa_cancelacion')}"); self.assertGreater(reads[0], 50); self.assertEqual(s["meta"], 60)
        finally:
            stop.set(); lc.finish_proxy(p, cf, st, timeout_s=15)

class T01_puertos(unittest.TestCase):
    def test_las_suites_no_usan_puertos_fijos_ni_comparten_rangos(self):
        import re
        for f in ("test_proxy.py", "test_proxy_hardening.py"):
            src = open(os.path.join(HERE, "..", "multiagent_research", f), encoding="utf-8").read(); self.assertFalse(re.findall(r"\b11[0-9]{3}\b", src), f)
    def test_asignacion_sin_repeticiones_y_sin_puertos_reservados(self):
        ps = [_ports.free_port() for _ in range(150)]; self.assertEqual(len(set(ps)), 150); self.assertFalse(set(ps) & _ports.RESERVED)
    def test_las_dos_suites_pasan_ejecutadas_a_la_vez(self):
        """Prueba real de independencia: ambas suites en PARALELO (antes colisionaban 11581/11582). Cada una con su propio proceso y puertos efimeros."""
        d = os.path.join(HERE, "..", "multiagent_research")
        ps = [subprocess.Popen([sys.executable, "-W", "ignore", os.path.join(d, f)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=d) for f in ("test_proxy.py", "test_proxy_hardening.py")]
        rcs = [p.wait(timeout=240) for p in ps]; self.assertEqual(rcs, [0, 0], rcs)
if __name__ == "__main__": unittest.main(verbosity=1)
