"""Detalles del bosque: tocón, raíces a la vista, bellota, ramito de bayas, hongos de tronco y farol.

Cada pieza es una suma de superficies con su UV prolija (la corteza corre a lo largo, sin costuras a la vista) y la
oclusión se calcula tirando rayos dentro de Blender. Arriba es +Y y las medidas son las del juego (1 = 20 cm).
"""
from mathutils.bvhtree import BVHTree
from mathutils import Vector
TAU = np.pi * 2
lin = lambda h: (lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255).astype(np.float32)
m3 = lambda a, b, t: a + (b - a) * np.asarray(t, np.float32)[..., None]


def hoja_param(f, nu, nv, cierra=True, uv=(1, 1), color=None):
    """superficie f(a, t) con a en vueltas 0..1 y t 0..1. Si cierra, la última columna repite a la primera: así la UV no se rompe"""
    a, t = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); P = np.stack(f(a, t), -1).reshape(-1, 3).astype(np.float32)
    if cierra: P = P.reshape(nv + 1, nu + 1, 3); P[:, -1] = P[:, 0]; P = P.reshape(-1, 3)
    k = np.arange(nv)[:, None] * (nu + 1) + np.arange(nu); I = np.stack([k, k + nu + 1, k + 1, k + 1, k + nu + 1, k + nu + 2], -1).reshape(-1, 3)
    UV = np.stack([a * uv[0], t * uv[1]], -1).reshape(-1, 2).astype(np.float32); C = np.ones_like(P) if color is None else np.broadcast_to(color(a.ravel(), t.ravel(), P), P.shape).astype(np.float32); return P, UV, I, C


def tubo(pts, rad, nu, nv, uv=(1, 1), color=None):
    """tubo que sigue una curva suave; rad(a, t)"""
    q = np.array(pts, np.float64); n = len(q)
    def cr(t):
        x = np.clip(t, 0, 1) * (n - 1); i = np.minimum(x.astype(int), n - 2); u = (x - i)[..., None]; g = lambda j: q[np.clip(i + j, 0, n - 1)]
        return .5 * (2 * g(0) + (g(1) - g(-1)) * u + (2 * g(-1) - 5 * g(0) + 4 * g(1) - g(2)) * u ** 2 + (3 * g(0) - g(-1) - 3 * g(1) + g(2)) * u ** 3)
    def f(a, t):
        c = cr(t); d = cr(t + .01) - cr(t - .01); d /= np.linalg.norm(d, axis=-1, keepdims=True); r = np.cross(d, np.where(np.abs(d[..., 1:2]) > .9, [[1., 0, 0]], [[0, 1., 0]])); r /= np.linalg.norm(r, axis=-1, keepdims=True); s = np.cross(r, d); g = (np.cos(a * TAU)[..., None] * r + np.sin(a * TAU)[..., None] * s) * rad(a, t)[..., None]; v = c + g; return v[..., 0], v[..., 1], v[..., 2]
    return hoja_param(f, nu, nv, True, uv, color)


def perfil(ps, nu, sub=1, acanala=None, color=None, tapa=False):
    """torno: lista de (radio, altura)"""
    q = np.array(ps, np.float64); x = np.linspace(0, len(q) - 1, (len(q) - 1) * sub + 1); r, y = np.interp(x, range(len(q)), q[:, 0]), np.interp(x, range(len(q)), q[:, 1]); n = len(x) - 1
    def f(a, t):
        i = np.rint(t * n).astype(int); R = r[i] * (1 if acanala is None else acanala(a, y[i])); return np.cos(-a * TAU) * R, y[i], np.sin(-a * TAU) * R
    return hoja_param(f, nu, n, True, (1, 1), color)


def mira(p, modo="fuera"):
    """orienta las caras: fuera (de su propio centro), arriba o abajo. El juego no dibuja el revés"""
    P, UV, I, C = p; f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); g = P[I].mean(1) - P.mean(0)
    if modo == "fuera": s = np.sum((g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)) * f)
    elif modo == "eje": g[:, 1] = 0; s = np.sum(g * f)
    else: s = f[:, 1].sum() * (1 if modo == "arriba" else -1)
    return (P, UV, I if s > 0 else I[:, ::-1], C)


