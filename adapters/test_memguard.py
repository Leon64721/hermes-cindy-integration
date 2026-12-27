import os
import sys, time, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import memguard as mg

class Sim:
    """Lector simulado: lista de (duracion_s, ram_gib)."""
    def __init__(self, plan): self.plan, self.t0 = plan, time.monotonic()
    def __call__(self):
        t = time.monotonic() - self.t0; acc = 0
        for d, v in self.plan:
            acc += d
            if t < acc: return v, 20.0, 55.9
        return self.plan[-1][1], 20.0, 55.9

class T(unittest.TestCase):
    def test_classify_umbrales(self):
        self.assertEqual(mg.classify(6.01), mg.NORMAL); self.assertEqual(mg.classify(6.0), mg.WARN)
        self.assertEqual(mg.classify(5.0), mg.WARN); self.assertEqual(mg.classify(4.99), mg.HOLD)
        self.assertEqual(mg.classify(4.0), mg.HOLD); self.assertEqual(mg.classify(3.99), mg.CANCEL)
    def test_cancela_bajo_4gib_y_registra_tiempos(self):
        called = []
        g = mg.MemGuard(on_cancel=lambda: called.append(time.monotonic()), interval=0.05,
                        reader=Sim([(0.3, 12.0), (0.3, 5.5), (0.3, 4.5), (5, 3.2)])).start()
        time.sleep(1.4); rep = g.stop()
        self.assertEqual(len(called), 1, "el callback debe invocarse una sola vez")
        self.assertIsNotNone(rep["t_cancelacion_s"]); self.assertLess(rep["minimo_observado_gib"], 4.0)
        estados = [e["a"] for e in rep["eventos"] if e["evento"] == "estado"]
        self.assertEqual(estados, [mg.WARN, mg.HOLD, mg.CANCEL])
    def test_no_inicia_escalon_en_hold(self):
        g = mg.MemGuard(interval=0.05, reader=Sim([(5, 4.5)])).start(); time.sleep(0.2)
        self.assertFalse(g.allow_new_step()); g.stop()
    def test_normal_sin_cancelacion(self):
        called = []; g = mg.MemGuard(on_cancel=lambda: called.append(1), interval=0.05, reader=Sim([(5, 9.0)])).start()
        time.sleep(0.4); rep = g.stop(); self.assertEqual(called, []); self.assertIsNone(rep["t_cancelacion_s"])
    def test_lectura_real_y_sobrecarga(self):
        g = mg.MemGuard(interval=0.3).start(); time.sleep(3.2); rep = g.stop()
        self.assertGreaterEqual(rep["muestras"], 8); self.assertGreater(rep["ram_inicial_gib"], 0)
        print("\n[REAL] muestras en 3,2 s:", rep["muestras"], "| RAM ini/min/fin:", rep["ram_inicial_gib"], rep["minimo_observado_gib"], rep["ram_final_gib"])
if __name__ == "__main__": unittest.main(verbosity=2)
