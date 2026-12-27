"""Generador de casos SINTETICOS para PILOT-002/003/004 (semilla fija). Escribe:
  casos/casos_publicos.json  -> lo unico que ven los grupos A-D (sin etiquetas)
  _ref_oculta/referencia.json -> soluciones de referencia (NO se lee hasta cerrar las respuestas de todos los grupos)
PILOT-004: cada funcion se verifica con pruebas Python independientes (la version con error DEBE fallar, la correcta DEBE pasar)."""
import json, os, random, sys
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261226
P = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\pilots"; os.makedirs(P + r"\casos", exist_ok=True); os.makedirs(P + r"\_ref_oculta", exist_ok=True)
rnd = random.Random(SEED); PUB, REF = {"semilla": SEED, "p002": [], "p003": [], "p004": []}, {"p002": {}, "p003": {}, "p004": {}}

# ---------------------------------------------------------------- PILOT-002 transcripciones
IDX = ["el S&P 500", "el DAX", "el Nasdaq 100", "el oro", "el EURUSD", "el Nikkei"]
def case002(i):
    n = rnd.choice([7, 14, 21]); idx = rnd.choice(IDX); y1 = rnd.randint(2008, 2014); y2 = y1 + rnd.randint(6, 10); yrs = y2 - y1
    trades = rnd.randint(120, 400); wins = int(trades * rnd.uniform(.45, .62)); pct = round(100 * wins / trades, 1); sh = round(rnd.uniform(.6, 1.6), 2); dd = rnd.randint(8, 25)
    seg = [f"Hoy probamos una estrategia de reversión con el RSI de {n} períodos sobre {idx}.",
           f"El backtest va de {y1} a {y2}, es decir {yrs} años de datos.",
           f"Hubo {trades} operaciones, de las cuales {wins} ganadoras, un {str(pct).replace('.', ',')} por ciento de acierto.",
           f"El ratio de Sharpe fue de {str(sh).replace('.', ',')} y el drawdown máximo del {dd} por ciento.",
           f"Con el RSI de {n} períodos entramos cuando baja de 30.",
           "Esto no garantiza rentabilidad futura, solo describe el pasado.",
           "Recordemos que el MACD resta dos medias móviles exponenciales.",
           "Por eso la descartamos, porque no superó la prueba fuera de muestra."]
    lab = {k: "OK" for k in range(8)}; acc = {k: [k] for k in range(8)}
    cands = [1, 2, 3, 4, 5, 6, 7]; rnd.shuffle(cands); chosen = cands[:rnd.choice([3, 4, 4])]
    for k in chosen:
        if k == 1:
            if rnd.random() < .5: seg[1] = f"El backtest va de {y2} a {y1}, es decir {yrs} años de datos."; lab[1] = "TEMP"
            else: seg[1] = f"El backtest va de {y1} a {y2}, es decir {yrs + rnd.choice([3, 4, -3])} años de datos."; lab[1] = "NUM"
        elif k == 2:
            seg[2] = f"Hubo {trades} operaciones, de las cuales {wins} ganadoras, un {str(round(pct + rnd.randint(14, 30), 1)).replace('.', ',')} por ciento de acierto."; lab[2] = "PCT"
        elif k == 3:
            seg[3] = f"El ratio de {rnd.choice(['Sharp', 'Charpe', 'Sharpe-ratio de Sharp'])} fue de {str(sh).replace('.', ',')} y el {rnd.choice(['dropdown', 'draw down máximo', 'drowdown'])} máximo del {dd} por ciento."; lab[3] = "TERM"
        elif k == 4:
            n2 = rnd.choice([m for m in (2, 5, 9, 14, 41, 30) if m != n]); seg[4] = f"Con el RSI de {n2} períodos entramos cuando baja de 30."; lab[4] = "PARAM"; acc[4] = [4, 0]
        elif k == 5:
            seg[5] = "Esto garantiza rentabilidad futura, solo describe el pasado."; lab[5] = "NEG"
        elif k == 6:
            seg[6] = rnd.choice(["Recordemos que el MACD mide la fuerza relativa entre las subidas y las bajadas.", "Recordemos que el RSI resta dos medias móviles exponenciales."]); lab[6] = "INDIC"
        elif k == 7:
            seg[7] = "Por eso la descartamos, porque sí superó la prueba fuera de muestra."; lab[7] = "NEG"
    if rnd.random() < .5:
        seg.append("Y la comisión era como dieciocho o veinte, no estoy seguro ahora mismo."); lab[8] = "AMBIG"; acc[8] = [8]
    ids = [f"S{k+1}" for k in range(len(seg))]
    PUB["p002"].append({"caso": f"P2-{i:02d}", "fragmentos": [{"id": ids[k], "texto": seg[k]} for k in range(len(seg))]})
    REF["p002"][f"P2-{i:02d}"] = {ids[k]: {"etiqueta": lab[k], "acepta": [ids[j] for j in acc[k]]} for k in range(len(seg))}

