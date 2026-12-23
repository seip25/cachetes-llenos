"""Halcón y águila: cuerpo esculpido y alas armadas pluma por pluma, cada una siguiendo a su hueso."""
lin = lambda h: (lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255).astype(np.float32)
m = lambda a, b, t: a + (b - a) * np.asarray(t)[..., None]
H = {"cuerpo": ("", (0, 0, 0)), "cabeza": ("cuerpo", (0, .16, .95)), "garras": ("cuerpo", (0, -.3, -.15)), "timon": ("cuerpo", (0, .02, -1.25))}
for l, t in ((-1, "I"), (1, "D")): H.update({"ala" + t: ("cuerpo", (l * .28, .17, .35)), "punta" + t: ("ala" + t, (l * 2.35, .17, .62))})
NOM = list(H)
c = Cuerpo((-2.9, -1.25, -1.75), (2.9, .72, 1.95), .026)
c.mas(elipsoide((0, .02, .2), (.40, .39, .72)), "cuerpo"); c.mas(elipsoide((0, .0, -.45), (.32, .28, .72)), "cuerpo", .2); c.mas(elipsoide((0, .02, -1.1), (.2, .12, .4)), "cuerpo", .15)
c.mas(cono((0, .1, .7), (0, .2, 1.05), .31, .25), "cuerpo", .2); c.mas(elipsoide((0, .25, 1.18), (.225, .215, .27)), "cabeza", .1)
c.mas(cono((0, .22, 1.36), (0, .2, 1.50), .09, .068), "cabeza", .04); c.mas(cono((0, .2, 1.5), (0, .11, 1.585), .064, .026), "cabeza", .03); c.mas(cono((0, .11, 1.585), (0, .035, 1.575), .026, .008), "cabeza", .015)
def lado(l, t):
    c.mas(elipsoide((l * .13, .345, 1.27), (.075, .035, .13), rot(0, l * .25, -l * .3)), "cabeza", .04)
    c.mas(cono((l * .2, .16, .35), (l * 1.15, .19, .72), .17, .105), "ala" + t, .12); c.mas(cono((l * 1.15, .19, .72), (l * 2.35, .17, .62), .105, .07), "ala" + t, .06); c.mas(cono((l * 2.35, .17, .62), (l * 3.1, .15, .3), .07, .025), "punta" + t, .04)
    c.mas(elipsoide((l * .2, -.26, -.2), (.15, .26, .22), rot(.35)), "garras", .1); c.mas(cono((l * .2, -.45, -.25), (l * .2, -.84, -.12), .062, .05), "garras", .06)
    for a, g in ((-.5, .3), (0, .34), (.5, .3), (3.14, .24)):
        dx, dz = np.sin(a) * g, np.cos(a) * g; A = (l * .2, -.86, -.1); M = (l * .2 + dx * .62, -.86, -.1 + dz * .62); Z = (l * .2 + dx, -.95, -.1 + dz); U = (l * .2 + dx * 1.18, -1.08, -.1 + dz * 1.12)
        c.mas(cono(A, M, .046, .04), "garras", .02); c.mas(cono(M, Z, .04, .034), "garras", .01); c.mas(cono(Z, U, .03, .006), "garras", .006)
