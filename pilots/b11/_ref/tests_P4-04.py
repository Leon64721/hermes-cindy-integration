import math, statistics
from _h import correr, aprox

def t_var(f):
    aprox(f([1, 2, 3, 4]), 5 / 3)
    try:
        f([1]); assert False
    except ValueError:
        pass

def var_fix(x):
    if len(x) < 2: raise ValueError
    m = sum(x) / len(x)
    return sum((v - m) ** 2 for v in x) / (len(x) - 1)

def t_anu(f):
    aprox(f([0.01, -0.01]), math.sqrt(0.0002) * math.sqrt(252), 1e-9)
    aprox(f([0.01, -0.01], 4), math.sqrt(0.0002) * 2, 1e-9)
    assert f([0.01]) == 0.0

def t_per(f):
    assert f([4, 1, 3, 2], 50) == 2
    assert f([4, 1, 3, 2], 75) == 3
    assert f([4, 1, 3, 2], 0) == 1
    assert f([4, 1, 3, 2], 100) == 4
    for args in (([], 50), ([1], 101), ([1], -1)):
        try:
            f(*args); assert False
        except ValueError:
            pass

def t_z(f):
    r = f([1, 2, 3])
    for a, b in zip(r, [-1, 0, 1]): aprox(a, b)
    assert f([5, 5, 5]) == [0.0, 0.0, 0.0]
    assert f([]) == []
    assert f([7]) == [0.0]

def t_ic(f):
    x = [1, 2, 3, 4, 5]
    lo, hi = f(x)
    err = 1.96 * statistics.stdev(x) / math.sqrt(5)
    aprox(lo, 3 - err); aprox(hi, 3 + err)
    try:
        f([1]); assert False
    except ValueError:
        pass

def ic_fix(x, z=1.96):
    if len(x) < 2: raise ValueError
    m = sum(x) / len(x)
    e = z * statistics.stdev(x) / math.sqrt(len(x))
    return m - e, m + e

correr("P4-04",
 {"varianza_muestral": "ERROR", "desviacion_anualizada": "OK", "percentil": "OK", "z_scores": "NEUTRAL", "intervalo_confianza_media": "ERROR"},
 {"varianza_muestral": t_var, "desviacion_anualizada": t_anu, "percentil": t_per, "z_scores": t_z, "intervalo_confianza_media": t_ic},
 {"varianza_muestral": var_fix, "intervalo_confianza_media": ic_fix})
