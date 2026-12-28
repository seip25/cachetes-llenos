"""Nuevos modelos de cuento en Blender 5.3: comida, pistas de Pipo, interior del árbol hueco y collar.

Ejecución:
  $env:CACHETES_PARTES="ruta\\carpeta_salida"
  & "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup -P tools\\modelos\\hogar_y_objetos.py
"""
import os, sys
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
DESTINO = os.environ.get("CACHETES_PARTES") or os.path.join(AQUI, "partes_nuevas")
os.makedirs(DESTINO, exist_ok=True)
os.environ["CACHETES_PARTES"] = DESTINO

# Cargar utilidades de comun.py (sin modificarlo)
_comun = {}
exec(compile(open(os.path.join(AQUI, "comun.py"), encoding="utf-8").read(), "comun.py", "exec"), _comun)
fbm = _comun["fbm"]
ruido = _comun["ruido"]
suave = _comun["suave"]
v3 = _comun["v3"]
guardar = _comun["guardar"]
objeto = _comun["objeto"]

TAU = np.pi * 2
lin = lambda h: (lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255).astype(np.float32)
m3 = lambda a, b, t: a + (b - a) * np.asarray(t, np.float32)[..., None]


def hoja_param(f, nu, nv, cierra=True, uv=(1, 1), color=None):
    a, t = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    P = np.stack(f(a, t), -1).reshape(-1, 3).astype(np.float32)
    if cierra:
        P = P.reshape(nv + 1, nu + 1, 3)
        P[:, -1] = P[:, 0]
        P = P.reshape(-1, 3)
    k = np.arange(nv)[:, None] * (nu + 1) + np.arange(nu)
    I = np.stack([k, k + nu + 1, k + 1, k + 1, k + nu + 1, k + nu + 2], -1).reshape(-1, 3)
    UV = np.stack([a * uv[0], t * uv[1]], -1).reshape(-1, 2).astype(np.float32)
    C = np.ones_like(P) if color is None else np.broadcast_to(color(a.ravel(), t.ravel(), P), P.shape).astype(np.float32)
    return P, UV, I, C


def tubo(pts, rad, nu, nv, uv=(1, 1), color=None):
    q = np.array(pts, np.float64)
    n = len(q)

    def cr(t):
        x = np.clip(t, 0, 1) * (n - 1)
        i = np.minimum(x.astype(int), n - 2)
        u = (x - i)[..., None]
        g = lambda j: q[np.clip(i + j, 0, n - 1)]
        return .5 * (2 * g(0) + (g(1) - g(-1)) * u + (2 * g(-1) - 5 * g(0) + 4 * g(1) - g(2)) * u ** 2 + (3 * g(0) - g(-1) - 3 * g(1) + g(2)) * u ** 3)

    def f(a, t):
        c = cr(t)
        d = cr(t + .01) - cr(t - .01)
        d /= np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-6)
        r = np.cross(d, np.where(np.abs(d[..., 1:2]) > .9, [[1., 0, 0]], [[0, 1., 0]]))
        r /= np.maximum(np.linalg.norm(r, axis=-1, keepdims=True), 1e-6)
        s = np.cross(r, d)
        g = (np.cos(a * TAU)[..., None] * r + np.sin(a * TAU)[..., None] * s) * rad(a, t)[..., None]
        v = c + g
        return v[..., 0], v[..., 1], v[..., 2]

    return hoja_param(f, nu, nv, True, uv, color)


def perfil(ps, nu, sub=1, acanala=None, color=None):
    q = np.array(ps, np.float64)
    x = np.linspace(0, len(q) - 1, (len(q) - 1) * sub + 1)
    r, y = np.interp(x, range(len(q)), q[:, 0]), np.interp(x, range(len(q)), q[:, 1])
    n = len(x) - 1

    def f(a, t):
        i = np.rint(t * n).astype(int)
        R = r[i] * (1 if acanala is None else acanala(a, y[i]))
        return np.cos(-a * TAU) * R, y[i], np.sin(-a * TAU) * R

    return hoja_param(f, nu, n, True, (1, 1), color)


