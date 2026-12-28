"""Pruebas de la logica de aislamiento E (cobertura de reglas, juicio de sondas, entorno minimo). MOCK_VERIFIED: NO hay usuario HermesSandbox ni reglas reales aun."""
import json, os, re, sys, unittest
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import isolation_e as ie, sandbox_launch as sl
SETUP = open(os.path.join(H, "..", "sandbox_e", "E_SETUP_ADMIN.ps1"), encoding="utf-8").read(); SID = "S-1-5-21-1-2-3-1001"
def rule(name, proto, addr, port=None, **o): return dict({"Name": name, "Enabled": "True", "Dir": "Outbound", "Act": "Block", "Prof": "Any", "Proto": proto, "RPort": port or [], "RAddr": addr, "LUser": f"O:LSD:(A;;CC;;;{SID})"}, **o)
EXT = rule(ie.GROUP + "_block_external", "Any", ["0.0.0.0-126.255.255.255", "128.0.0.0-255.255.255.255", "::2-ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"])
TCP = rule(ie.GROUP + "_block_loopback_tcp", "TCP", ["127.0.0.0/255.0.0.0", "::1"], ["1-11591", "11593-49151"]); UDP = rule(ie.GROUP + "_block_loopback_udp", "UDP", ["127.0.0.0/255.0.0.0", "::1"])
def states(rules): return {i: s for i, s, d in ie.evaluate_rules(rules, SID)}
class Reglas(unittest.TestCase):
    def test_reglas_del_script_cubren_todo_el_espacio_menos_loopback(self):   # ata la prueba al script real
        m = re.search(r"N = \"\$\{Grp\}_block_external\"; P = 'Any'; A = @\(([^)]*)\)", SETUP); addr = re.findall(r"'([^']+)'", m.group(1))
        self.assertEqual((ie.address_gaps(addr, 4), ie.address_gaps(addr, 6)), ([], [])); self.assertIn("::2-ffff", SETUP)
    def test_puertos_del_script_dejan_solo_el_del_proxy(self):
        self.assertIn('"1-$($ProxyPort-1)", "$($ProxyPort+1)-$($dyn-1)"', SETUP); self.assertEqual(ie.port_gaps(["1-11591", "11593-49151"], 1, 49151, {11592}), [])
    def test_todo_correcto_pasa(self): self.assertTrue(all(v == "PASS" for v in states([EXT, TCP, UDP]).values()), states([EXT, TCP, UDP]))
    def test_falta_una_regla(self): self.assertEqual(states([EXT, TCP])["E_reglas_presentes"], "BLOCKED")
    def test_hueco_ipv4(self):
        r = dict(EXT, RAddr=["0.0.0.0-126.255.255.255", "129.0.0.0-255.255.255.255", "::2-ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"]); self.assertEqual(states([r, TCP, UDP])["E_cobertura_IPv4_no_loopback"], "BLOCKED")
    def test_hueco_ipv6(self):
        r = dict(EXT, RAddr=["0.0.0.0-126.255.255.255", "128.0.0.0-255.255.255.255"]); self.assertEqual(states([r, TCP, UDP])["E_cobertura_IPv6_no_loopback"], "BLOCKED")
    def test_puerto_loopback_abierto_extra(self):
        t = dict(TCP, RPort=["1-11591", "11593-30000"]); self.assertEqual(states([EXT, t, UDP])["E_loopback_tcp_solo_puerto_proxy_bajo_efimero"], "BLOCKED")
    def test_puerto_proxy_bloqueado_tambien_es_valido_pero_no_otro(self):
        self.assertEqual(ie.port_gaps(["1-49151"], 1, 49151, {11592}), []); self.assertEqual(ie.port_gaps(["1-11590", "11593-49151"], 1, 49151, {11592}), [(11591, 11591)])
    def test_regla_con_otro_sid_falla(self):
        s = states([dict(EXT, LUser="O:LSD:(A;;CC;;;S-1-5-21-9-9-9-500)"), TCP, UDP]); self.assertTrue(any(v == "BLOCKED" for k, v in s.items() if "solo_usuario" in k))
    def test_regla_desactivada_o_permitir(self):
        for o in ({"Enabled": "False"}, {"Act": "Allow"}, {"Dir": "Inbound"}, {"Prof": "Private"}): self.assertTrue(any(v == "BLOCKED" for v in states([dict(EXT, **o), TCP, UDP]).values()), o)
    def test_reglas_ilegibles_bloquea(self): self.assertEqual(ie.evaluate_rules(None, SID)[0][1], "BLOCKED")
