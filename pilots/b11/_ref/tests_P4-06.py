from decimal import Decimal, ROUND_HALF_UP
from _h import correr, aprox

def t_red(f):
    assert f(2.5, 0) == 3
    assert f(0.125, 2) == 0.13
    assert f(1.23456, 3) == 1.235

def red_fix(precio, digitos):
    q = Decimal(1).scaleb(-digitos)
    return float(Decimal(str(precio)).quantize(q, rounding=ROUND_HALF_UP))

def t_fil(f):
    r = [{"fecha": d} for d in ("2024-01-01", "2024-01-05", "2024-01-10", "2024-01-11")]
    assert f(r, "2024-01-05", "2024-01-10") == [r[1], r[2]]
    assert f([], "2024-01-01", "2024-01-02") == []

def fil_fix(registros, desde, hasta):
    return [r for r in registros if desde <= r["fecha"] <= hasta]

def t_log(f):
    assert f("INFO | 2024-01-01 10:00 | orden | ok ") == ("INFO", "2024-01-01 10:00", "orden | ok")
    assert f("WARN|t|m") == ("WARN", "t", "m")

def t_pnl(f):
    assert f([]) == {"total": 0.0, "mejor": None, "peor": None, "n": 0}
    assert f([10.0, -4.0, 2.5]) == {"total": 8.5, "mejor": 10.0, "peor": -4.0, "n": 3}

def t_max(f):
    assert f([-5, -2, -9]) == -2
    assert f([3, 7, 1]) == 7
    assert f([]) is None

def max_fix(v):
    if not v: return None
    m = v[0]
    for x in v:
        if x > m: m = x
    return m

def t_pc(f):
    aprox(f(50, 75), 50.0)
    aprox(f(200, 150), -25.0)
    assert f(0, 5) is None

correr("P4-06",
 {"redondear_precio": "ERROR", "filtrar_por_fecha": "ERROR", "parsear_log": "NEUTRAL", "resumen_pnl": "OK", "maximo_lista": "ERROR", "porcentaje_cambio": "OK"},
 {"redondear_precio": t_red, "filtrar_por_fecha": t_fil, "parsear_log": t_log, "resumen_pnl": t_pnl, "maximo_lista": t_max, "porcentaje_cambio": t_pc},
 {"redondear_precio": red_fix, "filtrar_por_fecha": fil_fix, "maximo_lista": max_fix})