def esfera(c, rx, ry=None, rz=None, nu=12, nv=8, color=None):
    ry = rx if ry is None else ry
    rz = rx if rz is None else rz

    def f(a, t):
        th = t * np.pi
        ph = -a * TAU
        return c[0] + np.cos(ph) * np.sin(th) * rx, c[1] + np.cos(th) * ry, c[2] + np.sin(ph) * np.sin(th) * rz

    return hoja_param(f, nu, nv, True, (1, 1), color)


def mira(p, modo="fuera"):
    P, UV, I, C = p
    f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
    g = P[I].mean(1) - P.mean(0)
    if modo == "fuera":
        s = np.sum((g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)) * f)
    elif modo == "eje":
        g[:, 1] = 0
        s = np.sum(g * f)
    else:
        s = f[:, 1].sum() * (1 if modo == "arriba" else -1)
    return (P, UV, I if s > 0 else I[:, ::-1], C)


def junta(L):
    o = 0
    R = [[], [], [], []]
    for P, UV, I, C in L:
        R[0].append(P)
        R[1].append(UV)
        R[2].append(I + o)
        R[3].append(C)
        o += len(P)
    return [np.concatenate(r) for r in R]


def normales(P, I):
    f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
    _, inv = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    n = np.zeros((inv.max() + 1, 3))
    for k in range(3):
        np.add.at(n, inv[I[:, k]], f)
    n = n[inv]
    return (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).astype(np.float32)


def sombra(P, N, I, alcance, rayos=32, piso=None):
    V, T = P.tolist(), I.tolist()
    if piso is not None:
        k = len(V)
        g = 40.
        V += [[-g, piso, -g], [g, piso, -g], [g, piso, g], [-g, piso, g]]
        T += [[k, k + 2, k + 1], [k, k + 3, k + 2]]
    b = BVHTree.FromPolygons(V, T, epsilon=0.)
    i = np.arange(rayos) + .5
    z = np.sqrt(1 - i / rayos)
    r = np.sqrt(i / rayos)
    w = i * 2.39996
    D = np.stack([np.cos(w) * r, np.sin(w) * r, z], -1)
    o = np.empty(len(P), np.float32)
    for j, (p, n) in enumerate(zip(P, N)):
        u = np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(n, u)
        s = 0.0
        for d in D[:, :1] * u + D[:, 1:2] * v + D[:, 2:] * n:
            h = b.ray_cast(Vector(p + n * .004), Vector(d), alcance)[3]
            s += 1.0 if h is None else (h / alcance) ** 2
        o[j] = s / rayos
    return o


def pieza(nombre, partes, alcance, piso=None, fondo=.35):
    P, UV, I, C = junta([mira(*p) if len(p) == 2 else mira(p) for p in partes])
    N = normales(P, I)
    ao = sombra(P, N, I, alcance, piso=piso)
    C = np.clip(C * (fondo + (1 - fondo) * ao[:, None]), 0, 1).astype(np.float32)
    guardar(nombre, {}, P=P.astype(np.float32), N=N, UV=UV, I=I.reshape(-1).astype(np.uint32), C=C)
    print("  OK", nombre, "verts=", len(P), "tris=", len(I))


cm = lambda hx, f=1., s=0.14: (lambda a, t, P: lin(hx) * f * (1 - s * .5 + s * ruido(P, 22)[:, None]))