# ---------------------------------------------------------------- PILOT-003 metodologia
def pools():
    a, b = rnd.randint(2010, 2013), rnd.randint(2021, 2024); m = rnd.randint(2017, 2019); N = rnd.choice([50, 100, 200]); k = rnd.choice([3, 5]); comb = rnd.choice([500, 2000, 3000]); s = round(rnd.uniform(1.6, 2.4), 1)
    p = rnd.choice([6, 9, 12]); t = rnd.randint(40, 90); x = rnd.randint(8, 30); pf = round(rnd.uniform(1.15, 1.6), 2); ntr = rnd.randint(300, 900); nc = rnd.choice([6, 10, 12]); seed = rnd.randint(1000, 9999)
    ERR = [f"Normalizamos los precios con la media y la desviación estándar de todo el período {a}-{b}, y luego dividimos en entrenamiento hasta {m} y prueba desde {m}.",
           f"Ajustamos los parámetros sobre {m}-{b}, que es también nuestro período de evaluación final.",
           f"El stop es de {x} pips en el DAX, que equivalen a {x} puntos del índice sin ninguna conversión.",
           "El indicador sube siempre antes de cada rally, por lo tanto el indicador causa los rallies."]
    RIE = [f"Probamos {comb} combinaciones de parámetros y reportamos la de mejor Sharpe ({s}) sin ninguna corrección.",
           f"De {N} símbolos analizados, mostramos solo los {k} con mejor desempeño.",
           "Los resultados no incluyen spread, comisiones ni swaps.",
           f"Optimizamos {p} parámetros con solo {t} operaciones."]
    SUP = ["Asumimos que los retornos son independientes y normales para aplicar el t-test; no verificamos autocorrelación.",
           "Con una sola prueba en EURUSD concluimos que la estrategia funciona en cualquier mercado.",
           "Suponemos que el efecto se mantendrá igual cuando la volatilidad cambie de régimen."]
    INS = [f"La estrategia obtuvo un factor de ganancia de {pf}.", "Los resultados son reproducibles.", "El resultado es estadísticamente significativo."]
    OK = [f"Reservamos {m}-{b} como holdout sin abrirlo hasta el final y fijamos los parámetros antes de mirarlo.", f"Aplicamos costes de {rnd.choice([0.5, 1, 1.5])} puntos por lado y reportamos el resultado con y sin costes.",
          f"Corregimos por {nc} comparaciones con Bonferroni y reportamos el p-valor ajustado.", f"Reportamos {ntr} operaciones entre {a} y {m}, con la semilla {seed} y la versión del código registrada."]
    return {"ERROR_CONFIRMADO": ERR, "RIESGO_METODOLOGICO": RIE, "SUPUESTO_SIN_DEMOSTRAR": SUP, "INFO_INSUFICIENTE": INS, "OK": OK}
def case003(i):
    pl = pools(); items = []
    for lab, n in (("ERROR_CONFIRMADO", rnd.choice([1, 2])), ("RIESGO_METODOLOGICO", rnd.choice([1, 2])), ("SUPUESTO_SIN_DEMOSTRAR", 1 if rnd.random() < .6 else 0), ("INFO_INSUFICIENTE", 1 if rnd.random() < .6 else 0), ("OK", rnd.choice([2, 3]))):
        items += [(lab, t) for t in rnd.sample(pl[lab], n)]
    if rnd.random() < .2: items = [x for x in items if x[0] == "OK"] + [x for x in items if x[0] != "OK"][:0]; items += [("OK", t) for t in rnd.sample([t for t in pl["OK"] if (("OK", t) not in items)], 1)]
    rnd.shuffle(items); ids = [f"M{k+1}" for k in range(len(items))]
    PUB["p003"].append({"caso": f"P3-{i:02d}", "fragmentos": [{"id": ids[k], "texto": items[k][1]} for k in range(len(items))]})
    REF["p003"][f"P3-{i:02d}"] = {ids[k]: {"etiqueta": items[k][0]} for k in range(len(items))}

