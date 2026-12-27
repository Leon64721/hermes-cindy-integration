import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config_compose as cc
BASE = "\ufeff_config_version: 61\r\nplugins:\r\n  enabled:\r\n    - google\r\n    - hermes-mobile-app-connector\r\n    - qqbot\r\n    - weixin\r\n  disabled: []\r\n_default_plugins_installed:\r\n  - google\r\nmodel:\r\n  provider: custom\r\n  base_url: http://127.0.0.1:11434/v1\r\n  default: qwen3.5:9b\r\n  context_length: 65536\r\n\r\nagent:\r\n  run_budget_seconds: 300\r\n"
class T(unittest.TestCase):
    def test_duplicado_detectado(self):
        self.assertTrue(cc.find_duplicates("agent:\n  a: 1\nagent:\n  b: 2\n")); self.assertTrue(cc.find_duplicates("x:\n  a: 1\n  a: 2\n")); self.assertFalse(cc.find_duplicates(BASE))
    def test_la_concatenacion_antigua_duplica_agent(self):
        viejo = BASE + "\ndelegation:\n  max_spawn_depth: 1\nagent:\n  reasoning_effort: none\n"
        self.assertTrue(cc.find_duplicates(viejo), "el defecto (agent duplicado) debe detectarse")
    def test_composicion_una_sola_seccion_agent_y_conserva_valores(self):
        text, cfg = cc.compose(BASE, cc.overlay_for("pilot", 11592), disable=cc.PLUGINS_A_DESACTIVAR)
        self.assertEqual(text.count("\nagent:"), 1 if not text.startswith("agent:") else 0 + 1)
        self.assertEqual(cfg["agent"]["reasoning_effort"], "none"); self.assertIn("_default_plugins_installed", cfg); self.assertEqual(cfg["_config_version"], 61)
        self.assertEqual(cc.load_unique(text), cfg)
    def test_precedencia_del_overlay_sobre_la_base(self):
        _, cfg = cc.compose(BASE, cc.overlay_for("compat", 11592)); self.assertEqual(cfg["agent"]["run_budget_seconds"], 380)
    def test_plugins_desactivados_y_sin_reinstalacion(self):
        _, cfg = cc.compose(BASE, cc.overlay_for("compat", 11592), disable=cc.PLUGINS_A_DESACTIVAR)
        self.assertEqual(cfg["plugins"]["enabled"], []); self.assertEqual(sorted(cfg["plugins"]["disabled"]), sorted(cc.PLUGINS_A_DESACTIVAR)); self.assertEqual(cfg["_default_plugins_installed"], ["google"])
    def test_validacion_efectiva_detecta_defectos(self):
        _, ok = cc.compose(BASE, cc.overlay_for("pilot", 11592), disable=cc.PLUGINS_A_DESACTIVAR); self.assertEqual(cc.validate_effective(ok, 11592), [])
        _, mal = cc.compose(BASE, {}, disable=()); self.assertTrue(cc.validate_effective(mal, 11592))
    def test_jerarquia_de_tiempos(self):
        for f, t in cc.TIEMPOS.items(): self.assertEqual(cc.check_hierarchy(t), [], f)
        self.assertTrue(cc.check_hierarchy(dict(cc.TIEMPOS["pilot"], run_budget_seconds=2000)))
        self.assertLessEqual(cc.TIEMPOS["compat"]["proxy_deadline_s"], 420); self.assertLessEqual(cc.TIEMPOS["pilot"]["proxy_deadline_s"], 1200)
        self.assertEqual((cc.TIEMPOS["compat"]["max_inference"], cc.TIEMPOS["pilot"]["max_inference"]), (4, 8))
    def _tmp(self):
        d = tempfile.mkdtemp(); p = os.path.join(d, "config.yaml"); open(p, "wb").write(BASE.encode("utf-8")); return p
    def test_restauracion_tras_excepcion(self):
        p = self._tmp(); orig = open(p, "rb").read()
        try:
            with cc.ConfigGuard(p) as g: g.write_text("x: 1\n"); raise RuntimeError("fallo simulado")
        except RuntimeError: pass
        self.assertEqual(open(p, "rb").read(), orig); self.assertFalse(os.path.exists(p + ".hma_guard"))
    def test_restauracion_tras_cancelacion(self):
        p = self._tmp(); orig = open(p, "rb").read()
        try:
            with cc.ConfigGuard(p) as g: g.write_text("x: 1\n"); raise KeyboardInterrupt()
        except KeyboardInterrupt: pass
        self.assertEqual(open(p, "rb").read(), orig)
    def test_recuperacion_tras_cierre_brusco(self):
        p = self._tmp(); orig = open(p, "rb").read(); g = cc.ConfigGuard(p); g.__enter__(); g.write_text("x: 1\n")   # simula muerte del proceso: no se llama a restore
        g.active = False; self.assertNotEqual(open(p, "rb").read(), orig)
        g2 = cc.ConfigGuard(p); self.assertEqual(g2.recover_stale(), "restaurada_tras_cierre_brusco"); self.assertEqual(open(p, "rb").read(), orig)
    def test_restauracion_normal_identica(self):
        p = self._tmp(); orig = open(p, "rb").read()
        with cc.ConfigGuard(p) as g: g.write_text(cc.compose(BASE, cc.overlay_for("compat", 11592))[0])
        self.assertTrue(g.identical); self.assertEqual(open(p, "rb").read(), orig)
if __name__ == "__main__": unittest.main(verbosity=1)