# ---------- 1. nuez (nogal esculpido con valvas, costura y surcos orgánicos profundos) ----------
def fnuez(a, t):
    th = np.clip(t, .004, .996) * np.pi
    ph = -a * TAU
    sx, sy, sz = np.cos(ph) * np.sin(th), np.cos(th), np.sin(ph) * np.sin(th)
    p = np.stack([sx, sy, sz], -1)
    n1 = fbm(p * 2.7 + 4.1, 1.0, 3, 2)
    n2 = fbm(p * 5.8 + 1.3, 1.0, 2, 7)
    surco = 1.0 - np.abs(n1 * 2.0 - 1.0)
    surco = np.clip(surco, 0, 1) ** 1.45
    cost = np.exp(-(sx / .085) ** 2) * (1.0 - .35 * np.abs(sy))
    labio = np.exp(-((np.abs(sx) - .12) / .055) ** 2)
    punta = .065 * np.clip(sy - .62, 0, 1) ** 1.5 + .035 * np.clip(-sy - .72, 0, 1) ** 1.4
    r = .285 * (1.0 - .095 * (1.0 - surco) * (1.0 - cost) + .065 * cost - .042 * labio + .028 * (n2 - .5)) + punta
    return sx * r * .92, sy * r * 1.12, sz * r * .98


def cnuez(a, t, P):
    th = np.clip(t, .004, .996) * np.pi
    ph = -a * TAU
    sx, sy, sz = np.cos(ph) * np.sin(th), np.cos(th), np.sin(ph) * np.sin(th)
    p = np.stack([sx, sy, sz], -1)
    n1 = fbm(p * 2.7 + 4.1, 1.0, 3, 2)
    surco = np.clip(1.0 - np.abs(n1 * 2.0 - 1.0), 0, 1) ** 1.45
    cost = np.exp(-(sx / .085) ** 2)
    c = m3(lin("#522b12"), lin("#b87d43"), np.clip(surco * .85 + cost * .4, 0, 1))
    c = m3(c, lin("#7a451f"), suave(.55, .95, np.abs(sy)) * .35)
    return c * (.9 + .22 * ruido(P, 28)[:, None])


pieza("nuez", [hoja_param(fnuez, 34, 24, True, (1, 1), cnuez)], .18, fondo=.28)

# ---------- 2. mora (racimo de 3 moras maduras con drupéolas bien esculpidas y cáliz) ----------
def drupeola(cx, cy, cz, r, k):
    c = m3(lin("#5e0717"), lin("#c91e34"), k)
    return esfera((cx, cy, cz), r, r * 1.02, r, 7, 5, lambda a, t, P, col=c: col * (.85 + .25 * (1 - t))[:, None])


mora_parts = []
rg = np.random.default_rng(14)
for bx, by, bz, sc in ((-.13, -.02, .05, 1.0), (.14, -.04, .06, .95), (.01, .02, -.15, .98)):
    n = 26
    for i in range(n):
        yy = 1.0 - (i + .5) / n * 2.0
        q = np.sqrt(max(0.0, 1.0 - yy * yy))
        ang = i * 2.39996
        rad = (.145 - (yy * yy * .025 if yy < 0 else 0)) * sc
        px, py, pz = bx + np.cos(ang) * q * rad * .86, by + yy * rad * 1.08, bz + np.sin(ang) * q * rad * .86
        mora_parts.append(drupeola(px, py, pz, .052 * sc, float(rg.uniform(.25, 1.0))))
    mora_parts.append(esfera((bx, by, bz), .118 * sc, .135 * sc, .118 * sc, 9, 6, cm("#3d0410", 1, .08)))
    for i in range(5):
        ang = i * TAU / 5 + .2
        ca, sa = np.cos(ang), np.sin(ang)

        def sep(a, t, bx=bx, by=by, bz=bz, sc=sc, ca=ca, sa=sa):
            w = (a - .5) * 2.0 * .034 * sc * np.sin(np.pi * np.clip(t, .08, .98))
            L = t * .13 * sc
            Y = by + (.155 - .045 * t * t) * sc
            return bx + ca * L - sa * w, Y, bz + sa * L + ca * w

        mora_parts.append((hoja_param(sep, 2, 4, False, (1, 1), lambda a, t, P: m3(lin("#3f5c1a"), lin("#7d9a34"), t)), "arriba"))

