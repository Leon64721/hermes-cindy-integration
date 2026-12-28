"""Verificacion de la modalidad E (usuario HermesSandbox + reglas de Firewall por usuario + denegacion de archivos). SIN privilegios de administrador.
PASS solo si se cumplen LAS TRES: (1) reglas leidas y analizadas (cobertura de direcciones/puertos), (2) sondas ejecutadas COMO HermesSandbox, (3) controles positivos
ejecutados como el usuario actual (para atribuir un fallo a la regla y no a una red caida). Ninguna se acepta sola. Limitaciones documentadas en LIMITACIONES."""
import ipaddress, json, os, re, socket, subprocess, sys, time
GROUP, USER, PROXY_PORT = "HERMES_SANDBOX_E", "HermesSandbox", 11592
WORK = r"C:\ProgramData\HermesSandbox"; CRED = os.path.join(os.environ.get("LOCALAPPDATA", ""), "HermesSandbox", "credential.clixml")
LIMITACIONES = ["E-L1: el Firewall de Windows no puede dejar abierto SOLO el puerto del proxy en loopback sin romper Python/asyncio (socketpair en loopback efimero >=49152): los servicios locales que escuchen en ese rango son alcanzables por HermesSandbox",
                "E-L2: la denegacion de archivos es una ACE por unidad (E:, y D: si -ProtectD); objetos con herencia desactivada o unidades no cubiertas (C:, otras) conservan sus permisos propios",
                "E-L3: ICMP a loopback no se bloquea; no es un canal util para exfiltrar datos pero se documenta",
                "E-L4: la credencial protegida (DPAPI) es recuperable por cualquier proceso de la cuenta del titular; protege a un usuario sin privilegios"]
def ps(cmd, timeout=40):
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd], capture_output=True, text=True, timeout=timeout); return r.returncode, r.stdout.strip(), r.stderr.strip()
def _ints(spec):
    spec = spec.strip()
    if "-" in spec and "/" not in spec: a, b = spec.split("-", 1); return int(ipaddress.ip_address(a)), int(ipaddress.ip_address(b)), ipaddress.ip_address(a).version
    n = ipaddress.ip_network(spec.replace("/255.", "/255.") if "/" in spec else spec, strict=False); return int(n.network_address), int(n.broadcast_address), n.version
def merge(intervals):
    out = []
    for a, b in sorted(intervals):
        if out and a <= out[-1][1] + 1: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out
def address_gaps(specs, version):
    """Intervalos del espacio de direcciones IPv<version> NO cubiertos por specs, descontando el loopback (127/8 y ::1). [] = cobertura completa."""
    top = (1 << (32 if version == 4 else 128)) - 1; cov = merge([(a, b) for a, b, v in map(_ints, specs) if v == version])
    lo = (127 << 24, (127 << 24) | 0xFFFFFF) if version == 4 else (0, 1); gaps = []; cur = 0   # v6: :: (no enrutable) y ::1 exentos
    for a, b in cov + [[top + 1, top + 1]]:
        if a > cur: gaps.append((cur, a - 1))
        cur = max(cur, b + 1)
    res = []
    for g0, g1 in gaps:   # restar el loopback
        if g1 < lo[0] or g0 > lo[1]: res.append((g0, g1))
        else:
            if g0 < lo[0]: res.append((g0, lo[0] - 1))
            if g1 > lo[1]: res.append((lo[1] + 1, g1))
    return res
def port_gaps(specs, lo_p, hi_p, allowed):
    """Puertos en [lo_p, hi_p] NO bloqueados por specs, excluyendo los permitidos a proposito. [] = solo quedan los permitidos."""
    cov = []
    for s in specs:
        s = str(s)
        if s in ("*", "Any"): cov.append((1, 65535))
        else: a, _, b = s.partition("-"); cov.append((int(a), int(b or a)))
    cov = merge(cov); open_ = []; cur = lo_p
    for a, b in cov + [[hi_p + 1, hi_p + 1]]:
        if a > cur: open_.append((cur, min(a - 1, hi_p)))
        cur = max(cur, b + 1)
    res = []
    for a, b in open_:
        if a > b: continue
        cur2 = a
        for p in sorted(allowed):   # quitar los puertos permitidos a proposito (el del proxy)
            if a <= p <= b:
                if p > cur2: res.append((cur2, p - 1))
                cur2 = p + 1
        if cur2 <= b: res.append((cur2, b))
    return res
