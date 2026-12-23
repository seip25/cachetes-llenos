"""Las patas que se ven en primera persona: antebrazo, muñeca que dobla, palma y cuatro dedos largos con uñas. Adelante es -Z."""
lin = lambda h: (lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255).astype(np.float32)
m = lambda a, b, t: a + (b - a) * np.asarray(t)[..., None]
MU = .062                                                   # dónde está la muñeca
H = {"brazo": ("", (0, 0, 0)), "mano": ("brazo", (0, .0, MU)), "dedos": ("mano", (0, -.001, -.050))}; NOM = list(H)
c = Cuerpo((-.09, -.09, -.19), (.09, .09, .74), .0034)
c.mas(cono((0, -.012, .67), (0, -.004, .36), .066, .049), "brazo"); c.mas(cono((0, -.004, .36), (0, .0, .13), .049, .0265), "brazo", .04); c.mas(cono((0, .0, .13), (0, .0, MU + .006), .0265, .0225), "brazo", .03)
c.mas(cono((0, .0, MU - .004), (0, .0, .012), .0225, .025), "mano", .02); c.mas(elipsoide((0, -.001, -.016), (.0335, .0185, .042)), "mano", .02)
for i in range(4):
    u = i - 1.5; x = u * .0178; la = .010 * (1.5 - abs(u)); f = -.056 - la * .5; a = u * .0075
    c.mas(cono((x * .85, .001, -.030), (x + a * .3, .0075, f), .0112, .0104), "mano", .012)                          # nudillo
    c.mas(cono((x + a * .3, .0075, f), (x + a * .8, .0065, f - .021 - la * .4), .0102, .0086), "dedos", .006); c.mas(cono((x + a * .8, .0065, f - .021 - la * .4), (x + a * 1.2, -.0035, f - .037 - la * .8), .0086, .0074), "dedos", .005)
    c.mas(elipsoide((x + a * 1.2, -.0065, f - .038 - la * .8), (.0092, .0078, .0105)), "dedos", .005)                 # yema
    c.mas(cono((x + a * 1.2, .0005, f - .043 - la * .8), (x + a * 1.4, -.0125, f - .063 - la * .8), .0042, .0011), "dedos", .003)
for q in ((-.017, -.016, -.030), (.017, -.016, -.030), (0, -.0165, -.012)): c.mas(elipsoide(q, (.0135, .0075, .0145)), "mano", .008)  # almohadillas
c.mas(elipsoide((-.030, -.010, -.004), (.0085, .0075, .013)), "mano", .01)
ob = c.malla("Patita", 4600); desplegar(ob)
P, UV, I, _ = leer_malla(ob); N = c.normales(P); AO = c.oclusion(P, N, .03); J, W = c.pesos(P, NOM, .012); x, y, z = P.T; n1 = fbm(P, 30, 3); u = np.stack([(i - 1.5) * .0178 + (i - 1.5) * .0075 * 1.35 for i in range(4)]); la = .010 * (1.5 - np.abs(np.arange(4) - 1.5))
C = m(lin("#8f4a20"), lin("#b8703a"), suave(.05, .4, z) * .5); C = m(C, lin("#743d1c"), suave(.3, .9, N[:, 1]) * .35 * (z > .03)); C = m(C, lin("#efd9b4"), suave(-.1, -.6, N[:, 1]) * (z > .05)); C = m(C, lin("#6e3517"), suave(.02, -.07, z) * .8); C = m(C, lin("#c98f7a"), suave(-.55, -.85, N[:, 1]) * (z < .02) * .8)
f = np.min([np.where((np.abs(x - u[i]) < .0072) & (z < -.056 - la[i] * .5 - .046 - la[i] * .8), 0, 1) for i in range(4)], 0); C = m(C, lin("#17100d"), (1 - f)); C = C * (.86 + .28 * n1[:, None]) * (.45 + .55 * AO[:, None])
L = mezcla(.85, .26, suave(.20, .03, z)); L = mezcla(L, .13, suave(.0, -.075, z)); L = L * np.where(N[:, 1] < -.3, np.where(z < .02, .08, .8), 1) * f
F = np.stack([x * 2, x * 0, x * 0 - 1], 1); F -= (F * N).sum(1, keepdims=True) * N; F /= np.maximum(np.linalg.norm(F, axis=1, keepdims=True), 1e-5)
guardar("patita", {"huesos": [[h, H[h][0], list(map(float, H[h][1]))] for h in NOM], "pelo": .021}, P=P, N=N, UV=UV, I=I, C=C, L=L, F=F, J=J, W=W); ob.rotation_euler = (np.pi / 2, 0, 0)
