"""Migracion CONTROLADA y REVERSIBLE: CURRENT_STATE.json (v1, mezclado) -> CURRENT_STATE.json v2 (solo vigente) + HISTORY.jsonl (cronologico). No elimina informacion.
Respaldo privado previo en local/backup_private/ (no versionado). Reversion: copiar el respaldo sobre CURRENT_STATE.json. Uso: python migrate_state.py [--apply]"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import state_tools as stt, hma_paths as hp
def live_processes():
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, encoding="mbcs", errors="replace").stdout.lower()
    return [n for n in ("hermes.exe", "ollama_llama_server.exe") if n in out]
def build(old):
    h = []
    def ev(ts, kind, id_, status, summary, src): h.append({"ts": ts, "project": "hermes", "kind": kind, "id": id_, "status": status, "summary": summary, "source": src})
    for k, v in old.get("hitos", {}).items(): ev("2026-12-26", "hito", k, "COMPLETED", v, "CURRENT_STATE.json(v1).hitos")
    for k, v in old.get("etapa2", {}).items(): ev("2026-12-26/27", "etapa2", k, "COMPLETED" if k not in ("proximo",) else "INFO", str(v)[:300], "CURRENT_STATE.json(v1).etapa2")
    e3 = old.get("etapa3", {})
    for k, v in (e3.get("resultados") or {}).items(): ev("2026-12-27", "etapa3", k, "COMPLETED" if k != "incidente" else "INCIDENT", str(v)[:300], "CURRENT_STATE.json(v1).etapa3")
    for p in old.get("pendientes", []): ev("2026-12-26T21:55", "pendiente_historico", p[:60], "SUPERSEDED", "pendiente vigente en la version v1; completado o reclasificado despues (ver reports/ y multiagent_research/)", "CURRENT_STATE.json(v1).pendientes")
    ev("2026-12-27", "migracion", "STATE_V1_TO_V2", "COMPLETED", "estado migrado a v2; v1 conservado en local/backup_private", "reports/migrate_state.py")
    ops = {"ETAPA_1": "COMPLETED", "ETAPA_2": "COMPLETED", "B01": "COMPLETED", "B02v2": "COMPLETED", "B03": "COMPLETED", "B04": "COMPLETED", "B05": "COMPLETED", "B06": "COMPLETED", "B07": "COMPLETED", "B08": "COMPLETED", "B09": "COMPLETED", "B10": "COMPLETED", "B11": "COMPLETED", "B12": "COMPLETED",
           "PILOT-001": "COMPLETED", "PILOT-002": "COMPLETED", "PILOT-003": "COMPLETED", "PILOT-004": "COMPLETED", "VIDEOS_10": "COMPLETED", "HMA-01..12": "COMPLETED", "HMA-07R": "IN_PROGRESS", "HMA-08A": "BLOCKED", "HMA-08B": "BLOCKED", "HMA-09": "NOT_TESTED", "HMA-13": "DEFERRED"}
    new = {"schema_version": 2, "updated_at": stt.now_iso(), "current_stage": "ETAPA_3", "current_task": "HMA-07R auditoria integral y correcciones previas al piloto real", "status": "IN_PROGRESS",
           "completed_stages": ["ETAPA_1", "ETAPA_2"], "active_processes": live_processes(),
           "verified_configuration": {"admin": False, "integridad": "Medium", "metodo_arranque_cindy": "Start-Process \"C:\\Program Files\\Cindy\\Cindy.exe\" desde PowerShell estandar", "causa_raiz_elevacion": "NO demostrada (no bloqueante)",
                                       "hermes": old.get("hermes", {}), "ollama": old.get("ollama", {}), "modelo_aprobado": "governance/approved_model.json (digest completo)", "hermes_home_aprobado": "sandbox/hermes_home_test", "hermes_home_hma07": "evidencia conservada, NO ejecutar"},
           "blockers": [{"id": "HMA-08A/B", "ops": ["HMA-08A", "HMA-08B"], "causa": "NETWORK: sin aislamiento de red del SO, WARN sin exencion del titular; ademas el titular no autorizo ejecutar hma_real.py"}],
           "pending_decisions": [{"id": "D1", "decision": "aceptar (o no) el riesgo residual de red para HMA-08A (y por separado HMA-08B)", "ops": ["HMA-08A", "HMA-08B"]},
                                 {"id": "D2", "decision": "destino de hermes_home_hma07 (391 MiB): conservar / evidencia + borrar"}, {"id": "D3", "decision": "aprobar el siguiente push publico (rama review/hma07r-preflight-safety)"},
                                 {"id": "D4", "decision": "HMA-09 requiere diseno y autorizacion independientes (generador independiente)", "ops": ["HMA-09"]},
                                 {"id": "D5", "decision": "PAPER-008-v2: confirmar alcance de revalidacion con costes OANDA", "proyecto": "papers"}, {"id": "D6", "decision": "hipotesis liquidacion del yen USDJPY: pre-registrar o no (no se ha hecho)", "proyecto": "papers"}],
           "next_authorized_action": "completar HMA-07R (auditoria, correcciones, pruebas locales); NO ejecutar hma_real.py ni Hermes con modelo real", "last_verified_checkpoint": "reports/06_CHECKPOINT_REANUDACION.md",
           "references": {"incidente": "multiagent_research/INCIDENTE_HMA07.md", "auditoria": "multiagent_research/HMA_07R_AUDITORIA_INTEGRAL.md", "etapa2": "multiagent_research/AUDITORIA_ETAPA_2.md", "historial": "reports/HISTORY.jsonl", "manifiesto": "audit/REPOSITORY_MANIFEST.json"},
           "operations": ops,
           "projects": {"hermes": {"estado": "ETAPA_3 en curso"}, "videos": {"completados": 10, "pendientes_confirmados": 0, "estrenos_programados_sin_publicar": 2, "nota": "los 5 registros antiguos no se declaran perdidos"},
                        "papers": {"filas_no_terminales": 16, "matriz": "plans/MATRIZ_PAPERS_NO_TERMINALES_20261226.csv", "nota": "no equivale a 16 trabajos ejecutables"}}}
    return new, h
if __name__ == "__main__":
    old = json.load(open(stt.STATE, encoding="utf-8-sig"))
    if old.get("schema_version") == 2: print("ya migrado"); sys.exit(0)
    new, hist = build(old); errs = stt.validate(new); print("coherencia del estado nuevo:", errs or "OK"); print("eventos de historial:", len(hist))
    if "--apply" in sys.argv and not errs:
        bk = os.path.join(hp.LOCAL, "backup_private", f"CURRENT_STATE_v1_{time.strftime('%Y%m%d_%H%M%S')}.json"); os.makedirs(os.path.dirname(bk), exist_ok=True)
        open(bk, "wb").write(open(stt.STATE, "rb").read()); print("respaldo privado:", bk, stt.sha256_file(bk)[:16])
        stt.atomic_write(stt.HISTORY, "\n".join(json.dumps(x, ensure_ascii=False) for x in hist) + "\n"); stt.atomic_write(stt.STATE, new); print("migrado; relectura:", stt.validate(json.load(open(stt.STATE, encoding="utf-8"))) or "OK")
