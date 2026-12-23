"""La ardilla: cuerpo de una pieza, esqueleto, largo y dirección del pelo, cola y bigotes."""
H = {  # hueso: (padre, posición en reposo)
 "cadera": ("", (0, .25, -.2)), "torso": ("cadera", (0, .27, .02)), "cabeza": ("torso", (0, .37, .41)),
 "colaI": None}
del H["colaI"]
for l, t in ((-1, "I"), (1, "D")):
    H.update({"brazo" + t: ("torso", (l * .085, .25, .26)), "codo" + t: ("brazo" + t, (l * .105, .135, .215)), "mano" + t: ("codo" + t, (l * .09, .035, .285)),
              "muslo" + t: ("", (l * .1, .25, -.17)), "rodilla" + t: ("muslo" + t, (l * .14, .13, -.02)), "pie" + t: ("rodilla" + t, (l * .125, .04, -.165))})
for i in range(9): H["cola%d" % i] = ("cola%d" % (i - 1) if i else "cadera", (0, .27, -.35 - .125 * i))
NOM = list(H)

c = Cuerpo((-.22, -.012, -1.5), (.22, .62, .74), .0052)
c.mas(elipsoide((0, .262, -.2), (.122, .122, .165)), "cadera")
c.mas(elipsoide((0, .24, -.03), (.124, .128, .19)), "torso", .06)
c.mas(elipsoide((0, .25, .16), (.108, .118, .18)), "torso", .06)
c.mas(cono((0, .275, .25), (0, .385, .43), .092, .074), "torso", .06)
# cabeza
c.mas(elipsoide((0, .428, .492), (.094, .088, .112)), "cabeza", .05)
c.mas(cono((0, .412, .55), (0, .394, .655), .060, .029), "cabeza", .05)
c.mas(elipsoide((0, .366, .605), (.03, .02, .045)), "cabeza", .03)
def cara(l, t):
    c.mas(elipsoide((l * .054, .383, .553), (.05, .047, .062)), "cabeza", .03)          # cachete
    c.mas(elipsoide((l * .02, .386, .657), (.021, .018, .022)), "cabeza", .012)          # hocico
    c.mas(elipsoide((l * .052, .466, .545), (.034, .024, .05)), "cabeza", .03)           # ceja
    R = rot(-.22, l * .5, -l * .2)
    c.mas(elipsoide((l * .064, .525, .448), (.033, .064, .015), R), "cabeza", .02)       # oreja
c.par(cara)
c.par(lambda l, t: c.menos(elipsoide((l * .066, .532, .461), (.021, .049, .012), rot(-.22, l * .5, -l * .2)), .008))
c.par(lambda l, t: c.menos(elipsoide((l * .087, .438, .566), (.0305, .0325, .032)), .007))
c.mas(elipsoide((0, .402, .683), (.0155, .0115, .011)), "cabeza", .008)
c.par(lambda l, t: c.menos(elipsoide((l * .0075, .4, .693), (.0036, .003, .005)), .003))
def patas(l, t):
    c.mas(elipsoide((l * .078, .235, .25), (.046, .075, .058)), "brazo" + t, .035)
    c.mas(cono((l * .088, .23, .255), (l * .105, .135, .215), .042, .031), "brazo" + t, .03)
    c.mas(cono((l * .105, .135, .215), (l * .09, .036, .283), .031, .0185), "codo" + t, .014)
    c.mas(elipsoide((l * .09, .021, .303), (.0225, .0165, .03)), "mano" + t, .014)
    for i in range(4):
        u = i - 1.5; x = l * .09 + u * .0125; f = .327 + .006 * (1.5 - abs(u))
        c.mas(cono((x, .021, .315), (x + u * .004, .0165, f + .018), .0078, .0072), "mano" + t, .005)
        c.mas(cono((x + u * .004, .0165, f + .018), (x + u * .005, .009, f + .036), .0068, .0042), "mano" + t, .003)
    c.mas(elipsoide((l * .112, .19, -.125), (.056, .112, .12), rot(.5)), "muslo" + t, .045)
    c.mas(cono((l * .135, .14, -.035), (l * .125, .042, -.165), .044, .0225), "rodilla" + t, .03)
    c.mas(cono((l * .125, .034, -.168), (l * .125, .021, .0), .0225, .021), "pie" + t, .014)
    c.mas(elipsoide((l * .125, .019, .005), (.027, .0165, .03)), "pie" + t, .012)
    for i in range(5):
        u = i - 2; x = l * .125 + u * .0125; f = .03 + .008 * (2 - abs(u))
        c.mas(cono((x, .019, .02), (x + u * .003, .0145, f + .02), .0078, .0068), "pie" + t, .005)
        c.mas(cono((x + u * .003, .0145, f + .02), (x + u * .004, .008, f + .038), .0064, .004), "pie" + t, .003)