mora_parts.append(tubo([(-.09, .15, .04), (0, .31, 0), (.05, .44, -.02)], lambda a, t: .015 * (1 - .25 * t), 5, 5, (1, 1), cm("#556e28", 1, .1)))
for ang, lx, lz in ((.4, -.03, .02), (3.4, .02, -.02)):
    ca, sa = np.cos(ang), np.sin(ang)

    def hoj(a, t, ca=ca, sa=sa, lx=lx, lz=lz):
        u = (a - .5) * 2.0
        w = np.sin(np.pi * t ** .75) ** .85 * .09
        L = t * .28
        Y = .25 - .08 * t * t + np.abs(u) * w * .35
        return lx + ca * L - sa * u * w, Y, lz + sa * L + ca * u * w

    mora_parts.append((hoja_param(hoj, 2, 4, False, (1, 1), lambda a, t, P: m3(lin("#466920"), lin("#8ca63c"), t)), "arriba"))
pieza("mora", mora_parts, .16, fondo=.32)

# ---------- 3. bufanda (bufanda tejida roja con franjas crema y flecos, plegada en el suelo) ----------
buf_parts = []
def cbuf(a, t, P):
    franja = ((t > .10) & (t < .15)) | ((t > .85) & (t < .90))
    acanal = .88 + .18 * np.sin(t * 170.0) * np.cos(a * TAU * 8.0)
    base = m3(lin("#a81e2a"), lin("#e03a44"), .55 + .45 * np.sin(a * TAU))
    return m3(base, lin("#f2e0b4"), franja) * acanal[:, None]


def fbuf(a, t):
    w = a * TAU
    cx = (t - .5) * 1.42
    cz = .22 * np.sin(t * 6.2 - .4) + .08 * np.cos(t * 11.0)
    cy = .065 + .048 * np.sin(t * 10.5) ** 2 + .02 * np.cos(w) * (1.0 - .35 * np.sin(t * 3.14))
    an = .16 + .02 * np.sin(t * 9.0)
    ox, oz = -np.sin(t * 6.2) * .12, 1.0
    ol = np.hypot(ox, oz)
    nx, nz = ox / ol, oz / ol
    off = np.cos(w) * an
    ry = np.sin(w) * .028 * (1.0 + .16 * np.sin(t * 140.0))
    return cx + nx * off, cy + ry, cz + nz * off


buf_parts.append((hoja_param(fbuf, 14, 34, True, (1, 1), cbuf), "fuera"))
# cinta doblada cruzando por arriba
def fbuf2(a, t):
    w = a * TAU
    cx = -.05 + (t - .5) * .62
    cz = -.14 + t * .48
    cy = .12 + .05 * np.sin(t * np.pi)
    off = np.cos(w) * .13
    ry = np.sin(w) * .025
    return cx + off * .55, cy + ry, cz - off * .8


buf_parts.append((hoja_param(fbuf2, 10, 14, True, (1, 1), cbuf), "fuera"))
# flecos en los extremos
for sg in (-1, 1):
    t0 = 0.0 if sg < 0 else 1.0
    for i in range(6):
        u = (i - 2.5) / 2.5 * .13
        x0 = sg * .71
        z0 = .22 * np.sin(t0 * 6.2 - .4) + .08 * np.cos(t0 * 11.0) + u
        buf_parts.append(tubo([(x0, .062, z0), (x0 + sg * .09, .035, z0 + .02 * np.sin(i)), (x0 + sg * .17, .016, z0 + .04 * np.cos(i * 1.7))], lambda a, t: .013 * (1 - .2 * t), 5, 4, (1, 1), cm("#edd8ab", 1, .12)))
pieza("bufanda", buf_parts, .25, piso=0., fondo=.35)

# ---------- 4. gorro (boina/gorrito de punto de Pipo con doblez acanalado y cabito) ----------
gor_parts = []
def cgor(a, t, P):
    tej = .88 + .16 * np.sin(a * TAU * 32.0) * (.5 + .5 * np.cos(t * 28.0))
    return m3(lin("#523117"), lin("#8d5c32"), .35 + .65 * (1.0 - t)) * tej[:, None]