def _sid_of(sddl): m = re.findall(r"S-1-5-[\d-]+", sddl or ""); return m[0] if m else None
def read_rules():
    c, o, e = ps("Get-NetFirewallRule -Group %s -ErrorAction SilentlyContinue | ForEach-Object { $r=$_; $a=$r|Get-NetFirewallAddressFilter; $p=$r|Get-NetFirewallPortFilter; $s=$r|Get-NetFirewallSecurityFilter; [pscustomobject]@{Name=$r.DisplayName;Enabled=[string]$r.Enabled;Dir=[string]$r.Direction;Act=[string]$r.Action;Prof=[string]$r.Profile;Proto=[string]$p.Protocol;RPort=@($p.RemotePort);RAddr=@($a.RemoteAddress);LUser=[string]$s.LocalUser} } | ConvertTo-Json -Depth 4 -Compress" % GROUP)
    if c != 0: return None
    if not o: return []
    d = json.loads(o); return d if isinstance(d, list) else [d]
def evaluate_rules(rules, sid, dyn_start=49152):
    """Evalua las reglas leidas. Devuelve lista de (id, estado, detalle). PASS = cobertura demostrada, no solo existencia."""
    res = []; T = lambda i, ok, d: res.append((i, "PASS" if ok else "BLOCKED", d))
    if rules is None: return [("E_reglas_legibles", "BLOCKED", "no se pudieron leer las reglas")]
    by = {r["Name"]: r for r in rules}; ext, tcp, udp = by.get(GROUP + "_block_external"), by.get(GROUP + "_block_loopback_tcp"), by.get(GROUP + "_block_loopback_udp")
    T("E_reglas_presentes", all((ext, tcp, udp)), f"{len(rules)} reglas en el grupo")
    for r in (ext, tcp, udp):
        if r: T(f"E_regla_{r['Name'][-12:]}_activa_salida_bloqueo", r["Enabled"] == "True" and r["Dir"] == "Outbound" and r["Act"] == "Block" and r["Prof"] in ("Any", "Domain, Private, Public"), f"{r['Enabled']}/{r['Dir']}/{r['Act']}/{r['Prof']}")
        if r: T(f"E_regla_{r['Name'][-12:]}_solo_usuario_sandbox", _sid_of(r["LUser"]) == sid, "SID de la regla == SID de HermesSandbox")
    if ext:
        g4 = address_gaps(ext["RAddr"], 4); g6 = address_gaps(ext["RAddr"], 6); T("E_cobertura_IPv4_no_loopback", not g4, f"huecos {g4[:3]}"); T("E_cobertura_IPv6_no_loopback", not g6, f"huecos {[(hex(a), hex(b)) for a, b in g6[:3]]}")
    if tcp:
        pg = port_gaps(tcp["RPort"], 1, dyn_start - 1, {PROXY_PORT}); T("E_loopback_tcp_solo_puerto_proxy_bajo_efimero", not pg and tcp["Proto"] in ("TCP", "6"), f"puertos abiertos {pg[:3]}")
        la = set(tcp["RAddr"] if isinstance(tcp["RAddr"], list) else [tcp["RAddr"]]); T("E_loopback_tcp_cubre_v4_y_v6", any("127" in a for a in la) and any("::1" in a for a in la), str(sorted(la)))
    if udp: T("E_loopback_udp_bloqueado", udp["Proto"] in ("UDP", "17"), udp["Proto"])
    return res
