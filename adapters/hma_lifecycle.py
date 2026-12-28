"""Ciclo de vida del proxy temporal, separado del lanzador para poder probarlo SIN modelo real (HMA-07R2, F06). Solo biblioteca estandar.
finish_proxy(): cierre ORDENADO normal (archivo de cierre -> el proxy rechaza peticiones nuevas, espera a las activas, estado=cerrado y termina). Solo si no cierra a tiempo se finaliza el PROCESO PROPIO (Popen) y se registra como cierre forzado."""
import json, os, time
def stage_b_expected(mode, run_id, ollama_port, proxy_port): return {"fase": mode, "run_id": run_id, "ollama_port": ollama_port, "proxy_port": proxy_port}
def read_state(path, retries=8, wait=0.05):
    """Lee el estado del proxy tolerando el instante en que se reemplaza (PermissionError/lectura parcial TRANSITORIOS en Windows). Si tras los reintentos sigue ilegible devuelve {} (el llamador lo trata como ilegible = detener)."""
    for i in range(retries):
        try: return json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError):
            if i + 1 < retries: time.sleep(wait)
    return {}
def finish_proxy(proc, close_file, state_path, timeout_s=15.0, poll_s=0.2):
    """Devuelve {cerrado_ordenado, forzado, estado_final, causa}. `proc` es el Popen que CREO el lanzador (nunca un PID ajeno)."""
    res = {"cerrado_ordenado": False, "forzado": False, "estado_final": None, "causa": ""}
    if proc is None: res["causa"] = "sin_proceso"; return res
    if proc.poll() is None:
        try: open(close_file, "w").write("cerrar")
        except OSError as e: res["causa"] = "no_se_pudo_escribir_el_archivo_de_cierre:" + type(e).__name__
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout_s and proc.poll() is None: time.sleep(poll_s)
    st = read_state(state_path); res["estado_final"] = st.get("estado")
    if proc.poll() is None:
        res["forzado"] = True; res["causa"] = res["causa"] or "no_cerro_a_tiempo"
        try: proc.terminate(); proc.wait(8)
        except Exception:
            try: proc.kill()
            except Exception: pass
    else: res["cerrado_ordenado"] = (st.get("estado") == "cerrado")
    if not res["cerrado_ordenado"] and not res["causa"]: res["causa"] = f"estado_final_{res['estado_final']!r}"
    return res