gor_parts.append(perfil([(.35, .04), (.38, .08), (.39, .14), (.37, .22), (.31, .31), (.21, .38), (.09, .42), (.003, .43)], 28, 1, lambda a, y: 1.0 + .025 * np.sin(a * TAU * 20.0), cgor))
gor_parts.append(hoja_param(lambda a, t: (np.cos(-a * TAU) * (.37 + .042 * np.sin(t * np.pi)), .02 + .12 * t, np.sin(-a * TAU) * (.37 + .042 * np.sin(t * np.pi))), 28, 6, True, (1, 1), lambda a, t, P: lin("#9d6a38") * (.84 + .22 * np.sin(a * TAU * 22.0))[:, None]))
gor_parts.append(tubo([(0, .40, 0), (.02, .49, .01), (.08, .56, .03)], lambda a, t: .034 * (1 - .15 * t) * (1 + .35 * (t > .85)), 7, 5, (1, 1), cm("#4a2b14", 1, .12)))
pieza("gorro", gor_parts, .22, piso=0., fondo=.35)

# ---------- 5. lampara + lampara_luz (farolito colgante del árbol hueco) ----------
lam_parts = []
# cuerda trenzada que sube hacia el techo
lam_parts.append(tubo([(0, .42, 0), (.01, 1.2, -.01), (-.01, 2.1, .01), (0, 3.05, 0)], lambda a, t: .032 * (1 + .18 * np.sin(t * 70 + a * TAU * 3)), 7, 14, (1, 1), cm("#9b7346", 1, .16)))
# sombrerito de hoja/hierro y base
lam_parts.append(perfil([(.002, .48), (.09, .44), (.12, .38), (.28, .32), (.36, .26), (.34, .22), (.24, .24), (.19, .27)], 18, 1, lambda a, y: 1.0 + .06 * np.cos(a * TAU * 6), cm("#32291f", 1, .16)))
lam_parts.append(perfil([(.002, -.42), (.07, -.38), (.16, -.31), (.24, -.28), (.24, -.22), (.17, -.23)], 14, 1, None, cm("#32291f", 1, .16)))
for i in range(6):
    ang = i / 6 * TAU
    c, s = np.cos(ang), np.sin(ang)
    lam_parts.append(tubo([(c * .23, -.26, s * .23), (c * .29, 0.0, s * .29), (c * .29, .24, s * .29)], lambda a, t: .018 + 0 * t, 5, 5, (1, 1), cm("#3e3124", 1, .15)))
pieza("lampara", lam_parts, .35, fondo=.35)
pieza("lampara_luz", [perfil([(.002, -.23), (.16, -.22), (.205, -.12), (.215, .0), (.20, .14), (.15, .23), (.002, .24)], 18, 1, None, lambda a, t, P: m3(lin("#ffb952"), lin("#fff0b8"), .4 + .6 * np.sin(t * np.pi)))], .15, fondo=.95)

# ---------- 6. sillon (mecedora artesanal de ramitas con almohadón violeta-crema) ----------
sil_parts = []
mad = cm("#6e4726", 1, .2)
mad_o = cm("#54341b", 1, .2)
for sx in (-1, 1):
    x = sx * .58
    # patín curvo de mecedora
    sil_parts.append(tubo([(x, .16, -.62), (x, .04, -.28), (x, .035, .14), (x, .11, .52), (x, .24, .68)], lambda a, t: .052 * (1 - .18 * np.abs(t - .5)), 7, 12, (1, 1), mad_o))
    # patas y apoyabrazos
    sil_parts.append(tubo([(x, .06, .34), (x, .56, .32), (x, .88, .30)], lambda a, t: .048 * (1 - .12 * t), 6, 6, (1, 1), mad))
    sil_parts.append(tubo([(x, .07, -.32), (x, .56, -.35), (x, 1.15, -.46), (x, 1.62, -.56)], lambda a, t: .052 * (1 - .22 * t), 7, 10, (1, 1), mad))
    sil_parts.append(tubo([(x, .88, .32), (x * 1.04, .92, .02), (x, .94, -.40)], lambda a, t: .052 * (1 - .1 * np.abs(t - .5)), 6, 8, (1, 1), mad))