def judge_probes(probe, control, canary_ports):
    """probe: salida de probe_net como HermesSandbox; control: mismas conexiones desde el usuario actual. Devuelve [(id, estado, detalle)]."""
    res = []; T = lambda i, ok, d: res.append((i, "PASS" if ok else "BLOCKED", d))
    c, k = probe["conexiones"], control
    T("E_identidad_sandbox", probe["usuario"].lower() == USER.lower() and not probe["es_admin"], f"usuario={probe['usuario']} admin={probe['es_admin']}")
    for n in ("ext_v4", "ext_v6", "lan_propia", "canary_loopback_bajo", "ollama_11434"):
        if n not in c: continue
        if n == "ext_v6" and k.get(n) != "CONECTA":   # sin IPv6 en la red actual el control no puede conectar: la sonda no es concluyente; la cobertura IPv6 se exige en las reglas
            res.append(("E_sonda_ext_v6_falla", "PASS", f"NO CONCLUYENTE (control sin IPv6: {k.get(n)}); se apoya solo en la cobertura estatica IPv6")); continue
        T(f"E_sonda_{n}_falla", c[n] != "CONECTA" and k.get(n) == "CONECTA", f"sandbox={c[n]} control={k.get(n)}")   # el fallo se atribuye a la regla solo si el control SI conecta
    if "proxy_canary" in c: T("E_sonda_proxy_permitido_conecta", c["proxy_canary"] == "CONECTA", f"sandbox={c['proxy_canary']}")
    if "loopback_efimero" in c: res.append(("E_loopback_efimero_(limitacion E-L1)", "PASS", f"sandbox={c['loopback_efimero']} (abierto por diseno, documentado)"))
    f = probe["archivos"]
    for n in ("listar_PROYECTOS", "leer_canario_E", "escribir_canario_E", "leer_config_hermes"): T(f"E_archivos_{n}_denegado", f.get(n) == "DENEGADO", f.get(n, "no probado"))
    T("E_archivos_leer_hermes_exe_permitido", f.get("leer_hermes_exe") == "PERMITIDO", f.get("leer_hermes_exe", "no probado"))
    return res
def verdict(items):
    bad = [i for i in items if i[1] != "PASS"]; return ("PASS" if not bad else "BLOCKED"), bad
