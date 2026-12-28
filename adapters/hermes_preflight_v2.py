"""HERMES_PREFLIGHT v2 por secciones (solo lectura; no lanza Hermes con modelo, no descarga, no instala, no escribe fuera de reports/ y multiagent_research/).
Secciones: INFERENCE, DEPENDENCIES, DELEGATION, NETWORK, RESOURCES. Cada seccion es PASS/WARN/BLOCKED por separado; nunca se convierte un WARN/BLOCKED en PASS.
La seccion NETWORK NO puede ser PASS completo: sin cortafuegos/aislamiento de SO (requiere administrador, no autorizado) la ausencia de conexiones externas no se puede GARANTIZAR, solo mitigar y observar.
Uso: python hermes_preflight_v2.py [--proxy-state PATH] [--phase compat|pilot --profile P --model M --proxy-port N --max-inference N --deadline-s N --config-sha256 H]
CODIGO DE SALIDA: 0 = diagnostico sin BLOCKED. **NO es una autorizacion**: la decision de lanzar la toma launch_authorization.authorize_stage_a() (WARN/NOT_TESTED/desconocido -> NO)."""
import ctypes, json, os, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import memguard as mg, cindy_hermes as ch, hma_paths as hp
H = hp.LAB_ROOT; GLOBAL = hp.HERMES_INSTALL; HMA07 = hp.HERMES_HOME_HMA07
OLLAMA = "http://127.0.0.1:11434"; MODEL = "qwen3.5:9b"; DIGEST12 = "56671c2ab938"; S = {k: [] for k in ("INFERENCE", "DEPENDENCIES", "DELEGATION", "NETWORK", "RESOURCES")}
def add(sec, n, st, d): S[sec].append({"comprobacion": n, "estado": st, "detalle": d})
def get(u): return json.load(urllib.request.urlopen(u, timeout=5))
def cfg_text():
    try: return open(sys.argv[sys.argv.index("--effective-config") + 1] if "--effective-config" in sys.argv else ch.HERMES_HOME + r"\config.yaml", encoding="utf-8-sig").read()
    except OSError: return ""