c.par(patas)
RC = [.042, .043, .042, .041, .04, .037, .033, .028, .02, .008]
for i in range(9): c.mas(cono((0, .27, -.34 - .125 * i), (0, .27, -.465 - .125 * i), RC[i], RC[i + 1]), "cola%d" % i, .03)

ob = c.malla("Ardilla", 15000); desplegar(ob)
P, UV, I, _ = leer_malla(ob); N = c.normales(P); AO = c.oclusion(P, N, .09); J, W = c.pesos(P, NOM, .017)
x, y, z = P.T; ax = np.abs(x)
lin = lambda h: (lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255).astype(np.float32)
m = lambda a, b, t: a + (b - a) * np.asarray(t)[..., None]
esfera = lambda p, r0, r1: 1 - suave(r0, r1, np.linalg.norm(P - v3(*p), axis=1))
n1 = fbm(P, 14, 3)
# ---- color ----
C = m(lin("#a3582a"), lin("#7a3d1b"), suave(.55, 1, N[:, 1] + (n1 - .5) * .5) * (z < .40))
C = m(C, lin("#bd7437"), suave(.5, 0, N[:, 1]) * suave(.05, .16, y) * .6)
panza = suave(-.05, -.42, N[:, 1] + (n1 - .5) * .25) * suave(-.36, -.28, z) * (z < .62)
pecho = suave(.2, .75, N[:, 2]) * suave(.05, .16, z) * (z < .40) * (ax < .1)
C = m(C, lin("#ffe9c4"), np.maximum(panza, pecho) * (y > .06))
C = m(C, lin("#a8622f"), suave(.075, .05, y))
crema = lin("#f1dcb6")
for l in (-1, 1): C = m(C, crema, esfera((l * .083, .437, .566), .034, .050) * .95)
C = m(C, lin("#d59a5c"), esfera((0, .39, .60), .05, .10) * .5 * (z > .5))
C = m(C, lin("#f6e6ca"), suave(.40, .375, y) * suave(.5, .56, z) * .95)
C = m(C, lin("#4a2413"), suave(.66, .69, z) * suave(.385, .395, y) * .35)
C = m(C, lin("#2a1512"), esfera((0, .402, .685), .012, .018))
oreja = suave(.50, .535, y) * (ax > .03); C = m(C, lin("#6e3517"), oreja * .85)
den = (N[:, 2] > .2) * oreja * suave(.034, .018, np.abs(ax - .068)); C = m(C, lin("#d8a184"), den * .75)
cola = suave(-.36, -.52, z); C = m(C, lin("#9a4d22"), cola)
unas = ((y < .017) & ((z > .352) | ((z > .052) & (z < .1)))); C = m(C, lin("#20130e"), unas * .85)
C = C * (.9 + .25 * n1[:, None])
# ---- largo del pelo (fracción de .12) ----
L = .20 + .05 * suave(.3, .9, np.abs(N[:, 1])); L = m(L[:, None], .27, np.maximum(panza, pecho))[:, 0]
L = np.where(z > .42, mezcla(.17, .07, suave(.50, .64, z)), L); L = mezcla(L, .02, esfera((0, .40, .69), .014, .03))
for l in (-1, 1):
    L = mezcla(L, .02, esfera((l * .083, .437, .566), .033, .045)); L = mezcla(L, .19, esfera((l * .07, .375, .52), .03, .07) * (z < .56))
L = mezcla(L, .075, oreja); L = mezcla(L, .1, suave(.13, .06, y)); L = mezcla(L, .02, suave(.032, .02, y)); L = mezcla(L, .8, cola)
# ---- peinado ----
F = np.stack([x * .6, np.full_like(x, -.35), np.full_like(x, -1.)], 1); pt = (y < .16)[:, None]; F = np.where(pt, np.stack([x * 0, -np.ones_like(x), -.25 * np.ones_like(x)], 1), F)
F = np.where((oreja > .5)[:, None], np.stack([x * .5, np.ones_like(x), -.3 * np.ones_like(x)], 1), F)
F = F - (F * N).sum(1, keepdims=True) * N; F /= np.maximum(np.linalg.norm(F, axis=1, keepdims=True), 1e-5)
guardar("ardilla", {"huesos": [[h, H[h][0], list(map(float, H[h][1]))] for h in NOM], "pelo": .12}, P=P, N=N, UV=UV, I=I, C=C * (.45 + .55 * AO[:, None]), L=L, F=F, J=J, W=W)

