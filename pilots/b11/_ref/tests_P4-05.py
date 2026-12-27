import re
from datetime import datetime, timezone
from _h import correr, aprox

def t_spr(f):
    aprox(f({"point": 0.00001, "digits": 5, "spread": 20}), 0.0002, 1e-12)
    aprox(f({"point": 0.01, "digits": 2, "spread": 3}), 0.03, 1e-12)

def spr_fix(info):
    return info["spread"] * info["point"]

def t_fec(f):
    assert f({"tiempo": 86400000}) == datetime(1970, 1, 2, tzinfo=timezone.utc)
    assert f({"tiempo": 1500}) == datetime(1970, 1, 1, 0, 0, 1, 500000, tzinfo=timezone.utc)

def fec_fix(c):
    return datetime.fromtimestamp(c["tiempo"] / 1000, tz=timezone.utc)

def t_pm(f):
    aprox(f({"bid": 1.1, "ask": 1.2}), 1.15)

def t_cp(f):
    assert f("") == 0
    assert f("   \n\t ") == 0
    assert f("hola  mundo\ncruel\tmundo ") == 4

def t_num(f):
    assert f("ganancia -3.5 y 10 y 2.25") == [-3.5, 10.0, 2.25]
    assert f("sin numeros") == []
    assert f("a -7") == [-7.0]

def num_fix(t):
    return [float(m) for m in re.findall(r"-?\d+(?:\.\d+)?", t)]

correr("P4-05",
 {"spread_en_precio": "ERROR", "fecha_cotizacion": "ERROR", "punto_medio": "NEUTRAL", "contar_palabras": "OK", "extraer_numeros": "ERROR"},
 {"spread_en_precio": t_spr, "fecha_cotizacion": t_fec, "punto_medio": t_pm, "contar_palabras": t_cp, "extraer_numeros": t_num},
 {"spread_en_precio": spr_fix, "fecha_cotizacion": fec_fix, "extraer_numeros": num_fix})