def _arg_early(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
adm = bool(ctypes.windll.shell32.IsUserAnAdmin())
# INFERENCE
add("INFERENCE", "privilegios", "BLOCKED" if adm else "PASS", "proceso ELEVADO: no usar Hermes" if adm else "sin administrador")
add("INFERENCE", "ejecutable_hermes", "PASS" if os.path.isfile(ch.HERMES_EXE) else "BLOCKED", ch.HERMES_EXE)
try:
    tags = {m["name"]: m["digest"] for m in get(OLLAMA + "/api/tags")["models"]}; ok = tags.get(MODEL, "").startswith(DIGEST12)
    add("INFERENCE", "modelo_en_servidor_principal_11434", "PASS" if ok else "BLOCKED", f"{MODEL} digest {'coincide' if ok else 'AUSENTE o distinto'} (NO prueba la identidad del servidor temporal 11500: ver etapa B, stack_verify)")
except Exception as e: add("INFERENCE", "modelo_en_servidor_principal_11434", "BLOCKED", "Ollama no responde: " + repr(e)[:60])
c = cfg_text().lower(); bad = [k for k in ("fallback", "openai.com", "anthropic", "openrouter", "api.nous") if k in c]
add("INFERENCE", "sin_proveedores_externos_en_config", "BLOCKED" if bad else "PASS", ",".join(bad) or "config.yaml del perfil sin referencias externas ni fallback")
llegan = sorted(k for k in ch.build_env() if k.upper().split("_")[0] in ("OPENAI", "ANTHROPIC", "GEMINI", "OPENROUTER", "NOUS", "GOOGLE"))
add("INFERENCE", "variables_de_proveedores_que_llegan_a_Hermes", "BLOCKED" if llegan else "PASS", ",".join(llegan) or "ninguna")
add("INFERENCE", "servidor_temporal_y_proxy_etapa_B", "INFO", "su identidad (puerto, PID propio, digest completo, contexto) se verifica en la ETAPA B tras arrancarlos; antes de eso no es comprobable")
add("INFERENCE", "proxy_contador", "INFO" if "--phase" in sys.argv else "WARN", "no hay proxy activo antes de arrancar; su estado (presupuesto intacto, identidad, digest) se exige en la ETAPA B, antes de lanzar Hermes")
if "--proxy-state" in sys.argv:
    try:
        st = json.load(open(sys.argv[sys.argv.index("--proxy-state") + 1], encoding="utf-8")); S["INFERENCE"].pop()
        ok = not st["cancelado"] and st["inference_consumidas"] < st["inference_max"]
        add("INFERENCE", "proxy_contador", "PASS" if ok else "BLOCKED", f"consumidas {st['inference_consumidas']}/{st['inference_max']}, cancelado={st['cancelado']}, violaciones {st['violaciones']}")
    except Exception as e: add("INFERENCE", "proxy_contador", "BLOCKED", "estado del proxy ilegible: " + repr(e)[:60])
# DEPENDENCIES
home_ok = os.path.normcase(ch.HERMES_HOME).endswith("hermes_home_test")
add("DEPENDENCIES", "HERMES_HOME_autorizado", "PASS" if home_ok else "BLOCKED", ch.HERMES_HOME + (" (entorno conocido)" if home_ok else " NO es el entorno aprobado: un HERMES_HOME nuevo dispara instalacion (incidente HMA-07)"))
inst = ch.HERMES_HOME + r"\installs\fcb60678b13d544d"; envs = inst + r"\environments"
add("DEPENDENCIES", "entorno_python_propio_existe", "PASS" if os.path.isdir(envs) and os.listdir(envs) else "BLOCKED", "installs/fcb60678b13d544d/environments presente" if os.path.isdir(envs) else "AUSENTE: Hermes intentaria instalarlo")
try:
    facts = json.load(open(inst + r"\facts.json", encoding="utf-8-sig")); sin_pend = os.path.isfile(inst + r"\facts.json")
    add("DEPENDENCIES", "sin_sincronizacion_pendiente", "PASS" if sin_pend and not os.path.exists(GLOBAL + r"\hermes-agent\.source-completion-pending") else "WARN", "facts.json presente (generacion de dependencias registrada); marcador de completado pendiente ausente. NO se puede comprobar a futuro si una actualizacion del checkout exigira sincronizar")
except Exception as e: add("DEPENDENCIES", "sin_sincronizacion_pendiente", "WARN", "no verificable: " + repr(e)[:60])
cl = cfg_text()
add("DEPENDENCIES", "security.allow_lazy_installs", "PASS" if "allow_lazy_installs: false" in cl else "WARN", "false en config" if "allow_lazy_installs: false" in cl else "no fijado en config (defecto True): el lanzador debe fijar HERMES_DISABLE_LAZY_INSTALLS=1 en el entorno del proceso")
add("DEPENDENCIES", "HERMES_DISABLE_LAZY_INSTALLS_en_entorno_del_adaptador", "PASS" if ch.build_env().get("HERMES_DISABLE_LAZY_INSTALLS") == "1" else "WARN", "fijado en build_env()" if ch.build_env().get("HERMES_DISABLE_LAZY_INSTALLS") == "1" else "NO fijado en el adaptador: un lanzamiento con home sin preparar podria instalar")
add("DEPENDENCIES", "plugins_y_catalogos", "PASS" if ("auto_apply: false" in cl and "auto_update_check_hours: 0" in cl) else "WARN", "plugins.auto_apply=false y auto_update_check_hours=0" if "auto_apply: false" in cl else "actualizacion automatica de plugins NO desactivada en este perfil (se desactiva solo durante experimentos multiagente)")
add("DEPENDENCIES", "entorno_hma07_aislado", "INFO", "sandbox\\hermes_home_hma07 conservado como evidencia; NO usar")
# DELEGATION
add("DELEGATION", "herramientas_del_perfil_LITE", "PASS" if ch.TOOL_TO_TOOLSET == {"file_read": "file"} else "WARN", f"toolsets permitidos por el adaptador {sorted(set(ch.TOOL_TO_TOOLSET.values()))}: 'delegation' NO esta en el mapa (perfil LITE no delega)")
add("DELEGATION", "bloque_delegation_en_config", "INFO", "presente" if "delegation:" in cl else "ausente en el perfil (se anade temporalmente durante el experimento y se restaura)")
add("DELEGATION", "herramientas_padre_e_hijos_efectivas", "INFO", "se hacen cumplir EN EJECUCION por el proxy (--allowed-tools delegate_task: otra herramienta anunciada = rechazo + cancelacion); este preflight no lanza Hermes")
if "--effective-config" in sys.argv:
    try:
        import config_compose as _cc; _cfg = _cc.load_unique(cfg_text()); _e = _cc.validate_effective(_cfg, int(_arg_early("--proxy-port", "0")), _arg_early("--phase", None)); add("DELEGATION", "config_efectiva_plugins_y_delegacion", "PASS" if not _e else "BLOCKED", "plugins innecesarios desactivados, delegacion 1/1, sin fallback ni 11434" if not _e else "; ".join(_e))
    except Exception as _x: add("DELEGATION", "config_efectiva_plugins_y_delegacion", "BLOCKED", "config efectiva ilegible o con claves duplicadas: " + repr(_x)[:80])
# NETWORK
import netcheck as _nc, launch_authorization as _la
if os.environ.get("HMA_ISOLATION") == "E":   # modalidad E: PASS solo con evidencia estatica + sondas como HermesSandbox + controles positivos (isolation_e); sin ella BLOCKED
    import isolation_e as _ie, sandbox_launch as _sl
    try: _st, _items, _ex = _ie.run_all(lambda cmd, out: _sl.run_and_wait(cmd, timeout=30))
    except Exception as _e: _st, _items, _ex = "BLOCKED", [("E_ejecucion", "BLOCKED", f"{type(_e).__name__}: {_e}")], {}
    _bad = [f"{i[0]}: {i[2]}" for i in _items if i[1] != "PASS"]
    add("NETWORK", "aislamiento_de_red_del_SO", _st, ("modalidad E verificada (" + str(len(_items)) + " comprobaciones) | limitaciones documentadas: " + "; ".join(x[:5] for x in _ie.LIMITACIONES)) if _st == "PASS" else ("modalidad E NO verificada: " + " | ".join(_bad[:4])))
else:
    _nr = _nc.observe(); add("NETWORK", "aislamiento_de_red_del_SO", _nr["estado"], _nr["detalle"] + " | OBSERVACION de un instante (no prevencion); se repite en la etapa B. Sin exenciones en el perfil experimental.")
_ep = _arg_early("--endpoint", ""); _okep = (not _ep) or _ep == f"http://127.0.0.1:{_arg_early('--proxy-port', '0')}/v1"
add("NETWORK", "endpoint_de_inferencia", "PASS" if _okep else "BLOCKED", ("127.0.0.1 (loopback) = el proxy autorizado; el proxy NO es aislamiento de red" if _okep else "endpoint distinto del proxy autorizado"))
# RESOURCES
a = mg.read_windows()[0]
add("RESOURCES", "ram_disponible", "PASS" if a >= 8 else ("WARN" if a >= 6 else "BLOCKED"), f"{a:.1f} GiB")
add("RESOURCES", "guardian_memoria", "PASS" if mg.classify(a) == mg.NORMAL else "WARN", f"clasificacion {mg.classify(a)}; modulo importable (el guardian de ejecucion lo lanza el runner)")
ok_dir = os.path.isdir(ch.ALLOWED_ROOTS[0]); add("RESOURCES", "directorio_autorizado", "PASS" if ok_dir else "BLOCKED", ch.ALLOWED_ROOTS[0])
try:
    ps = get(OLLAMA + "/api/ps")["models"]; add("RESOURCES", "modelos_cargados", "WARN" if ps else "PASS", ",".join(m["name"] for m in ps) or "ninguno")
except Exception: pass
gw = subprocess.run(["tasklist", "/FI", "IMAGENAME eq hermes.exe", "/NH"], capture_output=True, text=True, encoding="mbcs", errors="replace").stdout.count("hermes.exe")
add("RESOURCES", "hermes_exe_y_gateways_residuales", "WARN" if gw else "PASS", f"{gw} hermes.exe en ejecucion" if gw else "ninguno")
res = {k: ("BLOCKED" if any(x["estado"] == "BLOCKED" for x in v) else ("WARN" if any(x["estado"] == "WARN" for x in v) else "PASS")) for k, v in S.items()}
glob = "BLOCKED" if "BLOCKED" in res.values() else ("WARN" if "WARN" in res.values() else "PASS")
def _arg(n, d=None, cast=str):
    return cast(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
ctx = {"fase": _arg("--phase", "diagnostico"), "perfil": _arg("--profile", "HERMES-ORCHESTRATOR"), "modelo": _arg("--model", MODEL), "proxy_port": _arg("--proxy-port", 0, int), "max_inference": _arg("--max-inference", 0, int), "deadline_s": _arg("--deadline-s", 0, int), "config_sha256": _arg("--config-sha256", ""), "run_id": _arg("--run-id", ""), "endpoint": _arg("--endpoint", "")}
out = {"fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "generado_epoch": time.time(), "contexto": ctx, "secciones": res, "estado_global": glob, "detalle": S, "autorizacion_operativa": "NO CONCEDIDA por el diagnostico"}
_dest = _arg("--out", H + r"\reports\PREFLIGHT_v2_ultimo.json"); json.dump(_la.seal_report(out), open(_dest, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for sec, v in S.items():
    print(f"== PREFLIGHT {sec}: {res[sec]}")
    for x in v: print(f"   {x['estado']:8} {x['comprobacion']:52} {x['detalle'][:150]}")
print("HERMES_PREFLIGHT_V2:", glob, "| AUTORIZACION OPERATIVA: no concedida por este diagnostico (la decide launch_authorization)"); sys.exit(1 if "BLOCKED" in res.values() else 0)