def junta(L):
    o = 0; R = [[], [], [], []]
    for P, UV, I, C in L: R[0].append(P); R[1].append(UV); R[2].append(I + o); R[3].append(C); o += len(P)
    return [np.concatenate(r) for r in R]


def normales(P, I):
    f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); _, inv = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True); inv = inv.reshape(-1); n = np.zeros((inv.max() + 1, 3))
    for k in range(3): np.add.at(n, inv[I[:, k]], f)
    n = n[inv]; return (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).astype(np.float32)


def sombra(P, N, I, alcance, rayos=40, piso=None):
    """oclusión por rayos: cuánto cielo ve cada vértice"""
    V, T = P.tolist(), I.tolist()
    if piso is not None: k = len(V); g = 60.; V += [[-g, piso, -g], [g, piso, -g], [g, piso, g], [-g, piso, g]]; T += [[k, k + 2, k + 1], [k, k + 3, k + 2]]
    b = BVHTree.FromPolygons(V, T, epsilon=0.); i = np.arange(rayos) + .5; z = np.sqrt(1 - i / rayos); r = np.sqrt(i / rayos); w = i * 2.39996; D = np.stack([np.cos(w) * r, np.sin(w) * r, z], -1); o = np.empty(len(P), np.float32)
    for j, (p, n) in enumerate(zip(P, N)):
        u = np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(n, u); s = 0
        for d in D[:, :1] * u + D[:, 1:2] * v + D[:, 2:] * n:
            h = b.ray_cast(Vector(p + n * .004), Vector(d), alcance)[3]; s += 1 if h is None else (h / alcance) ** 2
        o[j] = s / rayos
    return o


