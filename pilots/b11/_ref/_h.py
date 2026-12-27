import json, os, sys

def cargar(caso):
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "casos_publicos.json")
    d = json.load(open(p, encoding="utf-8"))
    c = [x for x in d["p004"] if x["caso"] == caso][0]
    ns = {}
    exec(compile(c["codigo"], caso, "exec"), ns)
    return ns

def correr(caso, esperado, pruebas, fijas):
    """esperado: {func: OK|ERROR|NEUTRAL}; pruebas: {func: callable(impl)} que lanza si falla."""
    ns = cargar(caso)
    def pasa(f, t):
        try:
            t(f); return True
        except Exception:
            return False
    malos = 0
    for nombre, et in esperado.items():
        t = pruebas[nombre]
        pub = pasa(ns[nombre], t)
        if et == "ERROR":
            fix = pasa(fijas[nombre], t)
            ok = (not pub) and fix
            msg = f"publica_falla={not pub} corregida_pasa={fix}"
        else:
            ok = pub
            msg = f"publica_pasa={pub}"
        malos += (not ok)
        print(f"{caso} {nombre:28s} {et:8s} {'PASS' if ok else 'FALLO'} ({msg})")
    print(f"{caso}: {'TODO CORRECTO' if not malos else str(malos) + ' AUTOVERIFICACIONES FALLIDAS'}")
    sys.exit(1 if malos else 0)

def aprox(a, b, tol=1e-9):
    assert abs(a - b) <= tol, (a, b)