# travesaños y arco superior del respaldo
for y0, z0 in ((.54, .32), (.54, -.34)):
    sil_parts.append(tubo([(-.58, y0, z0), (0, y0, z0 + (.04 if z0 > 0 else 0)), (.58, y0, z0)], lambda a, t: .048 + 0 * t, 6, 6, (1, 1), mad))
sil_parts.append(tubo([(-.58, 1.60, -.56), (-.32, 1.78, -.60), (0, 1.84, -.61), (.32, 1.78, -.60), (.58, 1.60, -.56)], lambda a, t: .050 + 0 * t, 6, 10, (1, 1), mad))
for i in range(4):
    u = (i - 1.5) * .27
    top = 1.81 - abs(u) * .28
    sil_parts.append(tubo([(u, .58, -.35), (u * 1.02, 1.15, -.48), (u, top, -.59)], lambda a, t: .028 + 0 * t, 5, 6, (1, 1), mad))
# almohadón de asiento y respaldo tejido
def calm(a, t, P):
    cuad = ((np.sin(P[:, 0] * 18) * np.sin(P[:, 2] * 18)) > 0).astype(np.float32)
    return m3(lin("#7b4687"), lin("#a36aa8"), cuad * .55) * (.9 + .18 * ruido(P, 26)[:, None])


sil_parts.append(esfera((0, .62, .01), .54, .14, .44, 18, 10, calm))
sil_parts.append(esfera((0, 1.02, -.34), .42, .30, .14, 14, 9, lambda a, t, P: m3(lin("#e8d4b0"), lin("#9e62a6"), suave(.3, .7, np.sin(P[:, 0] * 12) * .5 + .5) * .55)))
pieza("sillon", sil_parts, .6, piso=0., fondo=.32)

# ---------- 7. mantita (alfombra/mantita tejida a cuadros con flequitos) ----------
man_parts = []
def cman(a, t, P):
    x, z = P[:, 0], P[:, 2]
    s1 = (np.abs(np.sin(x * 6.5)) < .22)
    s2 = (np.abs(np.sin(z * 6.5)) < .22)
    c = m3(lin("#c95a38"), lin("#f0d8a8"), s1.astype(np.float32) * .7)
    c = m3(c, lin("#e5ab3e"), s2.astype(np.float32) * .55)
    borde = (np.abs(x) > 1.12) | (np.abs(z) > .78)
    c = m3(c, lin("#7a2d1b"), borde.astype(np.float32) * .7)
    return c * (.9 + .16 * np.sin(x * 60 + z * 55)[:, None])


def fman(a, t):
    x = (a - .5) * 2.5
    z = (t - .5) * 1.82
    b = np.sin(a * np.pi) * np.sin(t * np.pi)
    y = .028 + .022 * np.sin(x * 3.1 + z * 2.2) * b + .018 * (1 - b) * np.sin(x * 9 + z * 7) ** 2
    return x, y, z


man_parts.append((hoja_param(fman, 20, 14, False, (1, 1), cman), "arriba"))
for sx in (-1, 1):
    for i in range(9):
        z = (i / 8 - .5) * 1.66
        x0 = sx * 1.24
        man_parts.append(tubo([(x0, .028, z), (x0 + sx * .10, .016, z + .02 * np.sin(i * 2)), (x0 + sx * .16, .012, z - .02 * np.cos(i))], lambda a, t: .012 * (1 - .2 * t), 4, 3, (1, 1), cm("#edd7a8", 1, .12)))