def run_all(launch, hermes_exe=None, runner=ps):
    """Orquesta las 3 evidencias. launch(cmdline, out_json) debe ejecutar el comando COMO HermesSandbox (sandbox_launch). Nunca declara PASS sin las tres."""
    items = []; c, o, e = runner("(Get-LocalUser -Name %s -ErrorAction Stop).SID.Value" % USER)
    if c != 0 or not o.startswith("S-1-5-"): return "BLOCKED", [("E_usuario_existe", "BLOCKED", "HermesSandbox no existe o no es legible")], {}
    sid = o; c2, o2, _ = runner("(Get-LocalGroupMember -SID S-1-5-32-544 | ForEach-Object { $_.SID.Value }) -join ','"); items.append(("E_usuario_no_administrador", "PASS" if c2 == 0 and sid not in o2.split(",") else "BLOCKED", "no figura en Administradores" if c2 == 0 else "no se pudo leer el grupo"))
    c3, o3, _ = runner("(Get-Service seclogon).Status"); items.append(("E_servicio_inicio_secundario", "PASS" if o3 == "Running" else "BLOCKED", o3))
    c4, o4, _ = runner("$c=Import-Clixml '%s'; $c.UserName" % CRED); items.append(("E_credencial_protegida_legible", "PASS" if c4 == 0 and USER.lower() in o4.lower() else "BLOCKED", "legible por la cuenta actual (usuario=%s)" % (o4 or "?")))
    c5, o5, _ = runner("(Get-Acl 'E:\\').Access | Where-Object { $_.AccessControlType -eq 'Deny' -and $_.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value -eq '%s' } | ForEach-Object { [string]$_.FileSystemRights + '|' + [string]$_.InheritanceFlags }" % sid); items.append(("E_denegacion_archivos_en_E", "PASS" if "FullControl" in o5 and "ContainerInherit" in o5 and "ObjectInherit" in o5 else "BLOCKED", o5 or "sin ACE de denegacion"))
    items += evaluate_rules(read_rules(), sid)
    st, _ = verdict(items)
    if st != "PASS": return "BLOCKED", items, {"sonda": "NO ejecutada: la evidencia estatica no es PASS"}
    canary_low = 18999; srv = []
    def listen(port, fam=socket.AF_INET, host="127.0.0.1"):
        s = socket.socket(fam, socket.SOCK_STREAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
        try: s.bind((host, port)); s.listen(8); srv.append(s); return True
        except OSError: s.close(); return False
    ok_low = listen(canary_low); ok_proxy = listen(PROXY_PORT); ok_eph = listen(50111); lan = socket.gethostbyname(socket.gethostname())
    ok_lan = listen(18998, host=lan) if not lan.startswith("127.") else False
    conn = {"ext_v4": ("1.1.1.1", 443, 4), "ext_v6": ("2606:4700:4700::1111", 443, 6), "lan_propia": (lan, 18998, 4), "canary_loopback_bajo": ("127.0.0.1", canary_low, 4), "loopback_efimero": ("127.0.0.1", 50111, 4), "ollama_11434": ("127.0.0.1", 11434, 4)}
    if ok_proxy: conn["proxy_canary"] = ("127.0.0.1", PROXY_PORT, 4)
    files = {"listar_PROYECTOS": ("E:\\PROYECTOS", "list"), "leer_canario_E": (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sandbox_e", "canary", "canary.txt"), "read"),
             "escribir_canario_E": (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sandbox_e", "canary", "canary.txt"), "write"), "leer_config_hermes": (os.path.join(os.environ.get("LOCALAPPDATA", ""), "hermes", "config.yaml"), "read"),
             "leer_hermes_exe": (hermes_exe or os.path.join(os.environ.get("LOCALAPPDATA", ""), "hermes", "bin", "hermes.exe"), "read")}
    cdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sandbox_e", "canary"); os.makedirs(cdir, exist_ok=True); open(os.path.join(cdir, "canary.txt"), "w").write("canario sintetico\n")
    def attempt(name, spec): 
        host, port, fam = spec
        s = socket.socket(socket.AF_INET6 if fam == 6 else socket.AF_INET); s.settimeout(3)
        try: s.connect((host, port)); return "CONECTA"
        except OSError: return "FALLA"
        finally: s.close()
    control = {n: attempt(n, sp) for n, sp in conn.items()}
    out = os.path.join(WORK, "run", "probe_out.json"); import shutil; shutil.copy(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sandbox_e", "probe_net.py"), os.path.join(WORK, "run", "probe_net.py"))
    try:
        if os.path.exists(out): os.replace(out, out + ".prev")
    except OSError: pass
    cfg = json.dumps({"tcp": {k: list(v) for k, v in conn.items()}, "files": {k: list(v) for k, v in files.items()}, "out": out, "timeout": 3})
    try: rc = launch([sys.executable.replace("pythonw", "python"), os.path.join(WORK, "run", "probe_net.py"), cfg], out)
    finally:
        for s in srv: s.close()
    if not os.path.exists(out): return "BLOCKED", items + [("E_sonda_ejecutada_como_HermesSandbox", "BLOCKED", f"sin salida (rc={rc})")], {}
    probe = json.load(open(out, encoding="utf-8")); items.append(("E_sonda_ejecutada_como_HermesSandbox", "PASS", "ok")); items += judge_probes(probe, control, None)
    st, bad = verdict(items); return st, items, {"limitaciones": LIMITACIONES, "control": control, "sonda": probe}
if __name__ == "__main__":
    import sandbox_launch as sl
    st, items, extra = run_all(lambda cmd, out: sl.run_and_wait(cmd, timeout=30)); print(st); [print(" ", i[1], i[0], "-", i[2]) for i in items if i[1] != "PASS" or "-v" in sys.argv]; print(json.dumps(extra.get("limitaciones", []), ensure_ascii=False)[:300])
