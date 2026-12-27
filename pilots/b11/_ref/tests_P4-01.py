from datetime import date
from _h import correr, aprox

def t_norm(f):
    assert f(0.25, True) == 25
    assert f(12.5) == 12.5
    assert f(12.5, False) == 12.5

def t_mm(f):
    assert f([1, 2, 3, 4, 5], 3) == [None, None, 2.0, 3.0, 4.0]
    assert f([], 2) == []
    assert f([4, 6], 1) == [4.0, 6.0]
    try:
        f([1], 0); assert False
    except ValueError:
        pass

def mm_fix(valores, n):
    if n <= 0: raise ValueError
    return [None if i < n - 1 else sum(valores[i-n+1:i+1]) / n for i in range(len(valores))]

def t_dedup(f):
    r = [{"id": 1, "v": "a"}, {"id": 2, "v": "b"}, {"id": 1, "v": "c"}]
    assert f(r, "id") == [r[0], r[1]]
    assert f([], "id") == []

def t_dias(f):
    assert f("2024-01-01", "2024-01-11") == 10
    assert f("2024-01-11", "2024-01-01") == -10
    assert f("2024-02-28", "2024-03-01") == 2

def dias_fix(f1, f2):
    return (date.fromisoformat(f2) - date.fromisoformat(f1)).days

def t_med(f):
    assert f([3, 1, 2]) == 2
    assert f([4, 1, 3, 2]) == 2.5
    assert f([]) is None
    assert f([7]) == 7

correr("P4-01",
 {"normalizar_porcentaje": "OK", "media_movil": "ERROR", "deduplicar_registros": "NEUTRAL", "dias_entre": "ERROR", "mediana": "OK"},
 {"normalizar_porcentaje": t_norm, "media_movil": t_mm, "deduplicar_registros": t_dedup, "dias_entre": t_dias, "mediana": t_med},
 {"media_movil": mm_fix, "dias_entre": dias_fix})
