"""Puntuador B11 (rubrica v2). Uso: python score_b11.py A B C D ... Lee b11\respuestas\<G>.json y b11\_ref\referencia_G.json. P4: NEUTRAL no cuenta como FP ni TP (se informa aparte)."""
import json, re, sys, unicodedata
P = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\pilots\b11"
def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s)).lower()).strip()
pub = json.load(open(P + r"\public\casos_publicos.json", encoding="utf-8")); ref = json.load(open(P + r"\_ref\referencia_G.json", encoding="utf-8"))
texts = {}
for k in ("p002", "p003"):
    for c in pub[k]: texts[c["caso"]] = {f["id"]: f["texto"] for f in c["fragmentos"]}
for c in pub["p004"]: texts[c["caso"]] = c["codigo"]
def score(g):
    R = json.load(open(P + rf"\respuestas\{g}.json", encoding="utf-8"))["respuestas"]; out = {}
    for piloto, casos in (("P2", ref["p002"]), ("P3", ref["p003"]), ("P4", ref["p004"])):
        tp = fp = fn = neu = ev_ok = ev_tot = cat_ok = cat_tot = inv = 0; det = []
        for caso, lab in casos.items():
            if not caso.startswith(piloto + "-"): continue
            seen = set()
            if piloto == "P4": err = {k: v for k, v in lab.items() if v["etiqueta"] == "ERROR"}; neutral = {k for k, v in lab.items() if v["etiqueta"] == "NEUTRAL"}; match = lambda f: [f] if f in err else []
            else: err = {k: v for k, v in lab.items() if v["etiqueta"] != "OK"}; neutral = set(); match = lambda f: [a for a in err if f in err[a].get("acepta", [a])]
            for h in R.get(caso, []):
                fid = h.get("id_fragmento"); t = texts[caso]; base = norm(t[fid]) if isinstance(t, dict) and fid in t else norm(t) if isinstance(t, str) else ""
                e = norm(h.get("evidencia", "")); ev_tot += 1; okv = bool(e) and e in base; ev_ok += okv; inv += (not okv)
                m = [x for x in match(fid) if x not in seen]
                if m:
                    tp += 1; seen.add(m[0])
                    if piloto == "P3": cat_tot += 1; cat_ok += (h.get("categoria") == lab[m[0]]["etiqueta"])
                elif fid in neutral: neu += 1
                else: fp += 1; det.append((caso, "FP", fid))
            for e_ in err:
                if e_ not in seen: fn += 1; det.append((caso, "FN", e_, err[e_]["etiqueta"]))
        pr = tp / (tp + fp) if tp + fp else 0.0; rc = tp / (tp + fn) if tp + fn else 0.0; f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
        out[piloto] = {"TP": tp, "FP": fp, "FN": fn, "neutral": neu, "precision": round(pr, 3), "recall": round(rc, 3), "F1": round(f1, 3), "evidencia_no_literal": f"{inv}/{ev_tot}", "categoria_correcta": f"{cat_ok}/{cat_tot}" if piloto == "P3" else None, "detalle": det}
    return out
if __name__ == "__main__":
    res = {g: score(g) for g in sys.argv[1:]}; json.dump(res, open(P + r"\resultados_puntuacion.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for g, o in res.items():
        print("== Grupo", g)
        for p, v in o.items(): print(p, {k: v[k] for k in v if k != "detalle"})