# ---------- mechones de la cola, pinceles de las orejas y bigotes ----------
rg = np.random.default_rng(5); T = dict(P=[], N=[], UV=[], C=[], J=[], W=[], I=[])
def tira(raiz, d, largo, ancho, caida, lado, norm, cols, hueso, var, seg=4, solido=False):
    """plancha curva de pelos: nace en raiz, sale hacia d y cae"""
    o = len(T["P"]); p = v3(*raiz); d = d / np.linalg.norm(d); lado = lado / max(np.linalg.norm(lado), 1e-6)
    for i in range(seg + 1):
        t = i / seg; q = p + d * largo * t + caida * largo * t * t; w = ancho * ((1 - t) if solido else (.55 + .45 * np.sin(np.pi * min(1, t * .9 + .15))))
        for s in (-1, 1):
            T["P"].append(q + lado * w * s * .5); n = norm + d * .35 * t; T["N"].append(n / np.linalg.norm(n))
            T["UV"].append(((.985 if solido else (var + .5 + s * .47) * .24), 1 - t * .97 - .01)); k = t * (len(cols) - 1); a = min(int(k), len(cols) - 2)
            T["C"].append(cols[a] + (cols[a + 1] - cols[a]) * (k - a))
            if isinstance(hueso, str): T["J"].append([NOM.index(hueso), 0, 0, 0]); T["W"].append([1, 0, 0, 0])
            else:
                b = np.clip(hueso + t * .5, 0, 8); a0 = int(b); f = b - a0; T["J"].append([NOM.index("cola%d" % a0), NOM.index("cola%d" % min(8, a0 + 1)), 0, 0]); T["W"].append([1 - f, f, 0, 0])
    for i in range(seg):
        a = o + i * 2; T["I"] += [a, a + 1, a + 2, a + 2, a + 1, a + 3]
rx, osc, pun = lin("#8d451d"), lin("#5a2a12"), lin("#e2b27a")
n = 760
for i in range(n):
    t = (i + rg.random()) / n; zt = -.35 - t * 1.12; a = rg.random() * 2 * np.pi; ca, sa = np.cos(a), np.sin(a)
    r = np.interp(t * 9, range(10), RC) * .6; plano = .72 + .38 * abs(ca); env = np.sin(np.pi * np.clip(.12 + t * .84, 0, 1)) ** .55
    lar = (.085 + .105 * env) * plano * rg.uniform(.8, 1.2) * (1 + .5 * (t > .93)); rad = v3(ca, sa, 0); atr = .75 + .9 * t + rg.uniform(-.2, .3) + 2.2 * max(0, t - .9) * 10 * .5
    d = rad + v3(0, 0, -atr); br = rg.uniform(.82, 1.18)
    tira((ca * r, .27 + sa * r, zt), d, lar, rg.uniform(.05, .08), v3(ca * .05, sa * .05 - .12, -.55), v3(-sa, ca, 0) + v3(*(rg.normal(0, .35, 3))), rad, [osc * br, rx * br, rx * br * 1.25, m(rx, pun, .5) * br, pun * br], np.clip((zt + .35) / -.125 - .3, 0, 8), rg.integers(4))
for l in (-1, 1):
    for i in range(11):
        d = v3(l * (.18 + rg.normal(0, .14)), 1, -.12 + rg.normal(0, .16)); tira((l * (.071 + rg.normal(0, .006)), .562 + rg.uniform(-.012, .01), .441 + rg.normal(0, .004)), d, rg.uniform(.055, .085), .034, v3(l * .12, 0, -.12), v3(1, 0, rg.normal(0, .6)), v3(l * .4, .3, .8), [lin("#8a4520"), lin("#6b3217"), lin("#4a2110")], "cabeza", rg.integers(4), 3)
    for i in range(9):   # flequillo de los cachetes
        a = rg.uniform(-1.1, .9); d = v3(l * .75, np.sin(a) * .5, -.9); tira((l * .083, .385 + np.sin(a) * .035, .505 + rg.uniform(-.02, .02)), d, rg.uniform(.035, .055), .026, v3(0, -.2, -.1), v3(0, 1, .3), v3(l, .1, 0), [lin("#c98c50"), lin("#d9a564"), lin("#ecc992")], "cabeza", rg.integers(4), 2)
    for i in range(7):
        a = (i - 3) * .17; d = v3(l * 1, np.sin(a) * .8, .12 - .1 * (i % 3)); tira((l * .029, .394 + (i - 3) * .003, .655 - .005 * (i % 3)), d, rg.uniform(.11, .16), .0016, v3(0, -.16, -.22), v3(0, 1, .2), v3(0, 1, .4), [lin("#1c120d"), lin("#2a1c14"), lin("#5b4636")], "cabeza", 0, 4, True)
guardar("ardilla_pelos", {}, **{k: np.array(v, np.uint32 if k in ("I", "J") else np.float32) for k, v in T.items()})
ob.rotation_euler = (np.pi / 2, 0, 0)
a = ob.data.color_attributes.new("col", "FLOAT_COLOR", "POINT") if "col" not in ob.data.color_attributes else ob.data.color_attributes["col"]
print(len(ob.data.vertices), "vértices,", len(ob.data.polygons), "triángulos; largo", P[:, 2].min(), P[:, 2].max(), "peso", float(W.sum(1).min()))
