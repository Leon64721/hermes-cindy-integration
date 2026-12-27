"""Regresion especifica del incidente HMA-07 (sin lanzar Hermes, sin red, sin instalaciones)."""
import json, os, runpy, sys, unittest, io, contextlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adapters"))
import cindy_hermes as ch
H = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); HMA07 = H + r"\sandbox\hermes_home_hma07"
class T(unittest.TestCase):
    def test_entorno_del_adaptador_bloquea_instalaciones_bajo_demanda(self): self.assertEqual(ch.build_env().get("HERMES_DISABLE_LAZY_INSTALLS"), "1")
    def test_home_autorizado_es_el_conocido(self): self.assertTrue(os.path.normcase(ch.HERMES_HOME).endswith("hermes_home_test"))
    def test_preflight_bloquea_un_home_nuevo_o_hma07(self):
        orig = ch.HERMES_HOME; ch.HERMES_HOME = HMA07
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                try: runpy.run_path(H + r"\adapters\hermes_preflight_v2.py", run_name="__main__")
                except SystemExit: pass
            d = json.load(open(H + r"\reports\PREFLIGHT_v2_ultimo.json", encoding="utf-8"))
            self.assertEqual(d["secciones"]["DEPENDENCIES"], "BLOCKED"); self.assertEqual(d["estado_global"], "BLOCKED")
        finally: ch.HERMES_HOME = orig
    def test_preflight_no_convierte_network_en_pass(self):
        with contextlib.redirect_stdout(io.StringIO()):
            try: runpy.run_path(H + r"\adapters\hermes_preflight_v2.py", run_name="__main__")
            except SystemExit: pass
        d = json.load(open(H + r"\reports\PREFLIGHT_v2_ultimo.json", encoding="utf-8")); self.assertEqual(d["secciones"]["NETWORK"], "WARN"); self.assertNotEqual(d["estado_global"], "PASS")
    def test_el_entorno_hma07_no_se_ha_modificado_desde_el_incidente(self):
        n = sz = 0; mx = 0
        for d, ds, fs in os.walk(HMA07 + r"\installs"):
            ds[:] = [x for x in ds if x != "__pycache__"]
            for f in fs: st = os.stat(os.path.join(d, f)); n += 1; sz += st.st_size; mx = max(mx, st.st_mtime)
        self.assertEqual((n, sz), (16425, 410253397)); self.assertLess(mx, __import__("time").mktime((2026, 12, 27, 13, 10, 0, 0, 0, -1)))
    def test_adaptador_no_ofrece_delegacion_en_perfil_lite(self): self.assertNotIn("delegation", set(ch.TOOL_TO_TOOLSET.values()))
if __name__ == "__main__": unittest.main(verbosity=2)