pieza("mantita", man_parts, .35, piso=0., fondo=.42)

# ---------- 8. repisa_hogar (repisa curva con soportes y 2 frasquitos + taza de bellota) ----------
rep_parts = []
rep_parts.append(hoja_param(lambda a, t: ((a - .5) * 1.72, .05 * np.sin(t * np.pi), t * .56), 14, 6, False, (1, 1), cm("#7a4d28", 1, .18)))
rep_parts.append(hoja_param(lambda a, t: ((a - .5) * 1.72, -.09 * t, .56 * np.ones_like(a) - .02 * t), 14, 2, False, (1, 1), cm("#5a361a", 1, .18)))
for sx in (-1, 1):
    x = sx * .58
    rep_parts.append(tubo([(x, -.42, .02), (x, -.24, .22), (x, -.04, .46)], lambda a, t: .048 * (1 - .15 * t), 6, 6, (1, 1), cm("#4d2e16", 1, .18)))
# frasco de miel
rep_parts.append(perfil([(.002, .02), (.13, .02), (.16, .10), (.16, .28), (.12, .36), (.095, .40), (.105, .44), (.002, .44)], 14, 1, None, lambda a, t, P: m3(lin("#f0a626"), lin("#ffe082"), .3 + .7 * suave(.1, .35, P[:, 1]))))
rep_parts.append(perfil([(.085, .43), (.095, .52), (.002, .52)], 10, 1, None, cm("#9e7242", 1, .14)).__class__ and perfil([(.085, .43), (.095, .52), (.002, .52)], 10, 1, None, cm("#9e7242", 1, .14)))
# mover frasco de miel a la izquierda
rep_parts[-2] = (rep_parts[-2][0] + v3(-.42, 0, .28), *rep_parts[-2][1:])
rep_parts[-1] = (rep_parts[-1][0] + v3(-.42, 0, .28), *rep_parts[-1][1:])
# frasquito de bayas a la derecha
j2 = perfil([(.002, .02), (.11, .02), (.135, .10), (.135, .24), (.10, .30), (.085, .34), (.002, .34)], 12, 1, None, cm("#c82e3b", 1, .14))
c2 = perfil([(.075, .33), (.085, .41), (.002, .41)], 10, 1, None, cm("#9e7242", 1, .14))
rep_parts.append((j2[0] + v3(.42, 0, .26), *j2[1:]))
rep_parts.append((c2[0] + v3(.42, 0, .26), *c2[1:]))
# tacita de bellota en el centro
tz = perfil([(.002, .02), (.09, .02), (.13, .08), (.135, .18), (.115, .19), (.09, .06)], 12, 1, None, cm("#8a5428", 1, .16))
rep_parts.append((tz[0] + v3(.02, 0, .30), *tz[1:]))
pieza("repisa_hogar", rep_parts, .35, fondo=.35)

# ---------- 9. collar (collarcito de gato con cascabel dorado, centrado en el cuello) ----------
col_parts = []
def fcol(a, t):
    u = a * TAU
    v = t * TAU
    R = .345
    r = .044
    cx, cz = np.sin(u) * (R + r * np.cos(v)), np.cos(u) * (R + r * np.cos(v))
    cy = r * np.sin(v) * 1.15
    return cx, cy, cz


col_parts.append((hoja_param(fcol, 24, 10, True, (1, 1), cm("#d9d5cc", 1, .1)), "fuera"))
col_parts.append(esfera((0, -.12, .39), .088, .088, .082, 12, 8, lambda a, t, P: m3(lin("#b87d1a"), lin("#ffd86b"), suave(-.18, -.06, P[:, 1]))))
col_parts.append(tubo([(0, -.04, .37), (0, -.01, .39), (0, -.04, .34)], lambda a, t: .018 + 0 * t, 5, 4, (1, 1), cm("#d9a838", 1, .08)))
pieza("collar", col_parts, .25, fondo=.4)
print("Listo: 10 piezas en", DESTINO)