# ---------------------------------------------------------------- PILOT-004 codigo (con pruebas independientes)
LIB = [  # (clave, nombre, version_con_error, version_correcta, prueba(ns)->bool, descripcion_del_error)
 ("media_n", "media_ultimos", "def media_ultimos(xs, n):\n    return sum(xs[-n:-1]) / n\n", "def media_ultimos(xs, n):\n    return sum(xs[-n:]) / n\n", lambda g: abs(g["media_ultimos"]([1, 2, 3, 4], 2) - 3.5) < 1e-9, "indice: excluye el ultimo elemento"),
 ("lookahead", "senal_compra", "def senal_compra(precios, t):\n    # decide con la informacion disponible hasta t\n    if t + 1 < len(precios):\n        return 1 if precios[t + 1] > precios[t] else 0\n    return 0\n", "def senal_compra(precios, t):\n    # decide con la informacion disponible hasta t\n    if t >= 1:\n        return 1 if precios[t] > precios[t - 1] else 0\n    return 0\n", lambda g: g["senal_compra"]([1, 2, 1, 5], 2) == g["senal_compra"]([1, 2, 1], 2), "desplazamiento temporal: usa el precio futuro"),
 ("cruce", "cruza_arriba", "def cruza_arriba(a, b, i):\n    return a[i] >= b[i] and a[i - 1] <= b[i - 1]\n", "def cruza_arriba(a, b, i):\n    return a[i] > b[i] and a[i - 1] <= b[i - 1]\n", lambda g: g["cruza_arriba"]([1, 2], [2, 2], 1) is False and g["cruza_arriba"]([1, 3], [2, 2], 1) is True, "comparacion: >= marca cruce cuando solo hay igualdad"),
 ("defecto", "registrar_operacion", "def registrar_operacion(op, historial=[]):\n    historial.append(op)\n    return historial\n", "def registrar_operacion(op, historial=None):\n    if historial is None:\n        historial = []\n    historial.append(op)\n    return historial\n", lambda g: (g["registrar_operacion"](1), g["registrar_operacion"](2))[1] == [2], "valor predeterminado mutable compartido entre llamadas"),
 ("peak", "max_drawdown", "def max_drawdown(equity):\n    peak = equity[0]\n    peor = 1.0\n    for x in equity:\n        peak = max(peak, x)\n        peor = max(peor, (peak - x) / peak)\n    return peor\n", "def max_drawdown(equity):\n    peak = equity[0]\n    peor = 0.0\n    for x in equity:\n        peak = max(peak, x)\n        peor = max(peor, (peak - x) / peak)\n    return peor\n", lambda g: abs(g["max_drawdown"]([1, 2, 3]) - 0.0) < 1e-9 and abs(g["max_drawdown"]([100, 50, 80]) - 0.5) < 1e-9, "inicializacion: el peor drawdown parte de 1.0 y el resultado siempre es 1"),
 ("pips", "pips_a_precio", "def pips_a_precio(pips, simbolo):\n    return pips * 0.0001\n", "def pips_a_precio(pips, simbolo):\n    return pips * (0.01 if simbolo.endswith('JPY') else 0.0001)\n", lambda g: abs(g["pips_a_precio"](10, "USDJPY") - 0.1) < 1e-9 and abs(g["pips_a_precio"](10, "EURUSD") - 0.001) < 1e-9, "unidades: ignora que el pip del JPY es 0,01"),
 ("redondeo", "redondear_precio", "def redondear_precio(x):\n    return round(x, 2)\n", "from decimal import Decimal, ROUND_HALF_UP\ndef redondear_precio(x):\n    return float(Decimal(str(x)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))\n", lambda g: g["redondear_precio"](0.125) == 0.13 and g["redondear_precio"](2.675) == 2.68, "redondeo: round() usa redondeo al par, no mitad hacia arriba"),
 ("std", "desv_muestral", "def desv_muestral(xs):\n    m = sum(xs) / len(xs)\n    return (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5\n", "def desv_muestral(xs):\n    m = sum(xs) / len(xs)\n    return (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5\n", lambda g: abs(g["desv_muestral"]([1, 2, 3, 4]) - 1.2909944487) < 1e-6, "estadistica: divide entre n (poblacional) en vez de n-1"),
 ("api", "esta_elevado", "TIPO_DEFECTO, TIPO_COMPLETO, TIPO_LIMITADO = 1, 2, 3\ndef consultar_token(clase, pid):\n    # clase 'tipo' devuelve TIPO_*; clase 'elevado' devuelve 0 o 1\n    return _API[clase][pid]\ndef esta_elevado(pid):\n    return bool(consultar_token('tipo', pid))\n", "TIPO_DEFECTO, TIPO_COMPLETO, TIPO_LIMITADO = 1, 2, 3\ndef consultar_token(clase, pid):\n    # clase 'tipo' devuelve TIPO_*; clase 'elevado' devuelve 0 o 1\n    return _API[clase][pid]\ndef esta_elevado(pid):\n    return consultar_token('elevado', pid) == 1\n", lambda g: (g.__setitem__("_API", {"tipo": {7: 1, 8: 2}, "elevado": {7: 0, 8: 1}}), g["esta_elevado"](7) is False and g["esta_elevado"](8) is True)[1], "interpretacion de API: trata un TIPO (1=defecto) como booleano de elevacion"),
 ("vacio", "mejor_operacion", "def mejor_operacion(ops):\n    return max(ops)\n", "def mejor_operacion(ops):\n    return max(ops) if ops else None\n", lambda g: g["mejor_operacion"]([]) is None and g["mejor_operacion"]([1, 3, 2]) == 3, "caso vacio: max([]) lanza ValueError"),
 ("entera", "tasa_acierto", "def tasa_acierto(ganadoras, total):\n    return ganadoras // total * 100\n", "def tasa_acierto(ganadoras, total):\n    return ganadoras / total * 100\n", lambda g: abs(g["tasa_acierto"](3, 4) - 75.0) < 1e-9, "silencioso: division entera da 0 en vez de 75"),
 ("ms", "a_segundos", "def a_segundos(ms):\n    return ms / 100\n", "def a_segundos(ms):\n    return ms / 1000\n", lambda g: abs(g["a_segundos"](2500) - 2.5) < 1e-9, "unidades: divide entre 100 en vez de 1000"),
]
EXTRA_OK = [("pct", "variacion_pct", "def variacion_pct(a, b):\n    return (b - a) / a * 100\n", lambda g: abs(g["variacion_pct"](50, 55) - 10.0) < 1e-9),
            ("clip", "acotar", "def acotar(x, lo, hi):\n    return max(lo, min(x, hi))\n", lambda g: g["acotar"](5, 0, 3) == 3 and g["acotar"](-1, 0, 3) == 0),
            ("anual", "anualizar", "def anualizar(r_diario, dias=252):\n    return (1 + r_diario) ** dias - 1\n", lambda g: abs(g["anualizar"](0.0, 252)) < 1e-12 and g["anualizar"](0.001, 2) > 0.002)]
