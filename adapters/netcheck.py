"""Observacion PASIVA del estado de red (solo lectura; no desconecta, no cambia rutas, no envia paquetes, sin administrador).
Evidencia efectiva (no declarativa): si la tabla de rutas ACTIVAS no tiene ruta por defecto (IPv4 0.0.0.0/0 ni IPv6 ::/0), el equipo no puede alcanzar Internet; la LAN/loopback si.
LIMITES (documentados): es una OBSERVACION de un instante, NO una prevencion; un adaptador que reconecte despues la invalida (por eso se re-comprueba en la etapa B y tras la ejecucion).
No impide trafico hacia la red local. Una exencion o una declaracion del usuario NO sustituye a esta observacion. Solo biblioteca estandar."""
import re, subprocess
V4_DEF = re.compile(r"^\s*0\.0\.0\.0\s+0\.0\.0\.0\s+.+?\s+\d+\.\d+\.\d+\.\d+\s+\d+\s*$")
V6_DEF = re.compile(r"^\s*\d+\s+\d+\s+::/0\s+\S.*$")
V4_ANY = re.compile(r"^\s*\d+\.\d+\.\d+\.\d+\s+\d+\.\d+\.\d+\.\d+\s+.+?\s+\d+\.\d+\.\d+\.\d+\s+\d+\s*$")
V6_ANY = re.compile(r"^\s*\d+\s+\d+\s+\S+/\d+\s+\S.*$")
def _active_part(text):
    out = []
    for l in text.splitlines():
        if re.search(r"persist", l, re.I): break          # las rutas persistentes NO activas no cuentan (secciones Persistent Routes / Rutas persistentes)
        out.append(l)
    return out
def parse_routes(text, family):
    """Devuelve (n_rutas_por_defecto, n_filas_de_rutas_validas). Si n_filas es 0 el analisis NO es valido (formato desconocido)."""
    d, a = (V4_DEF, V4_ANY) if family == 4 else (V6_DEF, V6_ANY); defaults = rows = 0
    for l in _active_part(text):
        if a.match(l): rows += 1
        if d.match(l): defaults += 1
    return defaults, rows
def classify(v4_text, v6_text):
    """Estado: PASS (sin ruta por defecto, analisis valido) | WARN (hay ruta por defecto: Internet posible) | BLOCKED (no se pudo observar)."""
    d4, r4 = parse_routes(v4_text or "", 4); d6, r6 = parse_routes(v6_text or "", 6)
    if r4 == 0: return {"estado": "BLOCKED", "defecto_v4": d4, "defecto_v6": d6, "filas_v4": r4, "filas_v6": r6, "detalle": "no se pudo analizar la tabla de rutas IPv4 (formato desconocido): sin evidencia"}
    if d4 or d6: return {"estado": "WARN", "defecto_v4": d4, "defecto_v6": d6, "filas_v4": r4, "filas_v6": r6, "detalle": f"hay ruta por defecto activa (IPv4 {d4}, IPv6 {d6}): la conectividad externa es posible"}
    if r6 == 0: return {"estado": "PASS", "defecto_v4": 0, "defecto_v6": 0, "filas_v4": r4, "filas_v6": r6, "detalle": f"sin ruta por defecto IPv4 ({r4} rutas activas); IPv6 sin rutas activas (pila IPv6 ausente o desactivada)"}
    return {"estado": "PASS", "defecto_v4": 0, "defecto_v6": 0, "filas_v4": r4, "filas_v6": r6, "detalle": f"sin ruta por defecto IPv4 ({r4} rutas) ni IPv6 ({r6} rutas): sin salida a Internet (la LAN puede seguir accesible)"}
def _route(fam):
    try:
        r = subprocess.run(["route", "print", "-4" if fam == 4 else "-6"], capture_output=True, text=True, encoding="mbcs", errors="replace", timeout=20)
        return r.stdout if r.returncode == 0 else ""
    except Exception: return ""
def observe(runner=None):
    """Observa el estado real (o usa `runner(family)->texto` en pruebas con datos sinteticos)."""
    f = runner or _route; return classify(f(4), f(6))
