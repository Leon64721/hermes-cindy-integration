"""HMA-09 GRUPO DE CONTROL (Python + Ollama directo): mismos dos especialistas que HMA-08A pero con distribucion y consolidacion
decididas por Python (flujo fijo), SIN Hermes. Es el control cientifico para medir despues el valor de la coordinacion nativa de Hermes.
NO es un sustituto de la investigacion de Hermes ni prueba su rendimiento. Aqui solo se prueba la MECANICA con chat simulado;
las inferencias reales de HMA-09 NO estan autorizadas."""
import json, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "adapters")); import mission_controller as mc
def make_case(seed_docs, base, final, claimed_pct):
    """Caso SINTETICO. La verdad (porcentaje real) la calcula Python de forma independiente; no se entrega al modelo."""
    doc = (f"Informe sintetico. Resumen: el metodo mejoro el resultado un {claimed_pct:g} %. Tabla 1: valor base = {base:g}; valor final = {final:g}. "
           f"Nota: los valores corresponden a {seed_docs} corridas de prueba.")
    return {"doc": doc, "claimed": claimed_pct, "_truth": round((final - base) / base * 100, 2)}
def prompts(case):
    d = case["doc"]
    return {"doc": [{"role": "system", "content": "Eres investigador documental. Responde SOLO JSON."}, {"role": "user", "content": f'Texto:\n{d}\n\nExtrae la afirmacion porcentual del resumen. JSON: {{"claim_pct": numero, "quote": "cita literal del texto"}}'}],
            "quant": [{"role": "system", "content": "Eres investigador cuantitativo. Responde SOLO JSON."}, {"role": "user", "content": f'Texto:\n{d}\n\nCalcula el cambio porcentual real entre valor base y valor final de la Tabla 1. JSON: {{"computed_pct": numero, "formula": "texto"}}'}]}
def _json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m: raise ValueError("sin JSON")
    return json.loads(m.group(0))
def build(case, chat, tol=0.5):
    """Devuelve (tasks, executors, validators). chat(messages)->(texto, {"prompt_tokens":int,"completion_tokens":int})."""
    P = prompts(case); log = []
    def call(name, messages):
        t0 = time.time(); text, u = chat(messages); log.append({"tarea": name, "s": round(time.time() - t0, 3), "tokens": u}); return text
    def ex_doc(t): return {"result": _json(call("doc", P["doc"])), "inferences": 1}
    def ex_quant(t): return {"result": _json(call("quant", P["quant"])), "inferences": 1}
    def ex_cons(t):
        a = T["doc"]["result"]; b = T["quant"]["result"]
        msg = [{"role": "system", "content": "Consolida dos informes. Responde SOLO JSON."}, {"role": "user", "content": f'Informe documental: {json.dumps(a)}\nInforme cuantitativo: {json.dumps(b)}\nJSON: {{"contradiction": true|false, "claim_pct": numero, "computed_pct": numero, "explanation": "breve"}}'}]
        return {"result": _json(call("consolidacion", msg)), "inferences": 1}
    T = {}
    class _R(dict):   # acceso a los resultados ya completados (los inyecta el runner)
        pass
    v_doc = lambda r: (isinstance(r, dict) and isinstance(r.get("claim_pct"), (int, float)) and isinstance(r.get("quote"), str) and r["quote"] in case["doc"] and abs(r["claim_pct"] - case["claimed"]) < 1e-9, "claim_pct numerico, cita literal presente en el documento y correcta")
    v_quant = lambda r: (isinstance(r, dict) and isinstance(r.get("computed_pct"), (int, float)) and abs(r["computed_pct"] - case["_truth"]) <= tol, f"computed_pct dentro de {tol} del calculo independiente")
    def v_cons(r):
        if not isinstance(r, dict) or not isinstance(r.get("contradiction"), bool): return False, "contradiction no booleano"
        a = T["doc"]["result"]; b = T["quant"]["result"]
        if r.get("claim_pct") != a["claim_pct"] or r.get("computed_pct") != b["computed_pct"]: return False, "cifras de la consolidacion distintas de las de los trabajadores (inventadas)"
        truth = abs(case["claimed"] - case["_truth"]) > tol
        return r["contradiction"] == truth, "contradiccion correcta frente a la verdad independiente"
    tasks = [{"id": "doc", "inferences": 1}, {"id": "quant", "inferences": 1}, {"id": "cons", "deps": ["doc", "quant"], "inferences": 1}]
    return tasks, {"doc": ex_doc, "quant": ex_quant, "cons": ex_cons}, {"doc": v_doc, "quant": v_quant, "cons": v_cons}, T, log
def run_control(path, case, chat, mission_id="HMA09-C", max_inf=4, max_s=420, resources=None, cancel_file=None, tol=0.5):
    tasks, ex, va, T, log = build(case, chat, tol)
    if not os.path.exists(path): mc.new_mission(path, mission_id, tasks, max_inf, max_s)
    # los resultados ya COMPLETED de ejecuciones previas se reinyectan para la consolidacion
    m0 = json.load(open(path, encoding="utf-8")); T.update({t["id"]: t for t in m0["tasks"] if t["state"] == "COMPLETED"})
    def wrap(i):
        def f(t):
            out = ex[i](t); T[i] = {"result": out["result"]}; return out
        return f
    m = mc.run(path, {k: wrap(k) for k in ex}, va, resources, cancel_file)
    return m, log
def ollama_chat(model="qwen3.5:9b", url="http://127.0.0.1:11434", num_ctx=4096, timeout=120):
    """Chat REAL contra Ollama (NO se usa en las pruebas). Sin razonamiento, JSON, contexto pequeno."""
    def chat(messages):
        body = json.dumps({"model": model, "messages": messages, "stream": False, "think": False, "format": "json", "options": {"num_ctx": num_ctx, "temperature": 0}}).encode()
        r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/api/chat", body, {"Content-Type": "application/json"}), timeout=timeout))
        return r["message"]["content"], {"prompt_tokens": r.get("prompt_eval_count"), "completion_tokens": r.get("eval_count")}
    return chat