def pieza(nombre, partes, alcance, material, piso=None, fondo=.35, liso=1.):
    P, UV, I, C = junta([mira(*p) if len(p) == 2 else mira(p) for p in partes]); N = normales(P, I); ao = sombra(P, N, I, alcance, piso=piso); C = C * (fondo + (1 - fondo) * ao[:, None])
    guardar(nombre, {}, P=P, N=N, UV=UV, I=I.reshape(-1).astype(np.uint32), C=C.astype(np.float32))
    ob = objeto(nombre.capitalize(), P, I.tolist()); me = ob.data; u = me.uv_layers.new(name="UV"); u.data.foreach_set("uv", UV[I.reshape(-1)].reshape(-1)); c = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); c.data.foreach_set("color", np.column_stack([C, np.ones(len(C))]).astype(np.float32).reshape(-1)); me.shade_smooth()
    mt = bpy.data.materials.get(material[0]) or bpy.data.materials.new(material[0]); mt.use_nodes = True; nt = mt.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); at = next((n for n in nt.nodes if n.type == "VERTEX_COLOR"), None) or nt.nodes.new("ShaderNodeVertexColor"); at.layer_name = "Color"; nt.links.new(at.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value, bs.inputs["Metallic"].default_value = material[1:]
    me.materials.append(mt); ob.rotation_euler = (np.pi / 2, 0, 0); print("   ", nombre, len(I), "triángulos"); return ob


rz = lambda *a: fbm(np.stack(np.broadcast_arrays(*a), -1), 1., 3)
# ---------- tocón: radio 1,6 y alto 1,75 como su choque; raíces que se abren y corteza más alta que la madera ----------
def _toc(a, t):
    w = a * TAU; y = -.4 + 2.15 * t; g = np.exp(-np.maximum(y + .1, 0) * 2.3); lob = np.clip(np.cos(w * 2.5 + 1.1 + .5 * np.sin(w)), 0, 1) ** 2.2
    r = 1.5 * (1 + g * (.14 + .40 * lob)) + .1 * (rz(np.cos(w) * 2.2 + 5, y * .9, np.sin(w) * 2.2) - .5) + .035 * np.sin(w * 17 + 3 * np.sin(y * 2)); return w, y, r
def borde(w): return 1.74 + .07 * rz(np.cos(w) * 3 + 9, w * 0, np.sin(w) * 3) + .30 * np.exp(-((w - 1.3) / .3) ** 2) * (.55 + .45 * np.sin(w * 37)) + .12 * np.exp(-((w - 4.1) / .35) ** 2)
def f1(a, t): w, y, r = _toc(a, t); y = np.where(t > .9, y + (borde(w) - 1.75) * (t - .9) * 10, y); return np.cos(-w) * r, y, np.sin(-w) * r
def f2(a, t):
    w, _, r = _toc(a, np.ones_like(a)); r = r - .03 - .12 * np.minimum(t * 1.6, 1); y = borde(w) + .02 - .02 * t; y = np.where(t > .6, 1.70, y); return np.cos(-w) * r, y, np.sin(-w) * r
pieza("tocon", [(hoja_param(f1, 60, 14, True, (2, .62)), "eje"), (hoja_param(f2, 60, 3, True, (2, .06), lambda a, t, P: m3(v3(1.5, 1.3, 1.05), v3(.6, .5, .4), t)), "arriba")], 1.6, ("corteza", .95, 0), piso=0., fondo=.3)
# ---------- raíz que asoma y se vuelve a hundir, con una horqueta; sale hacia +X ----------
rug = lambda a, t: 1 + .16 * np.sin(a * TAU * 3 + t * 9) + .3 * (rz(a * 0 + np.cos(a * TAU) * 1.5 + 3, t * 7, np.sin(a * TAU) * 1.5) - .5)
pieza("raiz", [tubo([(-.5, .5, 0), (.25, .30, .02), (1., .16, .16), (1.8, .20, -.10), (2.6, .02, .14), (3.4, -.35, .05)], lambda a, t: (.40 * (1 - t) ** 1.2 + .07) * rug(a, t), 9, 13, (1, 1.5)), tubo([(.9, .14, .12), (1.4, .13, .55), (2., .05, .85), (2.6, -.25, 1.2)], lambda a, t: (.15 * (1 - t) + .04) * rug(a, t), 7, 7, (.6, .8))], .9, ("corteza", .95, 0), piso=0., fondo=.32)
# ---------- bellota: cáscara con vetas y brillo, capuchón de escamas encimadas ----------
nu = [(.002, -.40), (.012, -.375), (.022, -.352), (.052, -.328), (.115, -.272), (.168, -.195), (.202, -.10), (.214, .0), (.208, .08), (.17, .15)]
def cnuez(a, t, P): y = P[:, 1]; v = .78 + .3 * fbm(np.stack([np.cos(a * TAU) * 9, y * 1.2, np.sin(a * TAU) * 9], -1), 1., 3) + .1 * np.sin(a * TAU * 23); c = m3(lin("#7d3f14"), lin("#a8672a"), suave(.0, .09, y)); c = m3(c, lin("#5a2a0d"), suave(-.2, -.33, y)); return m3(c, lin("#2a1608"), suave(-.335, -.36, y)) * v[:, None] * 1.15
def esc(a, t):
    fi = .02 + t * (np.pi * .56); fila = fi / .2; i = np.floor(fila); u = fila - i; n = np.maximum(np.round(15 * np.sin(np.clip((i + .5) * .2, .1, 1.57))), 5); w = a * n + (i % 2) * .5; x = np.abs(w - np.floor(w) - .5) * 2; pu = np.clip(1 - (x ** 2 + np.clip(u - .35, 0, 1) ** 2 * 1.6), 0, 1); return fi, pu * (.35 + .65 * u)
def fcap(a, t): fi, h = esc(a, t); e = 1 + .10 * h * np.clip(fi * 3, 0, 1); return np.cos(-a * TAU) * np.sin(fi) * .262 * e, .075 + np.cos(fi) * .195 * e, np.sin(-a * TAU) * np.sin(fi) * .262 * e
def ccap(a, t, P): _, h = esc(a, t); return m3(lin("#3a2413"), lin("#9a744a"), h ** .8) * (.8 + .4 * ruido(P, 40)[:, None])
pieza("bellota", [perfil(nu, 24, 1, None, cnuez), hoja_param(fcap, 60, 14, True, (1, 1), ccap), (hoja_param(lambda a, t: (np.cos(-a * TAU) * (.255 - .07 * t), .062 - .012 * t, np.sin(-a * TAU) * (.255 - .07 * t)), 24, 1, True, (1, 1), lambda a, t, P: lin("#3a2413")), "abajo"), tubo([(0, .25, 0), (.008, .33, .012), (.045, .41, .02)], lambda a, t: .028 * (1 - .3 * t) * (1 + .5 * (t > .95)), 6, 4, (1, 1), lambda a, t, P: lin("#5c4327"))], .22, ("cascara", .38, 0), fondo=.3)
# ---------- ramito de bayas que cuelga ----------
def baya(c, r):
    def col(a, t, P): b = m3(lin("#a3121c"), lin("#d8372c"), np.clip(P[:, 1] * 0 + (1 - t) * .8, 0, 1)); return m3(b, lin("#1d0b08"), t > .93)
    return hoja_param(lambda a, t: (c[0] + np.cos(-a * TAU) * np.sin(t * np.pi) * r, c[1] + np.cos(t * np.pi) * r * 1.08, c[2] + np.sin(-a * TAU) * np.sin(t * np.pi) * r), 9, 6, True, (1, 1), col)
def hojita(o, ang, l, w, cae):
    def f(a, t): x = (a - .5) * 2; k = np.sin(np.pi * t ** .8) ** .8 * w; X, Y, Z = t * l, -cae * t * t + np.abs(x) * k * .35, x * k; return o[0] + np.cos(ang) * X - np.sin(ang) * Z, o[1] + Y, o[2] + np.sin(ang) * X + np.cos(ang) * Z
    return hoja_param(f, 2, 4, False, (1, 1), lambda a, t, P: m3(lin("#4c6a22"), lin("#8d9a3a"), t) * np.where(np.abs(a - .5) < .1, 1.25, 1.)[:, None])
B = [((.05, -.28, .02), .068), ((-.07, -.33, .05), .062), ((.0, -.42, -.03), .07), ((-.04, -.22, -.07), .058), ((.10, -.38, -.06), .06), ((.02, -.50, .04), .055)]
verde = lambda a, t, P: m3(lin("#6b5a2c"), lin("#7d8a3a"), t)
pieza("racimo", [tubo([(-.12, .12, 0), (0, .05, 0), (.01, -.12, 0), (.0, -.36, .0)], lambda a, t: .016 * (1 - .5 * t), 4, 5, (1, 1), verde)] + [tubo([(0, c[1] * .55, 0), (c[0] * .7, c[1] * .75, c[2] * .7), (c[0], c[1] + r, c[2])], lambda a, t: .007 + 0 * t, 3, 2, (1, 1), verde) for c, r in B] + [baya(c, r) for c, r in B] + [((h[0] - v3(0, .004 * (m == "abajo"), 0), *h[1:]), m) for h in (hojita((-.02, .06, 0), .4, .30, .085, .12), hojita((-.05, .08, 0), 2.6, .34, .095, .1), hojita((0, .03, 0), 4.6, .26, .075, .14)) for m in ("arriba", "abajo")], .3, ("baya", .3, 0), fondo=.4)
# ---------- hongos en repisa: salen del tronco hacia +X ----------
def repisa(y, z, r, g):
    """una sola piel: sale por arriba, da la vuelta en el borde redondeado y vuelve por abajo"""
    PX = [0, .25, .5, .72, .88, .97, 1., .975, .85, .5, 0]; PY = [1., .95, .80, .58, .34, .14, .0, -.12, -.20, -.42, -.75]
    def f(a, t):
        w = (a - .5) * np.pi; k = np.interp(t, np.linspace(0, 1, 11), PX); R = r * k * (1 + k * (.07 * np.sin(w * 5 + y * 9) + .035 * np.sin(w * 11 + z * 20))); return np.cos(w) * R - .05, y + g * np.interp(t, np.linspace(0, 1, 11), PY) + .02 * k * np.sin(w * 4 + y * 5), z + np.sin(w) * R * 1.12
    def col(a, t, P):
        c = m3(lin("#5f3519"), lin("#b27c42"), np.clip(.5 + .5 * np.sin(np.interp(t, np.linspace(0, 1, 11), PX) * 17 + 2.5 * ruido(P, 9)), 0, 1)); c = m3(c, lin("#e6cf9f"), suave(.42, .54, t)); return m3(c, lin("#b99a6b"), suave(.68, .8, t)) * (.85 + .3 * ruido(P, 30))[:, None]
    return [hoja_param(f, 16, 10, False, (1, 1), col)]


pieza("repisa", [(p, "eje") for p in repisa(0, 0, .36, .11) + repisa(.27, .14, .28, .09) + repisa(.49, -.08, .20, .07) + repisa(-.22, -.18, .22, .08)], .5, ("hongo", .7, 0), fondo=.35)
# ---------- farol: columna acanalada con hojas en la base, brazos y linterna de seis vidrios ----------
hi, br, vi = lin("#262b27"), lin("#4a4f43"), lin("#ffe2a0"); cm = lambda c: lambda a, t, P: c * (.85 + .3 * ruido(P, 6)[:, None]); L = [
    perfil([(0, 0), (.80, 0), (.80, .16), (.74, .24), (.60, .30), (.60, .42), (.52, .50)], 8, 1, None, cm(hi)), perfil([(.52, .50), (.47, .8), (.40, 1.15), (.34, 1.45), (.40, 1.56), (.42, 1.66), (.36, 1.76), (.24, 1.84)], 18, 1, lambda a, y: 1 + .07 * np.cos(a * TAU * 6), cm(br)),
    perfil([(.235, 1.84), (.225, 3.6), (.31, 3.68), (.31, 3.84), (.21, 3.92), (.18, 8.8), (.24, 8.88), (.24, 9.02), (.175, 9.1), (.15, 13.6)], 24, 1, lambda a, y: np.where((y > 3.6) & (y < 3.9) | (y > 8.8) & (y < 9.06), 1, 1 + .085 * np.cos(a * TAU * 12)), cm(hi)), perfil([(.15, 13.6), (.22, 13.72), (.22, 13.86), (.15, 13.96), (.17, 14.3), (.27, 14.42), (.27, 14.56), (.16, 14.68), (.24, 14.82), (.42, 14.94), (.54, 15.0), (.54, 15.08), (.44, 15.1)], 14, 1, None, cm(hi))]
for i in range(6):                                                                                                                    # hojas de la base, varillas, vidrios
    w = i / 6 * TAU; c, s = np.cos(w), np.sin(w); L.append(tubo([(c * .50, 15.05, s * .50), (c * .66, 15.8, s * .66), (c * .84, 16.6, s * .84)], lambda a, t: .042 + 0 * t, 4, 2, (1, 1), cm(hi)))
    L.append(hoja_param(lambda a, t, w=w: (np.cos(w + (a - .5) * .5 * np.sin(np.pi * np.clip(t, .08, .97))) * (.56 - .13 * t + .16 * t ** 5), .46 + .95 * t - .1 * t ** 6, np.sin(w + (a - .5) * .5 * np.sin(np.pi * np.clip(t, .08, .97))) * (.56 - .13 * t + .16 * t ** 5)), 2, 5, False, (1, 1), cm(br)))
L += [hoja_param(lambda a, t: (np.cos(-a * TAU) * (.47 + .33 * t), 15.08 + 1.5 * t, np.sin(-a * TAU) * (.47 + .33 * t)), 6, 1, True, (1, 1), lambda a, t, P: m3(vi, vi * .7, t)), perfil([(.86, 16.56), (1.14, 16.56), (1.14, 16.64), (1.05, 16.72), (.70, 17.06), (.36, 17.3), (.30, 17.46), (.19, 17.5), (.10, 17.62), (.15, 17.74), (.13, 17.86), (.03, 18.02), (.0, 18.16)], 12, 1, lambda a, y: 1 + .03 * np.cos(a * TAU * 6), cm(hi)), tubo([(-1.05, 14.12, 0), (0, 14.12, 0), (1.05, 14.12, 0)], lambda a, t: .05 + 0 * t, 6, 2, (1, 1), cm(hi))]
for x in (-1, 1):
    L.append(hoja_param(lambda a, t, x=x: (x * 1.09 + np.cos(-a * TAU) * np.sin(t * np.pi) * .1, 14.12 + np.cos(t * np.pi) * .1, np.sin(-a * TAU) * np.sin(t * np.pi) * .1), 8, 5, True, (1, 1), cm(br)))
    L.append(tubo([(x * .17, 13.2, 0), (x * .5, 13.35, 0), (x * .72, 13.75, 0), (x * .5, 13.98, 0), (x * .36, 13.8, 0), (x * .5, 13.68, 0)], lambda a, t: .035 * (1 - .4 * t), 5, 12, (1, 1), cm(br)))
pieza("farol", [(p, "eje") if len(p[0]) > 90 and i < 4 else p for i, p in enumerate(L)], .9, ("hierro", .5, .7), piso=0., fondo=.35)
