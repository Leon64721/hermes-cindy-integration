from _h import correr, aprox

def t_exa(f):
    aprox(f([1, 0, 1, 1], [1, 1, 1, 0]), 0.5)
    assert f([], []) == 0.0
    try:
        f([1], [1, 2]); assert False
    except ValueError:
        pass

def t_pr(f):
    p, r = f([1, 1, 1, 0], [1, 0, 0, 0])
    aprox(p, 1.0); aprox(r, 1 / 3)
    p, r = f([0, 0], [0, 0])
    assert (p, r) == (0.0, 0.0)
    p, r = f([1, 0, 0], [1, 1, 1])
    aprox(p, 1 / 3); aprox(r, 1.0)

def pr_fix(y_real, y_pred, positivo=1):
    tp = sum(1 for a, b in zip(y_real, y_pred) if a == positivo and b == positivo)
    fp = sum(1 for a, b in zip(y_real, y_pred) if a != positivo and b == positivo)
    fn = sum(1 for a, b in zip(y_real, y_pred) if a == positivo and b != positivo)
    return (tp / (tp + fp) if tp + fp else 0.0, tp / (tp + fn) if tp + fn else 0.0)

def t_f1(f):
    aprox(f(1.0, 1 / 3), 0.5)
    assert f(0, 0) == 0.0
    aprox(f(0.5, 0.5), 0.5)

def t_rt(f):
    aprox(f([0.1, 0.1]), 0.21)
    aprox(f([0.5, -0.5]), -0.25)
    assert f([]) == 0.0

def rt_fix(r):
    t = 1.0
    for x in r: t *= 1 + x
    return t - 1

def t_ta(f):
    aprox(f([1, -1, 0, 2]), 50.0)
    assert f([]) == 0.0
    assert f([0, 0]) == 0.0

correr("P4-02",
 {"exactitud": "OK", "precision_recall": "ERROR", "f1": "OK", "retorno_total": "ERROR", "tasa_acierto_pct": "NEUTRAL"},
 {"exactitud": t_exa, "precision_recall": t_pr, "f1": t_f1, "retorno_total": t_rt, "tasa_acierto_pct": t_ta},
 {"precision_recall": pr_fix, "retorno_total": rt_fix})
