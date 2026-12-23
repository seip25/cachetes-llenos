"""Las patas que se ven en primera persona: antebrazo peludo, palma y cuatro dedos con uñas. Adelante es -Z."""
lin = lambda h: (lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255).astype(np.float32)
m = lambda a, b, t: a + (b - a) * np.asarray(t)[..., None]
H = {"mano": ("", (0, 0, 0)), "dedos": ("mano", (0, -.004, -.058))}; NOM = list(H)
c = Cuerpo((-.085, -.42, -.19), (.085, .075, .72), .0036)
c.mas(cono((0, -.33, .66), (0, -.10, .34), .074, .056), "mano"); c.mas(cono((0, -.10, .34), (0, -.004, .10), .056, .032), "mano", .04); c.mas(cono((0, -.004, .10), (0, .0, .01), .032, .029), "mano", .03)
c.mas(elipsoide((0, -.003, -.028), (.036, .0215, .044)), "mano", .02)
for i in range(4):
    u = i - 1.5; x = u * .0185; f = -.062 - .009 * (1.5 - abs(u)); a = u * .006
    c.mas(cono((x * .9, 0, -.045), (x + a * .4, .006, f), .0118, .0112), "mano", .012); c.mas(cono((x + a * .4, .006, f), (x + a, -.001, f - .034), .0112, .0098), "dedos", .006)
    c.mas(elipsoide((x + a, -.0055, f - .036), (.0098, .0082, .0115)), "dedos", .005); c.mas(cono((x + a, .001, f - .042), (x + a * 1.3, -.0135, f - .067), .0050, .0013), "dedos", .003)
c.mas(elipsoide((-.031, -.012, -.012), (.0095, .0085, .014)), "mano", .01)
ob = c.malla("Patita", 5200); desplegar(ob)
P, UV, I, _ = leer_malla(ob); N = c.normales(P); AO = c.oclusion(P, N, .03); J, W = c.pesos(P, NOM, .006); x, y, z = P.T; n1 = fbm(P, 30, 3)
C = m(lin("#8a4a22"), lin("#b9713a"), suave(.0, .35, z) * .6); C = m(C, lin("#6d3a1c"), suave(.3, .9, N[:, 1]) * .5 * (z > -.02)); C = m(C, lin("#efd9b4"), suave(-.1, -.6, N[:, 1]) * (z > .02)); C = m(C, lin("#7b4a33"), suave(-.02, -.07, z) * .8); C = m(C, lin("#c98f7a"), suave(-.35, -.7, N[:, 1]) * (z < 0) * .8)
f = np.min([np.where((np.abs(x - (i - 1.5) * .0185 - (i - 1.5) * .007) < .0075) & (z < -.112 - .009 * (1.5 - abs(i - 1.5))), 0, 1) for i in range(4)], 0); C = m(C, lin("#17100d"), (1 - f)); C = C * (.88 + .24 * n1[:, None]) * (.5 + .5 * AO[:, None])
L = mezcla(.9, .30, suave(.18, .0, z)); L = mezcla(L, .10, suave(-.02, -.07, z)); L = L * np.where(N[:, 1] < -.3, np.where(z < 0, .1, .8), 1) * f
F = np.stack([x * 2, x * 0, x * 0 - 1], 1); F -= (F * N).sum(1, keepdims=True) * N; F /= np.maximum(np.linalg.norm(F, axis=1, keepdims=True), 1e-5)
guardar("patita", {"huesos": [[h, H[h][0], list(map(float, H[h][1]))] for h in NOM], "pelo": .024}, P=P, N=N, UV=UV, I=I, C=C, L=L, F=F, J=J, W=W); ob.rotation_euler = (np.pi / 2, 0, 0)
