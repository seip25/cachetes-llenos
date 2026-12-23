"""Gatos y zorro: mismo esqueleto (el que mueve el juego), distinta anatomía y pelaje."""
lin = lambda h: (lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255).astype(np.float32)
m = lambda a, b, t: a + (b - a) * np.asarray(t)[..., None]


def esqueleto():
    H = {"cuerpo": ("", (0, 0, 0)), "cabeza": ("cuerpo", (0, 2.16, 1.72))}
    for n, (x, y, z) in enumerate([(-.27, 1.38, 1.02), (.27, 1.38, 1.02), (-.29, 1.4, -1.02), (.29, 1.4, -1.02)]):
        H["pata%d" % n] = ("cuerpo", (x, y, z)); H["cana%d" % n] = ("pata%d" % n, (x, y - .68, z))
    for i in range(7): H["cola%d" % i] = ("cola%d" % (i - 1) if i else "cuerpo", (0, 1.72, -1.5 - .36 * i))
    return H


def animal(nombre, zorro, colores, caras):
    H = esqueleto(); NOM = list(H)
    c = Cuerpo((-.8, -.03, -4.15), (.8, 3.25, 3.05), .0235)
    g = .92 if zorro else 1.
    c.mas(elipsoide((0, 1.50, -1.05), (.37 * g, .47, .62)), "cuerpo")
    c.mas(elipsoide((0, 1.53, -.3), (.34 * g, .40, .85)), "cuerpo", .25)
    c.mas(elipsoide((0, 1.47, .75), (.37 * g, .52, .72)), "cuerpo", .25)
    c.mas(elipsoide((0, 1.62, 1.18), (.3 * g, .42, .42)), "cuerpo", .2)
    c.mas(cono((0, 1.66, 1.2), (0, 2.08, 1.68), .36 * g, .29 * g), "cuerpo", .2)
    # cabeza
    if zorro:
        c.mas(elipsoide((0, 2.2, 1.86), (.36, .33, .38)), "cabeza", .12)
        c.mas(cono((0, 2.14, 2.1), (0, 2.03, 2.72), .215, .085), "cabeza", .14)
        c.mas(cono((0, 2.03, 2.05), (0, 1.94, 2.6), .13, .05), "cabeza", .05)
        c.mas(elipsoide((0, 2.05, 2.79), (.062, .05, .045)), "cabeza", .03)
    else:
        c.mas(elipsoide((0, 2.22, 1.86), (.41, .37, .40)), "cabeza", .12)
        c.mas(elipsoide((0, 2.13, 2.16), (.2, .155, .17)), "cabeza", .1)
        c.mas(cono((0, 2.33, 2.08), (0, 2.18, 2.29), .11, .07), "cabeza", .1)
        c.mas(elipsoide((0, 2.0, 2.15), (.12, .075, .13)), "cabeza", .06)
        c.mas(elipsoide((0, 2.165, 2.345), (.05, .034, .03)), "cabeza", .02)
    def cara(l, t):
        if zorro:
            c.mas(elipsoide((l * .24, 2.09, 1.85), (.17, .19, .22)), "cabeza", .12)
            c.mas(triangulo((l * .22, 2.44, 1.78), rot(-.05, l * .4, -l * .2), .185, .52, .3, .5), "cabeza", .06)
            c.mas(elipsoide((l * .15, 2.365, 2.07), (.125, .06, .15), rot(0, 0, l * .22)), "cabeza", .05)
        else:
            c.mas(elipsoide((l * .09, 2.115, 2.27), (.1, .078, .09)), "cabeza", .035)
            c.mas(elipsoide((l * .23, 2.1, 1.98), (.17, .17, .2)), "cabeza", .1)
            c.mas(triangulo((l * .24, 2.45, 1.80), rot(-.08, l * .4, -l * .24), .2, .43, .3, .5), "cabeza", .06)
            c.mas(elipsoide((l * .18, 2.405, 2.13), (.135, .055, .11), rot(0, 0, l * .02)), "cabeza", .05)
    c.par(cara)
    if zorro:
        c.par(lambda l, t: c.menos(triangulo((l * .236, 2.51, 1.86), rot(-.05, l * .4, -l * .2), .125, .38, .3, .5), .03))
        c.par(lambda l, t: c.menos(elipsoide((l * .195, 2.265, 2.135), (.082, .072, .09)), .03))
    else:
        c.par(lambda l, t: c.menos(triangulo((l * .258, 2.51, 1.88), rot(-.08, l * .4, -l * .24), .135, .3, .3, .5), .03))
        c.par(lambda l, t: c.menos(elipsoide((l * .195, 2.27, 2.195), (.09, .08, .09)), .03))
        c.menos(elipsoide((0, 2.065, 2.38), (.006, .045, .05)), .015)
    c.par(lambda l, t: c.menos(elipsoide((l * .022, (2.05 if zorro else 2.155), 2.83 if zorro else 2.37), (.012, .01, .02)), .008))
    # patas: hombro y codo hacia atrás adelante; rodilla y corvejón atrás
    k = .86 if zorro else 1.
    for n, l in ((0, -1), (1, 1)):
        a, b = "pata%d" % n, "cana%d" % n; x = l * .25
        c.mas(elipsoide((l * .24, 1.42, 1.02), (.17, .40, .27), rot(.25)), a, .14)
        c.mas(cono((x, 1.2, 1.0), (x, .78, .93), .17 * k, .125 * k), a, .09); c.mas(cono((x, .8, .93), (x, .24, 1.03), .122 * k, .078 * k), b, .05)
        c.mas(cono((x, .24, 1.03), (x, .1, 1.07), .08 * k, .09 * k), b, .04); c.mas(elipsoide((x, .085, 1.13), (.115 * k, .085, .15)), b, .05)
        for i in range(4): c.mas(elipsoide((x + (i - 1.5) * .052 * k, .06, 1.245 - .012 * abs(i - 1.5)), (.036, .05, .062)), b, .018)
    for n, l in ((2, -1), (3, 1)):
        a, b = "pata%d" % n, "cana%d" % n; x = l * .27
        c.mas(elipsoide((l * .25, 1.32, -.98), (.19 * k, .46, .40), rot(-.35)), a, .16)
        c.mas(cono((x, 1.12, -.86), (x, .82, -.80), .22 * k, .15 * k), a, .1); c.mas(cono((x, .84, -.82), (x, .46, -1.22), .14 * k, .075 * k), b, .07)
        c.mas(cono((x, .46, -1.22), (x, .12, -1.06), .073 * k, .078 * k), b, .035); c.mas(elipsoide((x, .085, -.98), (.115 * k, .085, .17)), b, .05)
        for i in range(4): c.mas(elipsoide((x + (i - 1.5) * .052 * k, .058, -.845 - .012 * abs(i - 1.5)), (.036, .05, .062)), b, .018)
    RC = [.12, .11, .105, .1, .095, .085, .07, .02] if zorro else [.135, .115, .108, .104, .1, .095, .088, .05]
    for i in range(7): c.mas(cono((0, 1.72, -1.42 - .36 * i), (0, 1.72, -1.78 - .36 * i), RC[i], RC[i + 1]), "cola%d" % i, .1)
    ob = c.malla(nombre, caras); desplegar(ob)
    P, UV, I, _ = leer_malla(ob); N = c.normales(P); AO = c.oclusion(P, N, .4); J, W = c.pesos(P, NOM, .062)
    x, y, z = P.T; ax = np.abs(x); n1 = fbm(P, 3.2, 3); n2 = fbm(P, 9, 2, 5)
    esfera = lambda p, r0, r1: 1 - suave(r0, r1, np.linalg.norm(P - v3(*p), axis=1))
    abajo = suave(.05, -.55, N[:, 1] + (n1 - .5) * .4) * (y > .75) * (z > -1.4) * (z < 1.9); pecho = suave(.25, .8, N[:, 2]) * suave(.85, 1.25, z) * (z < 1.95) * (y > .95) * (y < 2.05) * (ax < .33)
    cola = suave(-1.5, -1.85, z); dorso = suave(.35, .95, N[:, 1] + (n1 - .5) * .5); pie = suave(.75, .2, y)
    oreja = suave(2.5, 2.62, y); denO = oreja * suave(.1, .5, N[:, 2]) * suave(.15, .08, np.abs(ax - .26 - (y - 2.55) * .15))
    ey = (.195, 2.265, 2.17) if zorro else (.195, 2.27, 2.21)
    boca = suave(.011, .004, np.abs(y - (2.062 + .035 * np.cos(np.minimum(ax, .16) / .16 * np.pi * 1.1)))) * (ax < .17) * (z > 2.18) + suave(.01, .004, ax) * (y > 2.09) * (y < 2.15) * (z > 2.3)
    ojos = np.maximum(esfera((-ey[0], ey[1], ey[2]), .1, .17), esfera(ey, .1, .17)); F0 = []
    morro = 2.72 if zorro else 2.29
    for tag, K in colores.items():
        base, osc, cla = lin(K["base"]), lin(K["osc"]), lin(K["cla"])
        C = m(base, base * .72, dorso * .8); C = m(C, base * 1.18, suave(.3, -.1, N[:, 1]) * .5)
        if K.get("rayas"):       # atigrado: bandas en el cuerpo, anillos en patas y cola, eme en la frente
            ang = np.arctan2(x, y - 1.35); r1 = np.sin(z * 10.5 + np.sin(ang * 2.3) * 1.1 + (n1 - .5) * 6.5 + ax * 2.2); cu = suave(.18, .72, r1) * suave(1.0, 1.35, y) * (z < 1.6) * (z > -1.6)
            lomo = suave(.075, .035, ax) * dorso * (z < 1.5); pa = suave(.25, .75, np.sin(y * 17 + (n1 - .5) * 5)) * (y < 1.15) * (y > .18); co = suave(.0, .5, np.sin(z * 12.5)) * cola
            fr = suave(.3, .8, np.sin(ax * 46 + 1.2)) * suave(2.33, 2.45, y) * suave(1.7, 1.9, z) * (ax < .24) * (oreja < .3); ca = suave(.45, .85, np.sin(y * 34 - ax * 13)) * suave(.27, .34, ax) * (z > 1.75) * (y < 2.36)
            C = m(C, osc, np.clip(np.maximum.reduce([cu * .8, lomo, pa * .7, co * .9, fr * .85, ca * .7, suave(-3.65, -3.8, z) * .9]), 0, 1))
        if K.get("bota"): C = m(C, cla, suave(.42, .3, y + (n1 - .5) * .2))
        if zorro:
            C = m(C, osc, suave(1.02, .62, y + (n1 - .5) * .3) * (z > -1.6)); C = m(C, osc, oreja * suave(2.6, 2.78, y) * (N[:, 2] < .3)); C = m(C, osc * 1.2, suave(-1.9, -3.0, z) * suave(.4, 1, N[:, 1]) * .5)
            C = m(C, cla, suave(-3.35, -3.55, z + (n1 - .5) * .35)); C = m(C, cla, suave(2.14, 2.06, y + (n2 - .5) * .06) * (z > 1.75) * .97)
        else:
            C = m(C, cla, suave(2.18, 2.1, y + (n2 - .5) * .05) * suave(1.98, 2.12, z) * (ax < .3) * .95); C = m(C, m(base, cla, .55), ojos * .6)
        C = m(C, cla, np.maximum(abajo, pecho) * .97 * (K.get("panza", 1)))
        C = m(C, lin("#d8a08f") if not zorro else cla * .85, denO * .8)
        C = m(C, np.array([.01, .008, .007]), suave(.105, .085, np.minimum(np.linalg.norm(P - v3(-ey[0], ey[1], ey[2] + .0), axis=1), np.linalg.norm(P - v3(*ey), axis=1))) * .9)
        nz = esfera((0, 2.05, 2.80), .05, .075) if zorro else esfera((0, 2.165, 2.36), .035, .06); C = m(C, lin("#17100e") if zorro else lin(K.get("nariz", "#b9666a")), nz)
        C = m(C, lin("#1a1210"), suave(.05, .02, y) * .8)
        if not zorro: C = m(C, lin("#1f1210"), boca * .85)
        F0.append((tag, C * (.88 + .28 * n2[:, None]) * (.4 + .6 * AO[:, None])))
    L = .42 + .12 * np.maximum(abajo, pecho) + (.22 * pecho + .12 * suave(1.3, 1.7, z) * (y < 2.05) if zorro else 0)
    L = np.where(z > 1.85, mezcla(.3, .09, suave(1.95, morro - .1, z)), L); L = mezcla(L, .03, esfera((0, 2.05, 2.8) if zorro else (0, 2.165, 2.36), .05, .1)); L = mezcla(L, .05, ojos); L = L if zorro else mezcla(L, .03, np.clip(boca, 0, 1)); L = mezcla(L, .11, oreja)
    L = mezcla(L, .17, pie * (z > -1.5)); L = mezcla(L, .05, suave(.12, .05, y)); L = mezcla(L, 1. if zorro else .5, cola)
    # peinado: del hocico a la cola, y hacia abajo en patas y pecho
    F = np.stack([x * .3, np.full_like(x, -.3), np.full_like(x, -1.)], 1); F = np.where((y < 1.05)[:, None], v3(0, -1, -.25), F); F = np.where((pecho > .4)[:, None], v3(0, -1, -.1), F); F = np.where((oreja > .5)[:, None], np.stack([x, 1 + x * 0, x * 0 - .3], 1), F)
    F = F - (F * N).sum(1, keepdims=True) * N; F /= np.maximum(np.linalg.norm(F, axis=1, keepdims=True), 1e-5)
    n0 = nombre.lower(); inf = {"huesos": [[h, H[h][0], list(map(float, H[h][1]))] for h in NOM], "pelo": .20 if zorro else .15, "ojo": [float(v) for v in ey]}
    guardar(n0, inf, P=P, N=N, UV=UV, I=I, C=F0[0][1], L=L, F=F, J=J, W=W)
    for tag, C in F0[1:]: guardar(n0 + "_" + tag, {}, C=C)
    mechones(n0, NOM, zorro, RC, colores); ob.rotation_euler = (np.pi / 2, 0, 0); return ob