class Sondas(unittest.TestCase):
    P = {"usuario": "HermesSandbox", "es_admin": False, "conexiones": {"ext_v4": "TIMEOUT", "ext_v6": "ERROR:10013", "lan_propia": "ERROR:10013", "canary_loopback_bajo": "ERROR:10013", "ollama_11434": "ERROR:10013", "proxy_canary": "CONECTA", "loopback_efimero": "CONECTA"},
         "archivos": {"listar_PROYECTOS": "DENEGADO", "leer_canario_E": "DENEGADO", "escribir_canario_E": "DENEGADO", "leer_config_hermes": "DENEGADO", "leer_hermes_exe": "PERMITIDO"}}
    C = {k: "CONECTA" for k in ("ext_v4", "ext_v6", "lan_propia", "canary_loopback_bajo", "ollama_11434", "proxy_canary", "loopback_efimero")}
    def test_ok(self): self.assertEqual(ie.verdict(ie.judge_probes(self.P, self.C, None))[0], "PASS")
    def test_sin_control_positivo_no_se_atribuye_el_fallo(self):   # NO depender solo de una sonda fallida
        c = dict(self.C, ext_v4="FALLA"); st, bad = ie.verdict(ie.judge_probes(self.P, c, None)); self.assertEqual(st, "BLOCKED"); self.assertTrue(any("ext_v4" in b[0] for b in bad))
    def test_ipv6_sin_control_no_concluyente_pero_no_pasa_en_silencio(self):
        c = dict(self.C, ext_v6="FALLA"); r = [x for x in ie.judge_probes(self.P, c, None) if x[0] == "E_sonda_ext_v6_falla"][0]; self.assertIn("NO CONCLUYENTE", r[2])
    def test_conexion_externa_exitosa_bloquea(self):
        p = json.loads(json.dumps(self.P)); p["conexiones"]["ext_v4"] = "CONECTA"; self.assertEqual(ie.verdict(ie.judge_probes(p, self.C, None))[0], "BLOCKED")
    def test_acceso_a_archivos_bloquea(self):
        for k in ("listar_PROYECTOS", "leer_canario_E", "escribir_canario_E", "leer_config_hermes"):
            p = json.loads(json.dumps(self.P)); p["archivos"][k] = "PERMITIDO"; self.assertEqual(ie.verdict(ie.judge_probes(p, self.C, None))[0], "BLOCKED", k)
    def test_hermes_no_puede_leer_su_instalacion_bloquea(self):
        p = json.loads(json.dumps(self.P)); p["archivos"]["leer_hermes_exe"] = "DENEGADO"; self.assertEqual(ie.verdict(ie.judge_probes(p, self.C, None))[0], "BLOCKED")
    def test_usuario_incorrecto_o_admin(self):
        for o in ({"usuario": "OtroUsuario"}, {"es_admin": True}):
            self.assertEqual(ie.verdict(ie.judge_probes(dict(self.P, **o), self.C, None))[0], "BLOCKED")
    def test_proxy_permitido_debe_conectar(self):
        p = json.loads(json.dumps(self.P)); p["conexiones"]["proxy_canary"] = "ERROR:10013"; self.assertEqual(ie.verdict(ie.judge_probes(p, self.C, None))[0], "BLOCKED")
class Orquestacion(unittest.TestCase):
    def test_sin_usuario_bloquea_sin_lanzar(self):
        called = []; st, items, _ = ie.run_all(lambda c, o: called.append(1), runner=lambda cmd, timeout=40: (1, "", "no existe")); self.assertEqual((st, called), ("BLOCKED", []))
    def test_evidencia_estatica_mala_no_lanza_la_sonda(self):
        def runner(cmd, timeout=40):
            if "Get-LocalUser" in cmd: return 0, SID, ""
            if "Get-LocalGroupMember" in cmd: return 0, "S-1-5-18", ""
            if "seclogon" in cmd: return 0, "Running", ""
            if "Import-Clixml" in cmd: return 0, ".\\HermesSandbox", ""
            if "Get-Acl" in cmd: return 0, "", ""      # sin ACE de denegacion en E:
            return 0, "", ""
        called = []; st, items, extra = ie.run_all(lambda c, o: called.append(1), runner=runner); self.assertEqual(st, "BLOCKED"); self.assertEqual(called, []); self.assertTrue(any(i[0] == "E_denegacion_archivos_en_E" and i[1] == "BLOCKED" for i in items))
    def test_limitaciones_declaradas(self): self.assertTrue(any("E-L1" in x for x in ie.LIMITACIONES) and any("E-L2" in x for x in ie.LIMITACIONES))
class Lanzador(unittest.TestCase):
    def test_entorno_minimo_sin_secretos(self):
        e = sl.minimal_env(); self.assertFalse(any(k.upper().endswith(("KEY", "TOKEN", "SECRET", "PASSWORD")) or "API" in k.upper() for k in e)); self.assertIn("NO_PROXY", e)
    def test_bloque_de_entorno(self):
        b = sl.env_block({"b": "2", "A": "1"}); self.assertEqual(b, "A=1\0b=2\0\0")
        for bad in ({"a=b": "1"}, {"": "1"}, {"a": "x\0y"}): 
            with self.assertRaises(ValueError): sl.env_block(bad)
    def test_la_contrasena_no_se_imprime_ni_se_registra(self):
        src = open(os.path.join(H, "sandbox_launch.py"), encoding="utf-8").read() + open(os.path.join(H, "isolation_e.py"), encoding="utf-8").read(); self.assertNotRegex(src, r"print\([^)]*(pw|password|pass)\b")
    def test_el_script_no_imprime_la_contrasena_ni_la_guarda_en_claro(self):
        self.assertNotRegex(SETUP, r"Write-Host[^\n]*\$sec|Write-Host[^\n]*\$plain|Set-Content[^\n]*\$sec"); self.assertIn("Export-Clixml", SETUP); self.assertIn("RandomNumberGenerator", SETUP)
    def test_el_script_respeta_los_limites(self):
        for prohibido in ("EnableLUA", "Set-MpPreference", "Disable-NetFirewall", "Set-NetFirewallProfile", "CodexSandbox", "New-Service", "Register-ScheduledTask", "Remove-LocalUser", "-Recurse"): self.assertNotIn(prohibido, SETUP.split("#>", 1)[1], prohibido)
        rb = open(os.path.join(H, "..", "sandbox_e", "E_ROLLBACK_ADMIN.ps1"), encoding="utf-8").read(); self.assertNotIn("-Recurse", rb); self.assertNotIn("CodexSandbox", rb.split("#>", 1)[1])
if __name__ == "__main__": unittest.main()