c.par(lado); c.par(lambda l, t: c.menos(elipsoide((l * .172, .275, 1.29), (.06, .058, .06)), .015))
c.lo = c.lo
ob = c.malla("Halcon", 9000); desplegar(ob)
P, UV, I, _ = leer_malla(ob); N = c.normales(P); AO = c.oclusion(P, N, .25); J, W = c.pesos(P, NOM, .05); x, y, z = P.T; ax = np.abs(x)
n1 = fbm(P, 6, 3); esfera = lambda p, r0, r1: 1 - suave(r0, r1, np.linalg.norm(P - v3(*p), axis=1))
arriba, abajo = lin("#5f3f25"), lin("#e9d8b8"); w = suave(-.12, .22, N[:, 1] + (n1 - .5) * .35); C = m(np.tile(abajo, (len(P), 1)), arriba, w)
# motas del pecho en hileras, como gotas
u, v = np.arctan2(x, -y) * 5.2, z * 7.5; fi = np.floor(v); u = u + (fi % 2) * .5; du, dv = u - np.round(u), v - fi - .5
gota = suave(.30, .17, np.hypot(du * 1.25, dv * .8 + np.abs(du) * .3)) * (1 - w) * (z < .95) * (y > -.42); C = m(C, lin("#6b4527"), gota * .85)
esc = np.abs(np.sin(z * 16 + np.sin(np.arctan2(x, y) * 14) * .8)); C = m(C, lin("#a67c4e"), suave(.75, 1, esc) * w * .45)
cab = suave(.98, 1.12, z); C = m(C, lin("#4b2f1c"), cab * suave(.12, .3, y)); C = m(C, lin("#efe2c6"), cab * suave(.17, .05, y) * .9)
for l in (-1, 1): C = m(C, lin("#2c1a10"), suave(.05, .025, np.abs(ax - .15 - (.24 - y) * .1)) * suave(.27, .22, y) * suave(.0, .08, y) * suave(1.1, 1.2, z) * .9); C = m(C, lin("#d9a53a"), esfera((l * .172, .275, 1.29), .066, .082) * .9)
pico = suave(1.40, 1.44, z); C = m(C, lin("#d8a63c"), pico); C = m(C, lin("#23262b"), suave(1.485, 1.515, z)); C = m(C, lin("#d7a035"), suave(-.47, -.53, y)); C = m(C, lin("#15120f"), suave(-.93, -.97, y))
C = C * (.9 + .22 * n1[:, None]) * (.45 + .55 * AO[:, None])
F = np.stack([x * .4, x * 0 - .1, x * 0 - 1], 1); F -= (F * N).sum(1, keepdims=True) * N; F /= np.maximum(np.linalg.norm(F, axis=1, keepdims=True), 1e-5)
L = np.where(z > 1.36, .03, .5) * np.where(y < -.44, .03, 1.); L = mezcla(L, .04, np.maximum(esfera((-.172, .275, 1.29), .07, .12), esfera((.172, .275, 1.29), .07, .12))); L = mezcla(L, .3, cab * (z < 1.36))
guardar("halcon", {"huesos": [[h, H[h][0], list(map(float, H[h][1]))] for h in NOM], "pelo": .1, "ojo": [.158, .275, 1.285]}, P=P, N=N, UV=UV, I=I, C=C, L=L, F=F, J=J, W=W)

# ---------- plumas ----------
# UV: u cruza la pluma, v va del cañón (1) a la punta (0). La cara de arriba usa la mitad izquierda de la textura y la de abajo, la derecha.
T = dict(P=[], N=[], UV=[], C=[], J=[], W=[], I=[]); rg = np.random.default_rng(3)
def pluma(raiz, d, largo, ancho, tipo, hueso, tono, arco=.06, lado=1, torsion=0., pesos=None):
    """tipo 0 remera, 1 secundaria, 2 cobertera, 3 timonera"""
    raiz = v3(*raiz); d = v3(*d); d /= np.linalg.norm(d); up = v3(0, 1, 0); sx = np.cross(up, d); sx /= np.linalg.norm(sx); up = np.cross(d, sx); s2 = sx * np.cos(torsion) + up * np.sin(torsion); u2 = np.cross(d, s2); seg = 5 if tipo != 2 else 3
    for cara in (0, 1):
        o = len(T["P"])
        for i in range(seg + 1):
            t = i / seg; q = raiz + d * largo * t - up * largo * arco * t * t + lado * s2 * largo * (.05 if tipo == 0 else .02) * -t * t
            for s in (-1, 0, 1):
                T["P"].append(q + s2 * ancho * .5 * s + u2 * ((.02 if s == 0 else 0) - cara * .004)); n = u2 * (1 - 2 * cara) + s2 * s * .35 * (1 - 2 * cara); T["N"].append(n / np.linalg.norm(n))
                T["UV"].append((((s * lado * .97 + 1) * .5 * .25 + tipo * .25), (1 - t) * .5 * .985 + .0035 + (.5 if cara == 0 else 0))); T["C"].append(tono[cara] * (.72 + .28 * min(1, t * 2.2 + .25)))
                p = pesos or [(hueso, 1.)]; T["J"].append([NOM.index(a) for a, _ in p] + [0] * (4 - len(p))); T["W"].append([b for _, b in p] + [0] * (4 - len(p)))
        for i in range(seg):
            for k in (0, 1):
                a = o + i * 3 + k; q = [a, a + 1, a + 3, a + 3, a + 1, a + 4]; T["I"] += q if cara else q[::-1]
