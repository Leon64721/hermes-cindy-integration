from _h import correr, aprox

def t_ret(f):
    r = f([100, 110, 121])
    aprox(r[0], 0.1); aprox(r[1], 0.1)
    assert f([100]) == [] and f([]) == []

def t_des(f):
    assert f([1, 2, 3, 4], 1) == [None, 1, 2, 3]
    assert f([1, 2, 3], 0) == [1, 2, 3]
    assert f([1, 2], 5) == [None, None]
    try:
        f([1], -1); assert False
    except ValueError:
        pass

def des_fix(serie, k):
    if k < 0: raise ValueError
    n = len(serie)
    return [None] * min(k, n) + list(serie[:max(n - k, 0)])

def t_dd(f):
    aprox(f([100, 120, 90, 110]), 0.25)
    assert f([]) == 0.0
    assert f([1, 2, 3]) == 0.0

def t_ven(f):
    assert f(5, 3, 1) == [(0, 3), (1, 4), (2, 5)]
    assert f(6, 3, 3) == [(0, 3), (3, 6)]
    assert f(2, 3, 1) == []
    try:
        f(5, 0, 1); assert False
    except ValueError:
        pass

def ven_fix(n, tam, paso):
    if tam <= 0 or paso <= 0: raise ValueError
    return [(i, i + tam) for i in range(0, n - tam + 1, paso)]

def t_acu(f):
    assert f(1) == [1]
    assert f(2) == [2]
    h = [1]
    r = f(2, h)
    assert r == [1, 2] and h == [1]

def acu_fix(valor, historial=None):
    return (list(historial) if historial is not None else []) + [valor]

def t_ult(f):
    assert f([1, None, 3, None]) == 3
    assert f([None, None]) is None
    assert f([]) is None

correr("P4-03",
 {"retornos_simples": "OK", "desplazar": "ERROR", "drawdown_maximo": "OK", "ventanas_solapadas": "ERROR", "acumular": "ERROR", "ultimo_valido": "OK"},
 {"retornos_simples": t_ret, "desplazar": t_des, "drawdown_maximo": t_dd, "ventanas_solapadas": t_ven, "acumular": t_acu, "ultimo_valido": t_ult},
 {"desplazar": des_fix, "ventanas_solapadas": ven_fix, "acumular": acu_fix})
