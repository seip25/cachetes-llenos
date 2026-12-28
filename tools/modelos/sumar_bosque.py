"""Suma o actualiza archivos .npz nuevos dentro de modelos/bosque.js conservando intactas las mallas previas.

Uso:
  & "C:\\Program Files\\Blender Foundation\\Blender 5.3\\5.3\\python\\bin\\python.exe" tools\\modelos\\sumar_bosque.py CARPETA_NPZ
"""
import base64, glob, json, os, sys
import numpy as np

partes = sys.argv[1]
ruta_js = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "modelos", "bosque.js")

with open(ruta_js, "r", encoding="ascii") as f:
    txt = f.read().strip()
assert txt.startswith("window.BOSQUE=") and txt.endswith(";")
obj = json.loads(txt[len("window.BOSQUE="):-1])
cab_old = obj["cab"]
bin_old = base64.b64decode(obj["bin"])

nuevos = {}
for fpath in sorted(glob.glob(os.path.join(partes, "*.npz"))):
    nuevos[os.path.basename(fpath)[:-4]] = fpath

# Reconstruir buffer preservando byte a byte las mallas viejas que no se reemplazan
datos, cab = bytearray(), {}


def meter(b):
    while len(datos) % 4:
        datos.append(0)
    o = len(datos)
    datos.extend(b)
    return o


for nombre, meta in cab_old.items():
    if nombre in nuevos:
        continue
    m = {"info": meta["info"], "a": {}}
    for k, spec in meta["a"].items():
        t, at, c, w = spec[0], spec[1], spec[2], spec[3]
        n = c * w
        if t == "p":
            sz = n * 2
        elif t in ("n", "c", "u", "j"):
            sz = n
        elif t == "i":
            sz = n * spec[4]
        else:
            sz = n * 4
        m["a"][k] = [t, meter(bin_old[at:at + sz]), *spec[2:]]
    cab[nombre] = m

for nombre, fpath in sorted(nuevos.items()):
    z = np.load(fpath)
    m = {"info": json.loads(str(z["_info"])), "a": {}}
    for k in z.files:
        if k == "_info":
            continue
        a = z[k]
        if k in ("P", "UV", "O"):
            lo, hi = a.min(0), a.max(0)
            e = np.maximum(hi - lo, 1e-9)
            q = np.round((a - lo) / e * 65535).astype("<u2")
            m["a"][k] = ["p", meter(q.tobytes()), a.shape[0], a.shape[1], lo.tolist(), (e / 65535).tolist()]
        elif k in ("N", "F"):
            m["a"][k] = ["n", meter(np.round(np.clip(a, -1, 1) * 127).astype("i1").tobytes()), a.shape[0], a.shape[1]]
        elif k == "C":
            m["a"][k] = ["c", meter(np.round(np.sqrt(np.clip(a, 0, 1)) * 255).astype("u1").tobytes()), a.shape[0], a.shape[1]]
        elif k in ("L", "W"):
            m["a"][k] = ["u", meter(np.round(np.clip(a, 0, 1) * 255).astype("u1").tobytes()), a.shape[0], a.shape[1] if a.ndim > 1 else 1]
        elif k == "J":
            m["a"][k] = ["j", meter(a.astype("u1").tobytes()), a.shape[0], 4]
        elif k == "I":
            dt = "<u2" if a.max() < 65536 else "<u4"
            m["a"][k] = ["i", meter(a.astype(dt).tobytes()), len(a), 1, 2 if dt == "<u2" else 4]
        else:
            m["a"][k] = ["f", meter(a.astype("<f4").tobytes()), a.shape[0], int(np.prod(a.shape[1:]))]
    cab[nombre] = m

# Ordenar claves para salida estable
cab = {k: cab[k] for k in sorted(cab)}
antes = os.path.getsize(ruta_js)
with open(ruta_js, "w", encoding="ascii") as s:
    s.write("window.BOSQUE=" + json.dumps({"cab": cab, "bin": base64.b64encode(bytes(datos)).decode()}, separators=(",", ":")) + ";\n")
despues = os.path.getsize(ruta_js)
print(f"Total mallas: {len(cab)} | agregadas: {sorted(nuevos)} | bosque.js: {antes // 1024} KB -> {despues // 1024} KB (+{(despues - antes) // 1024} KB)")
