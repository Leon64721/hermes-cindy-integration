import copy, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import state_tools as stt, migrate_state as ms
OLD = {"actualizado": "2026-12-26", "hitos": {"B01": "PASS"}, "pendientes": ["PILOT-002"], "etapa2": {"B09": "PASS"}, "etapa3": {"resultados": {"incidente": "x"}}}
class T(unittest.TestCase):
    def test_estado_nuevo_coherente(self): new, h = ms.build(OLD); self.assertEqual(stt.validate(new), []); self.assertTrue(any(e["status"] == "SUPERSEDED" for e in h))
    def test_operacion_completada_y_pendiente_a_la_vez_se_detecta(self):
        new, _ = ms.build(OLD); new["pending_decisions"].append({"id": "X", "decision": "repetir B08", "ops": ["B08"]}); self.assertTrue(any("B08" in e for e in stt.validate(new)))
    def test_videos_no_pendientes_ni_B08_a_B11(self):
        new, _ = ms.build(OLD); new["operations"]["B09"] = "PENDING"; self.assertTrue(stt.validate(new)); new, _ = ms.build(OLD); new["operations"]["VIDEOS_10"] = "PENDING"; self.assertTrue(stt.validate(new))
    def test_zona_horaria_obligatoria(self):
        new, _ = ms.build(OLD); new["updated_at"] = "2026-12-27T10:00:00"; self.assertTrue(any("zona" in e for e in stt.validate(new)))
    def test_faltan_campos(self):
        new, _ = ms.build(OLD); del new["blockers"]; self.assertTrue(stt.validate(new))
    def test_escritura_atomica_y_relectura(self):
        p = os.path.join(tempfile.mkdtemp(), "s.json"); new, _ = ms.build(OLD); stt.atomic_write(p, new); self.assertEqual(json.load(open(p, encoding="utf-8")), new); self.assertFalse(os.path.exists(p + ".tmp"))
    def test_etapa_actual_no_puede_estar_completada(self):
        new, _ = ms.build(OLD); new["completed_stages"].append("ETAPA_3"); self.assertTrue(stt.validate(new))
    def test_recuperacion_tras_cierre_inesperado_durante_la_escritura(self):
        """Datos SINTETICOS en un directorio temporal: un cierre brusco deja un .tmp truncado; el estado vigente sigue siendo valido y la siguiente escritura lo reemplaza."""
        d = tempfile.mkdtemp(); p = os.path.join(d, "CURRENT_STATE.json"); new, _ = ms.build(OLD); stt.atomic_write(p, new)
        antes = open(p, "rb").read(); open(p + ".tmp", "w", encoding="utf-8").write('{"schema_version": 2, "updated_at": "2026-12-27T1')   # escritura interrumpida (sin os.replace)
        self.assertEqual(open(p, "rb").read(), antes)                       # el vigente no se corrompe
        self.assertEqual(stt.validate(json.load(open(p, encoding="utf-8"))), [])
        new2 = dict(new, current_task="otra tarea sintetica"); stt.atomic_write(p, new2)   # la siguiente escritura sobrescribe el .tmp huerfano
        self.assertEqual(json.load(open(p, encoding="utf-8"))["current_task"], "otra tarea sintetica"); self.assertFalse(os.path.exists(p + ".tmp"))
    def test_una_lista_historica_no_reanuda_una_tarea_completada(self):
        new, h = ms.build(OLD); pend_ops = {o for x in new["pending_decisions"] + new["blockers"] for o in (x.get("ops") or [])}
        self.assertTrue(pend_ops.isdisjoint({k for k, v in new["operations"].items() if v == "COMPLETED"}))
        self.assertTrue(all(e["status"] in ("SUPERSEDED", "COMPLETED", "INFO", "INCIDENT") for e in h))   # el historial no contiene PENDING reanudable

if __name__ == "__main__": unittest.main()