blanco = np.ones(3, np.float32)
for l, t in ((-1, "I"), (1, "D")):
    ala, pun = "ala" + t, "punta" + t; br = lambda: [blanco * rg.uniform(.85, 1.12)] * 2
    borde = lambda u: (np.interp(u, [0, .45, 1], [.28, 1.15, 2.35]), np.interp(u, [0, .45, 1], [.28, .66, .55]))
    for i in range(15):          # secundarias
        u = i / 14; bx, bz = borde(u); pluma((l * bx, .15 - .004 * (i % 2), bz - .12), (l * mezcla(-.02, .2, u), -.02, -1), mezcla(1.25, 1.5, u) * rg.uniform(.97, 1.03), .30, 1, ala, br(), .05, l)
    for i in range(10):          # primarias, abiertas como dedos
        u = i / 9; an = mezcla(.2, 1.42, u ** .85); lar = np.interp(u, [0, .5, .8, 1], [1.55, 2.1, 2.25, 1.95]); bx, bz = mezcla(2.35, 3.1, u), mezcla(.52, .28, u); f = min(1, u * 3)
        pluma((l * bx, .15 + .005 * i, bz), (l * np.sin(an), .03 + .07 * u, -np.cos(an)), lar, mezcla(.3, .23, u), 0, pun, br(), -.05, l, l * .12, [(pun, f), (ala, 1 - f)] if f < 1 else None)
    for fila, (n, lar, an, atras, alto) in enumerate([(17, .78, .25, .02, .035), (20, .5, .2, .16, .06), (24, .32, .16, .28, .085)]):   # coberteras en tres hileras
        for i in range(n):
            u = (i + .5 * (fila % 2)) / (n - 1); X = mezcla(.24, 3.05, min(u, 1)); Z = np.interp(X, [.24, 1.15, 2.35, 3.1], [.3, .72, .6, .28]); a = np.interp(X, [.24, 2.2, 3.1], [.0, .2, 1.15]); f = float(suave(2.15, 2.6, X))
            for piso in (1, -1): pluma((l * X, .16 + alto * piso * .9, Z - .02 + atras * .55), (l * np.sin(a), -.06 * piso, -np.cos(a)), lar * rg.uniform(.94, 1.06), an, 2, ala, [blanco * rg.uniform(.8, 1.1) * (.86 if fila == 0 else 1)] * 2, .05 * piso, l, 0, [(pun, f), (ala, 1 - f)] if 0 < f else None)
for i in range(12):              # cola en abanico
    u = (i - 5.5) / 5.5; pluma((u * .13, .03 - .004 * abs(i - 5.5), -1.2), (np.sin(u * .42), .0, -np.cos(u * .42)), 1.75 - .1 * abs(u), .27, 3, "timon", [blanco * rg.uniform(.92, 1.08)] * 2, .02, 1 if u > 0 else -1)
p, n, q = np.array(T["P"]), np.array(T["N"]), np.array(T["I"]).reshape(-1, 3)      # cada cara mira hacia donde dice su normal
g = np.cross(p[q[:, 1]] - p[q[:, 0]], p[q[:, 2]] - p[q[:, 0]]); mal = (g * n[q].sum(1)).sum(1) < 0; q[mal] = q[mal][:, ::-1]; T["I"] = q.reshape(-1)
guardar("halcon_plumas", {}, **{k: np.array(v, np.uint32 if k in ("I", "J") else np.float32) for k, v in T.items()})
ob.rotation_euler = (np.pi / 2, 0, 0)