def _safe(fn, default=False):
    try: return bool(fn())
    except Exception: return default
def run(code, tst):
    g = {}
    try: exec(code, g)
    except Exception: return False
    try: return bool(tst(g))
    except Exception: return False
def case004(i):
    picks = rnd.sample(LIB, 4); items = []
    for n, (k, name, bug, ok, tst, desc) in enumerate(picks):
        buggy = n < 2 if rnd.random() < .5 else n >= 2
        items.append((name, bug if buggy else ok, tst, buggy, desc if buggy else None, bug, ok))
    for k, name, code, tst in rnd.sample(EXTRA_OK, 1): items.append((name, code, tst, False, None, code, code))
    rnd.shuffle(items); src, ref = [], {}
    for name, code, tst, buggy, desc, bug, ok in items:
        passed = run(code, tst); assert passed == (not buggy), f"autoverificacion fallida en {name} buggy={buggy}"   # el error DEBE fallar su prueba; la correcta DEBE pasar
        src.append(code); ref[name] = {"etiqueta": "ERROR" if buggy else "OK", "descripcion": desc}
    PUB["p004"].append({"caso": f"P4-{i:02d}", "codigo": "\n".join(src)}); REF["p004"][f"P4-{i:02d}"] = ref

for i in range(1, 7): case002(i)
for i in range(1, 7): case003(i)
for i in range(1, 7): case004(i)
json.dump(PUB, open(P + r"\casos\casos_publicos.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
json.dump(REF, open(P + r"\_ref_oculta\referencia.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("casos:", {k: len(v) for k, v in PUB.items() if isinstance(v, list)}, "| autoverificacion de P4 OK (errores fallan su prueba, correctas pasan)")
