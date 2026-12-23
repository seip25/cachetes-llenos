"""Junta las piezas (.npz) y las texturas en modelos/*.js, que index.html carga como script.

Va en base64 dentro de un .js para que el juego también abra con doble clic, sin servidor.
Uso: python empacar.py CARPETA_DE_PARTES   (con el Python que trae Blender)
"""
import base64, glob, json, os, sys
import numpy as np

partes = sys.argv[1]; raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "modelos"); os.makedirs(raiz, exist_ok=True)
datos, cab = bytearray(), {}


def meter(a):
    while len(datos) % 4: datos.append(0)
    o = len(datos); datos.extend(a.tobytes()); return o


for f in sorted(glob.glob(os.path.join(partes, "*.npz"))):
    z = np.load(f); n = os.path.basename(f)[:-4]; m = {"info": json.loads(str(z["_info"])), "a": {}}
    for k in z.files:
        if k == "_info": continue
        a = z[k]
        if k in ("P", "UV", "O"):      # posiciones: 16 bits dentro de su caja
            lo, hi = a.min(0), a.max(0); e = np.maximum(hi - lo, 1e-9); q = np.round((a - lo) / e * 65535).astype("<u2"); m["a"][k] = ["p", meter(q), a.shape[0], a.shape[1], lo.tolist(), (e / 65535).tolist()]
        elif k in ("N", "F"): m["a"][k] = ["n", meter(np.round(np.clip(a, -1, 1) * 127).astype("i1")), a.shape[0], a.shape[1]]
        elif k == "C": m["a"][k] = ["c", meter(np.round(np.sqrt(np.clip(a, 0, 1)) * 255).astype("u1")), a.shape[0], a.shape[1]]
        elif k in ("L", "W"): m["a"][k] = ["u", meter(np.round(np.clip(a, 0, 1) * 255).astype("u1")), a.shape[0], a.shape[1] if a.ndim > 1 else 1]
        elif k == "J": m["a"][k] = ["j", meter(a.astype("u1")), a.shape[0], 4]
        elif k == "I": m["a"][k] = ["i", meter(a.astype("<u2" if a.max() < 65536 else "<u4")), len(a), 1, 2 if a.max() < 65536 else 4]
        else: m["a"][k] = ["f", meter(a.astype("<f4")), a.shape[0], int(np.prod(a.shape[1:]))]
    cab[n] = m
with open(os.path.join(raiz, "bosque.js"), "w", encoding="ascii") as s:
    s.write("window.BOSQUE=" + json.dumps({"cab": cab, "bin": base64.b64encode(bytes(datos)).decode()}, separators=(",", ":")) + ";\n")
T = {}
for f in sorted(glob.glob(os.path.join(partes, "tex", "*.*"))):
    n, e = os.path.splitext(os.path.basename(f)); T[n] = f"data:image/{'jpeg' if e == '.jpg' else e[1:]};base64," + base64.b64encode(open(f, "rb").read()).decode()
if T:
    with open(os.path.join(raiz, "texturas.js"), "w", encoding="ascii") as s: s.write("window.TEXTURAS=" + json.dumps(T, separators=(",", ":")) + ";\n")
print({n: sum(1 for _ in m["a"]) for n, m in cab.items()}, "mallas", len(datos) // 1024, "KB; texturas", {k: len(v) * 3 // 4096 for k, v in T.items()})
