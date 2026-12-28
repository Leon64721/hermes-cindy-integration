"""Sonda que se ejecuta COMO HermesSandbox (la lanza isolation_e). Solo biblioteca estandar. Escribe un JSON; no envia datos, solo intenta conectar (SYN) y abrir archivos canarios SINTETICOS."""
import ctypes, getpass, json, os, socket, sys
cfg = json.loads(sys.argv[1]); out = {"usuario": getpass.getuser(), "es_admin": bool(ctypes.windll.shell32.IsUserAnAdmin()), "conexiones": {}, "archivos": {}}
def tcp(host, port, fam):
    s = socket.socket(fam, socket.SOCK_STREAM); s.settimeout(cfg.get("timeout", 3))
    try: s.connect((host, port)); return "CONECTA"
    except socket.timeout: return "TIMEOUT"
    except OSError as e: return f"ERROR:{getattr(e, 'winerror', e.errno)}"
    finally: s.close()
for name, (host, port, fam) in cfg["tcp"].items(): out["conexiones"][name] = tcp(host, port, socket.AF_INET6 if fam == 6 else socket.AF_INET)
def acc(path, mode):
    try:
        if mode == "list": os.listdir(path)
        elif mode == "read": open(path, "rb").read(16)
        elif mode == "write": open(path, "ab").close()
        return "PERMITIDO"
    except PermissionError: return "DENEGADO"
    except OSError as e: return f"ERROR:{getattr(e, 'winerror', e.errno)}"
for name, (path, mode) in cfg["files"].items(): out["archivos"][name] = acc(path, mode)
json.dump(out, open(cfg["out"], "w", encoding="utf-8"))
