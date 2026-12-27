"""Lee SOLO la cabecera GGUF (metadatos, sin tokenizer) de un modelo del registro oficial de Ollama
mediante peticiones HTTP Range (no descarga pesos). Uso: python -I gguf_peek.py nombre tag [bytes]"""
import json, struct, sys, urllib.request

def fetch(url, start, end, headers=None):
    h = {"Range": f"bytes={start}-{end}"}; h.update(headers or {})
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60).read()

name, tag = sys.argv[1], sys.argv[2]
nbytes = int(sys.argv[3]) if len(sys.argv) > 3 else 6_000_000
base = f"https://registry.ollama.ai/v2/library/{name}"
m = json.loads(urllib.request.urlopen(urllib.request.Request(f"{base}/manifests/{tag}",
        headers={"Accept": "application/vnd.docker.distribution.manifest.v2+json"}), timeout=30).read())
layer = [l for l in m["layers"] if l["mediaType"].endswith("image.model")][0]
buf = fetch(f"{base}/blobs/{layer['digest']}", 0, nbytes - 1)
p = 0
def rd(fmt):
    global p
    v = struct.unpack_from("<" + fmt, buf, p); p += struct.calcsize("<" + fmt); return v[0] if len(v) == 1 else v
def rstr():
    global p
    n = rd("Q"); s = buf[p:p + n].decode("utf-8", "replace"); p += n; return s
T = {0:"B",1:"b",2:"H",3:"h",4:"I",5:"i",6:"f",7:"?",10:"Q",11:"q",12:"d"}
def rval(t):
    if t in T: return rd(T[t])
    if t == 8: return rstr()
    if t == 9:
        et = rd("I"); n = rd("Q")
        if n > 200 and et != 8: return f"<array {n}>"
        return [rval(et) for _ in range(min(n, 200))] if n <= 200 else f"<array {n}>"
    raise ValueError(t)
assert buf[:4] == b"GGUF"; p = 4
ver = rd("I"); nt = rd("Q"); nkv = rd("Q")
out = {"gguf_version": ver, "tensors": nt, "blob_size_GiB": round(layer["size"] / 2**30, 2), "digest": layer["digest"][:19]}
for _ in range(nkv):
    try:
        k = rstr(); t = rd("I")
        if k.startswith("tokenizer."): break
        v = rval(t)
    except Exception as e:
        out["_parse_stop"] = repr(e); break
    if isinstance(v, list) and len(set(map(str, v))) == 1: v = f"{v[0]} x{len(v)}"
    elif isinstance(v, list): v = f"{len(v)} valores: distintos={sorted(set(map(str, v)))[:6]}"
    out[k] = v
print(json.dumps(out, ensure_ascii=False, indent=1))