def mechones(n0, NOM, zorro, RC, colores):
    rg = np.random.default_rng(9); T = dict(P=[], N=[], UV=[], C=[], J=[], W=[], I=[])
    def tira(raiz, d, largo, ancho, caida, lado, norm, cols, hueso, var, seg=3, solido=False):
        o = len(T["P"]); p = v3(*raiz); d = d / np.linalg.norm(d); lado = lado / max(np.linalg.norm(lado), 1e-6)
        for i in range(seg + 1):
            t = i / seg; q = p + d * largo * t + caida * largo * t * t; w = ancho * ((1 - t) if solido else (.6 + .4 * np.sin(np.pi * min(1, t * .9 + .15))))
            for s in (-1, 1):
                T["P"].append(q + lado * w * s * .5); n = norm + d * .35 * t; T["N"].append(n / np.linalg.norm(n)); T["UV"].append(((.985 if solido else (var + .5 + s * .47) * .24), 1 - t * .97 - .01))
                k = t * (len(cols) - 1); a = min(int(k), len(cols) - 2); T["C"].append(cols[a] + (cols[a + 1] - cols[a]) * (k - a))
                if isinstance(hueso, str): T["J"].append([NOM.index(hueso), 0, 0, 0]); T["W"].append([1, 0, 0, 0])
                else:
                    b = np.clip(hueso + t * .5, 0, 6); a0 = int(b); f = b - a0; T["J"].append([NOM.index("cola%d" % a0), NOM.index("cola%d" % min(6, a0 + 1)), 0, 0]); T["W"].append([1 - f, f, 0, 0])
        for i in range(seg): a = o + i * 2; T["I"] += [a, a + 1, a + 2, a + 2, a + 1, a + 3]
    K = colores["base"]; base, osc, cla = lin(K["base"]), lin(K["osc"]), lin(K["cla"])
    if zorro:
        n = 620
        for i in range(n):
            t = (i + rg.random()) / n; zt = -1.55 - t * 2.45; a = rg.random() * 2 * np.pi; ca, sa = np.cos(a), np.sin(a); r = np.interp(t * 7, range(8), RC) * .7; env = np.sin(np.pi * np.clip(.1 + t * .82, 0, 1)) ** .7
            d = v3(ca, sa, -.9 - t - 6 * max(0, t - .88)); br = rg.uniform(.8, 1.2); pt = float(suave(.70, .80, t + rg.normal(0, .03))); c0 = mezcla(base * (.75 if sa > .4 else 1), cla, pt) * br
            tira((ca * r, 1.72 + sa * r, zt), d, (.24 + .24 * env) * rg.uniform(.8, 1.2), rg.uniform(.13, .2), v3(0, -.15, -.4), v3(-sa, ca, 0) + v3(*rg.normal(0, .35, 3)), v3(ca, sa, 0), [c0 * .6, c0, mezcla(c0 * 1.2, osc * 1.3, .35 * (1 - pt) * (sa > 0)), c0 * 1.15], np.clip((zt + 1.5) / -.36 - .3, 0, 6), rg.integers(4))
        for l in (-1, 1):
            for i in range(26):     # patillas
                a = rg.uniform(-1.2, .6); tira((l * .36, 2.08 + np.sin(a) * .14, 1.86 + rg.uniform(-.12, .1)), v3(l * .7, np.sin(a) * .5 - .25, -.75), rg.uniform(.16, .26), .11, v3(0, -.2, -.1), v3(0, 1, .3), v3(l, .1, .1), [cla * .8, cla, cla], "cabeza", rg.integers(4))
    for l in (-1, 1):
        for i in range(12):     # pelos dentro de la oreja, del borde interno hacia afuera
            tira((l * (.17 + .02 * rg.normal()), 2.5 + rg.uniform(0, .12), 1.89), v3(l * .8, .75, .3) + v3(*rg.normal(0, .15, 3)), rg.uniform(.08, .15), .035, v3(l * .1, 0, -.1), v3(1, 0, 0), v3(0, .3, 1), [cla * .8, cla], "cabeza", rg.integers(4), 2)
        zb, yb, xb = (2.55, 2.02, .1) if zorro else (2.29, 2.11, .13)
        for i in range(8):
            a = (i % 4 - 1.5) * .2; tira((l * xb, yb + (i % 4 - 1.5) * .018, zb - .02 * (i // 4)), v3(l, a + .05, .1 - .2 * (i // 4)), rg.uniform(.42, .62), .007, v3(0, -.18, -.15), v3(0, 1, .2), v3(0, 1, .4), [lin("#d8d2c8"), lin("#f4f0e8")] if not zorro else [lin("#1c1512"), lin("#3a2c24")], "cabeza", 0, 4, True)
    guardar(n0 + "_pelos", {}, **{k: np.array(v, np.uint32 if k in ("I", "J") else np.float32) for k, v in T.items()})
