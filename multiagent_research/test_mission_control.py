"""Pruebas del controlador de misiones y del grupo de control HMA-09: MOCK_VERIFIED. NO hay inferencia real ni Hermes."""
import json, os, sys, tempfile, time, unittest
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "adapters"))
import mission_controller as mc, hma09_control as c9
CASE = c9.make_case(40, 50.0, 74.0, 52.0)   # verdad independiente: 48 %; afirmado 52 % => contradiccion
def good_chat(log=None):
    def chat(msgs):
        u = msgs[1]["content"]
        if "afirmacion porcentual" in u: out = {"claim_pct": 52.0, "quote": "el metodo mejoro el resultado un 52 %"}
        elif "cambio porcentual real" in u: out = {"computed_pct": 48.0, "formula": "(74-50)/50"}
        else: out = {"contradiction": True, "claim_pct": 52.0, "computed_pct": 48.0, "explanation": "52 vs 48"}
        if log is not None: log.append(msgs[0]["content"])
        return json.dumps(out), {"prompt_tokens": 100, "completion_tokens": 20}
    return chat
class Control(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp(); self.p = os.path.join(self.d, "m.json")
    def test_flujo_normal_3_inferencias_y_verdad_independiente(self):
        m, log = c9.run_control(self.p, CASE, good_chat())
        self.assertEqual(m["status"], "COMPLETED"); self.assertEqual(m["used_inferences"], 3); self.assertEqual([x["tarea"] for x in log], ["doc", "quant", "consolidacion"])
        self.assertEqual(CASE["_truth"], 48.0); self.assertNotIn("_truth", json.dumps(c9.prompts(CASE)))   # la verdad no se entrega al modelo
    def test_calculo_incorrecto_reintenta_dos_veces_y_falla(self):
        n = [0]
        def chat(msgs):
            n[0] += 1
            if "cambio porcentual real" in msgs[1]["content"]: return json.dumps({"computed_pct": 52.0, "formula": "x"}), {}
            return good_chat()(msgs)
        m, _ = c9.run_control(self.p, CASE, chat, max_inf=10); T = {t["id"]: t for t in m["tasks"]}
        self.assertEqual(T["quant"]["state"], "FAILED"); self.assertEqual(T["quant"]["attempts"], 2); self.assertEqual(T["cons"]["state"], "BLOCKED"); self.assertEqual(m["status"], "FAILED")
    def test_json_malo_se_reintenta_una_vez_y_se_recupera(self):
        n = {"q": 0}
        def chat(msgs):
            if "cambio porcentual real" in msgs[1]["content"]:
                n["q"] += 1
                if n["q"] == 1: return "no soy json", {}
            return good_chat()(msgs)
        m, _ = c9.run_control(self.p, CASE, chat, max_inf=10); self.assertEqual(m["status"], "COMPLETED"); self.assertEqual({t["id"]: t for t in m["tasks"]}["quant"]["attempts"], 2)
    def test_consolidacion_con_cifras_inventadas_se_rechaza(self):
        def chat(msgs):
            if "Informe documental" in msgs[1]["content"]: return json.dumps({"contradiction": True, "claim_pct": 99.0, "computed_pct": 48.0, "explanation": "x"}), {}
            return good_chat()(msgs)
        m, _ = c9.run_control(self.p, CASE, chat, max_inf=10); self.assertEqual({t["id"]: t for t in m["tasks"]}["cons"]["state"], "FAILED")
    def test_cita_inexistente_se_rechaza(self):
        def chat(msgs):
            if "afirmacion porcentual" in msgs[1]["content"]: return json.dumps({"claim_pct": 52.0, "quote": "texto que no existe"}), {}
            return good_chat()(msgs)
        m, _ = c9.run_control(self.p, CASE, chat, max_inf=10); self.assertEqual({t["id"]: t for t in m["tasks"]}["doc"]["state"], "FAILED")
    def test_presupuesto_no_se_amplia_y_espera_al_usuario(self):
        m, _ = c9.run_control(self.p, CASE, good_chat(), max_inf=2); T = {t["id"]: t for t in m["tasks"]}
        self.assertEqual(m["status"], "WAITING_FOR_USER_DECISION"); self.assertEqual(T["cons"]["state"], "WAITING_FOR_USER_DECISION"); self.assertEqual(m["used_inferences"], 2)
    def test_recursos_bajos_bloquean_sin_ejecutar(self):
        called = []
        m, _ = c9.run_control(self.p, CASE, lambda msgs: (called.append(1), good_chat()(msgs))[1], resources=lambda: 3.0); self.assertEqual(called, []); self.assertIn("RAM libre", {t["id"]: t for t in m["tasks"]}["doc"]["error"])
    def test_cancelacion(self):
        cf = os.path.join(self.d, "cancel"); open(cf, "w").write("1"); m, _ = c9.run_control(self.p, CASE, good_chat(), cancel_file=cf); self.assertEqual(m["status"], "BLOCKED"); self.assertEqual(m["used_inferences"], 0)
    def test_timeout_de_tarea_cuenta_intento_y_no_bucle(self):
        tasks = [{"id": "a", "timeout_s": 0.2}]; mc.new_mission(self.p, "T", tasks, 5, 60)
        m = mc.run(self.p, {"a": lambda t: (time.sleep(1.0), {"result": 1, "inferences": 1})[1]}); a = m["tasks"][0]; self.assertEqual((a["state"], a["attempts"]), ("FAILED", 2))
    def test_recuperacion_tras_interrupcion(self):
        tasks = [{"id": "a"}]; m = mc.new_mission(self.p, "R", tasks, 5, 60); m["tasks"][0].update(state="RUNNING", attempts=1); json.dump(m, open(self.p, "w"))
        out = mc.run(self.p, {"a": lambda t: {"result": 1, "inferences": 1}}); a = out["tasks"][0]; self.assertEqual((a["state"], a["attempts"]), ("COMPLETED", 2)); self.assertIn("interrumpida", a["history"][0])
    def test_interrupcion_sin_intentos_no_se_reejecuta(self):
        tasks = [{"id": "a"}]; m = mc.new_mission(self.p, "R", tasks, 5, 60); m["tasks"][0].update(state="RUNNING", attempts=2); json.dump(m, open(self.p, "w"))
        called = []; out = mc.run(self.p, {"a": lambda t: called.append(1)}); self.assertEqual((out["tasks"][0]["state"], called), ("BLOCKED", []))
    def test_una_tarea_pesada_a_la_vez(self):
        import threading; act = [0]; mx = [0]; lk = threading.Lock()
        def f(t):
            with lk: act[0] += 1; mx[0] = max(mx[0], act[0])
            time.sleep(0.05)
            with lk: act[0] -= 1
            return {"result": 1, "inferences": 1}
        mc.new_mission(self.p, "S", [{"id": "a"}, {"id": "b"}, {"id": "c"}], 9, 60); mc.run(self.p, {"a": f, "b": f, "c": f}); self.assertEqual(mx[0], 1)
    def test_validacion_de_la_mision(self):
        with self.assertRaises(ValueError): mc.new_mission(self.p, "x", [{"id": "a"}, {"id": "a"}], 1, 1)
        with self.assertRaises(ValueError): mc.new_mission(self.p, "x", [{"id": "a", "deps": ["z"]}], 1, 1)
        with self.assertRaises(ValueError): mc.new_mission(self.p, "x", [{"id": "a", "deps": ["b"]}, {"id": "b", "deps": ["a"]}], 1, 1)
    def test_necesita_decision_del_usuario(self):
        mc.new_mission(self.p, "U", [{"id": "a"}], 5, 60); m = mc.run(self.p, {"a": lambda t: {"needs_user": "instalar un programa"}}); self.assertEqual((m["tasks"][0]["state"], m["status"]), ("WAITING_FOR_USER_DECISION", "WAITING_FOR_USER_DECISION"))
    def test_no_hay_llamadas_reales(self):
        src = open(os.path.join(H, "test_mission_control.py"), encoding="utf-8").read(); self.assertNotIn("ollama_chat(", src.replace("def test_no_hay_llamadas_reales", "").replace('assertNotIn("ollama_chat("', ""))
if __name__ == "__main__": unittest.main()
