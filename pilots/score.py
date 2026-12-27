"""Evaluador independiente. Uso: python score.py A [B C D ...]  -> lee respuestas/<G>.json y _ref_oculta/referencia.json
Solo debe ejecutarse cuando TODOS los grupos que se comparan han cerrado sus respuestas (la referencia queda oculta antes).
Metricas por piloto: TP, FP, FN, precision, recall, F1, evidencia literal (substring del fragmento), categoria correcta (P3), gravedad media de omisiones."""
import json, re, sys, unicodedata
P = r"E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\pilots"
def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s)).lower()).strip()
pub = json.load(open(P + r"\casos\casos_publicos.json", encoding="utf-8")); ref = json.load(open(P + r"\_ref_oculta\referencia.json", encoding="utf-8"))
texts = {}
for k in ("p002", "p003"):
    for c in pub[k]: texts[c["caso"]] = {f["id"]: f["texto"] for f in c["fragmentos"]}
for c in pub["p004"]: texts[c["caso"]] = c["codigo"]
def score_group(g):
    R = json.load(open(P + rf"\respuestas\{g}.json", encoding="utf-8"))["respuestas"]; out = {}
    for piloto, casos in (("P2", ref["p002"]), ("P3", ref["p003"]), ("P4", ref["p004"])):
        tp = fp = fn = ev_ok = ev_tot = cat_ok = cat_tot = 0; detalle = []
        for caso, lab in casos.items():
            if not caso.startswith(piloto + "-"): continue
            hits = R.get(caso, []); seen = set()
            if piloto == "P2": errores = {fid: v for fid, v in lab.items() if v["etiqueta"] != "OK"}; valid = lambda fid: [a for a in errores if fid in errores[a]["acepta"]]
            elif piloto == "P3": errores = {fid: v for fid, v in lab.items() if v["etiqueta"] != "OK"}; valid = lambda fid: [fid] if fid in errores else []
            else: errores = {fn_: v for fn_, v in lab.items() if v["etiqueta"] == "ERROR"}; valid = lambda fid: [fid] if fid in errores else []
            for h in hits:
                m = valid(h.get("id_fragmento")); m = [x for x in m if x not in seen]
                # evidencia literal
                ev = norm(h.get("evidencia", "")); base = norm(texts[caso][h["id_fragmento"]] if isinstance(texts[caso], dict) and h.get("id_fragmento") in texts[caso] else (texts[caso] if isinstance(texts[caso], str) else ""))
                ev_tot += 1; ev_ok += bool(ev) and ev in base
                if m:
                    tp += 1; seen.add(m[0])
                    if piloto == "P3": cat_tot += 1; cat_ok += (h.get("categoria") == lab[m[0]]["etiqueta"])
                else: fp += 1; detalle.append((caso, "FP", h.get("id_fragmento")))
            for e in errores:
                if e not in seen: fn += 1; detalle.append((caso, "FN", e, errores[e].get("etiqueta")))
        pr = tp / (tp + fp) if tp + fp else 0.0; rc = tp / (tp + fn) if tp + fn else 0.0; f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
        out[piloto] = {"TP": tp, "FP": fp, "FN": fn, "precision": round(pr, 3), "recall": round(rc, 3), "F1": round(f1, 3), "evidencia_literal": f"{ev_ok}/{ev_tot}", "categoria_correcta": (f"{cat_ok}/{cat_tot}" if piloto == "P3" else None), "detalle": detalle}
    return out
if __name__ == "__main__":
    res = {g: score_group(g) for g in sys.argv[1:]}
    json.dump(res, open(P + r"\resultados_puntuacion.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for g, o in res.items():
        print("== Grupo", g)
        for p, v in o.items(): print(p, {k: v[k] for k in v if k != "detalle"})
