"""EXENCION de un WARN para UNA fase: la ejecuta SOLO el titular, en una consola interactiva. Un agente no debe ejecutarlo ni crear local/waivers.json por su cuenta.
Uso (PowerShell normal):  python audit\\make_waiver.py compat aislamiento_de_red_del_SO  [horas<=24]"""
import json, os, secrets, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adapters"))
import launch_authorization as la, hma_paths as hp
if not sys.stdin.isatty(): sys.exit("BLOQUEADO: requiere una consola interactiva del titular.")
fase, check = sys.argv[1], sys.argv[2]; horas = min(float(sys.argv[3]) if len(sys.argv) > 3 else 2, 24)
print(f"Va a EXIMIR el WARN '{check}' solo para la fase '{fase}' durante {horas} h. No cubre otras fases ni BLOCKED/ERROR.\nEscriba exactamente:\n  {la.WAIVER_PHRASE}")
if input("> ").strip() != la.WAIVER_PHRASE: sys.exit("frase incorrecta: exencion NO creada")
now = time.time(); w = {"fase": fase, "checks": [check], "autorizado_por": "titular", "creado_epoch": now, "expira_epoch": now + horas * 3600, "nonce": secrets.token_hex(16), "frase": la.WAIVER_PHRASE}
w["sello"] = la.waiver_digest(w); path = os.path.join(hp.LOCAL, "waivers.json"); os.makedirs(hp.LOCAL, exist_ok=True)
cur = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"waivers": []}; cur["waivers"].append(w); json.dump(cur, open(path, "w", encoding="utf-8"), indent=1); print("exencion creada; caduca", time.strftime("%Y-%m-%d %H:%M", time.localtime(w["expira_epoch"])))
