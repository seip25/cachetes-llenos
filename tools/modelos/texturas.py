"""Texturas del juego: fotos CC0 de Poly Haven adaptadas (corteza, suelo, roca, muro, pasto, helecho) y plumas dibujadas.

Uso: python texturas.py CARPETA_POLYHAVEN CARPETA_DE_PARTES [nombre ...]   (con el Python que trae Blender)
"""
import os, sys
import numpy as np
import OpenImageIO as oi

ph, partes, *solo = sys.argv[1:]; sal = os.path.join(partes, "tex"); os.makedirs(sal, exist_ok=True)
suave = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lee = lambda n: oi.ImageBuf(os.path.join(ph, n)).get_pixels(oi.FLOAT)


def escribe(n, a, q=82):
    a = np.ascontiguousarray(np.clip(a, 0, 1).astype(np.float32)); s = oi.ImageSpec(a.shape[1], a.shape[0], a.shape[2], "uint8"); s.attribute("Compression", f"webp:{q}")
    if a.shape[2] == 4: s.alpha_channel = 3; s.attribute("oiio:UnassociatedAlpha", 1)
    b = oi.ImageBuf(s); b.set_pixels(s.roi, a); f = os.path.join(sal, n + ".webp"); assert b.write(f), b.geterror(); print(n, a.shape, os.path.getsize(f) // 1024, "KB")


def talla(a, w, h=None):
    b = oi.ImageBuf(oi.ImageSpec(a.shape[1], a.shape[0], a.shape[2], "float")); b.set_pixels(b.spec().roi, np.ascontiguousarray(a.astype(np.float32))); return oi.ImageBufAlgo.resize(b, roi=oi.ROI(0, w, 0, h or w)).get_pixels(oi.FLOAT)


def cizalla(a, k):
    """inclina la textura k vueltas enteras: sigue siendo repetible"""
    n = a.shape[0]; y, x = np.mgrid[0:n, 0:n]; return a[y, (x + k * y) % n]


def sin_costura(a, m=.12):
    """borra manchas grandes que delatan la repetición"""
    lo = talla(talla(a, 8), a.shape[1], a.shape[0]); return a * (1 - m * 5) + (a / np.maximum(lo, .02) * a.mean((0, 1))) * m * 5


def ruido_rep(n, f, sem):
    """ruido suave que se repite cada n píxeles, con f celdas por lado (fx, fy)"""
    rg = np.random.default_rng(sem); g = rg.random((f[1], f[0])); y, x = np.mgrid[0:n, 0:n] / n; u, v = x * f[0], y * f[1]; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    i1, j1 = (i + 1) % f[0], (j + 1) % f[1]; return (g[j, i] * (1 - a) + g[j, i1] * a) * (1 - b) + (g[j1, i] * (1 - a) + g[j1, i1] * a) * b


def corteza():
    """placas y grietas verticales de roble, con el detalle y el color de la foto"""
    n = 1024; d = lee("bark_willow_Diffuse.jpg"); fn = lee("bark_willow_nor_gl.jpg") * 2 - 1; fn = cizalla(fn, 1); d = cizalla(d, 1); l = d.mean(-1, keepdims=True); det = np.clip((l - l.mean())[..., 0] * 3.2, -.5, .5)
    y, x = np.mgrid[0:n, 0:n] / n; al = 0
    for cx, cy, amp, sem in ((9, 3, 1., 1), (19, 7, .5, 2)):
        rg = np.random.default_rng(sem); jx, jy = rg.random((cy, cx)), rg.random((cy, cx)); u = x * cx + (ruido_rep(n, (5, 7), sem + 5) - .5) * .7 + (ruido_rep(n, (22, 26), sem + 6) - .5) * .32; v = y * cy + (ruido_rep(n, (6, 4), sem + 8) - .5) * 1.1
        i, j = np.floor(u).astype(int), np.floor(v).astype(int); d1 = np.full((n, n), 9.); d2 = d1.copy()
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                e = np.hypot(i + a + jx[(j + b) % cy, (i + a) % cx] - u, (j + b + jy[(j + b) % cy, (i + a) % cx] - v) * .55); d2 = np.where(e < d1, d1, np.minimum(d2, e)); d1 = np.minimum(d1, e)
        al = al + amp * suave(.0, .42, d2 - d1)
    al = al / 1.5; al = al * (.82 + .36 * ruido_rep(n, (60, 9), 3)) + det * .16
    c = np.array([.60, .52, .43]) * (.30 + .86 * np.clip(al, 0, 1.1))[..., None] * (1 + det[..., None] * .8); c = c + (d - l) * 1.1; c = c * (.86 + .28 * ruido_rep(n, (3, 5), 9))[..., None]
    liq = suave(.60, .78, ruido_rep(n, (7, 6), 12) * .6 + ruido_rep(n, (31, 27), 13) * .4) * suave(.4, .8, al); c = c + (np.array([.52, .55, .42]) * (.75 + det[..., None] * .6) - c) * (liq * .45)[..., None]
    gx = (np.roll(al, -1, 1) - np.roll(al, 1, 1)) * 9; gy = (np.roll(al, -1, 0) - np.roll(al, 1, 0)) * 9; q = np.stack([-gx + fn[..., 0] * .55, gy + fn[..., 1] * .55, np.ones_like(gx)], -1); q /= np.linalg.norm(q, axis=-1, keepdims=True)
    escribe("corteza", c, 82); escribe("corteza_n", talla(q * .5 + .5, 768), 84)


def suelo():
    g = sin_costura(lee("leafy_grass_Diffuse.jpg"), .14); h = sin_costura(lee("forest_leaves_02_Diffuse.jpg"), .16)
    escribe("pasto_suelo", g, 72); escribe("hojarasca", h, 76); escribe("hojarasca_n", talla(lee("forest_leaves_02_nor_gl.jpg"), 512), 80)


def roca():
    escribe("roca", talla(sin_costura(lee("mossy_rock_Diffuse.jpg"), .1), 768), 74); escribe("roca_n", talla(lee("mossy_rock_nor_gl.jpg"), 512), 80); escribe("muro", talla(lee("mossy_stone_wall_Diffuse.jpg"), 768), 74)


def dilatar(c, a, n=24):
    """lleva el color de la hoja hacia afuera para que el borde no quede oscuro"""
    c = c * (a > .5); w = (a > .5).astype(np.float32)
    for _ in range(n):
        s = sum(np.roll(c, d, ax) for d in (1, -1) for ax in (0, 1)); t = sum(np.roll(w, d, ax) for d in (1, -1) for ax in (0, 1)); f = (w < .5) & (t > 0); c = np.where(f, s / np.maximum(t, 1), c); w = np.where(f, 1., w)
    return np.where(w > .5, c, c.sum((0, 1)) / max(w.sum(), 1))


def helecho():
    """tres frondas del atlas, cada una en su columna"""
    d, a = lee("fern_02_Diffuse.jpg"), lee("fern_02_Alpha.png")[..., :1]; c = dilatar(d, np.where(a > .92, a, 0), 40); T = np.concatenate([c, a], -1); out = []
    for x0, x1 in ((84, 246), (314, 472), (724, 864)):
        ys = np.where((a[:, x0 + 25:x1 - 25, 0] > .5).any(1))[0]; out.append(talla(T[ys[0]:ys[-1], x0:x1], 170, 768))
    escribe("helecho", np.concatenate(out + [out[0][:, :2]], 1), 82)


def pasto():
    """cuatro hebras: nervadura, venas finas, punta seca y manchas (colores tomados de la foto)"""
    n, w = 512, 64; out = []; t = np.linspace(1, 0, n)[:, None] * np.ones((1, w)); u = np.abs(np.linspace(-1, 1, w))[None] * np.ones((n, 1)); rg = np.random.default_rng(4)
    for k, (ba, me, pu, seca) in enumerate([("#a9a56a", "#5f8a2c", "#8fae45", .97), ("#8d9a52", "#4c7a24", "#6f9a35", 1.2), ("#b8a873", "#7f9a3a", "#c7b268", .72), ("#9a9455", "#587f28", "#a8a94c", .86)]):
        h = lambda s: np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)]) / 255
        c = h(ba) + (h(me) - h(ba)) * suave(.02, .26, t)[..., None]; c = c + (h(pu) - c) * suave(.45, 1, t)[..., None] * .8; q = suave(seca - .12, seca + .1, t + (rg.random((n, 1)) - .5) * .02 + u * .05); c = c + (h("#c2a162") - c) * q[..., None]
        ve = np.interp(np.arange(w), np.linspace(0, w - 1, 23), rg.random(23)); c = c * (.80 + .36 * ve)[None, :, None] * (1 + .16 * np.cos(u * 3.1))[..., None]; c = c * (1 + .30 * suave(.12, .0, u))[..., None]
        r = talla(rg.random((40, 6, 1)), w, n)[..., 0]; c = c * (.9 + .2 * r)[..., None]; c = c + (h("#8a6a35") - c) * (suave(.80, .9, r) * .5)[..., None]; out.append(c)
    escribe("hebras", np.concatenate(out, 1), 86)


def sueltas():
    """cuatro hojas caídas (haya, roble, arce y álamo) en gris cálido: el juego les pone el tono"""
    n = 256; rg = np.random.default_rng(8); out = []; y, x = np.mgrid[0:n, 0:n].astype(np.float32); x = (x + .5) / n * 2 - 1; y = 1 - (y + .5) / n * 2
    seg = lambda ax, ay, bx, by: (lambda t: np.hypot(x - ax - (bx - ax) * t, y - ay - (by - ay) * t))(np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1))
    gr = lambda k: talla(rg.random((k, k, 1)), n)[..., 0]
    for tipo in range(4):
        ven = [((0, -.95), (0, .9))]
        if tipo in (0, 3):
            t = np.clip((y + .7) / 1.6, 0, 1); an = (.62 if tipo == 0 else .74) * np.sin(np.pi * t ** (.72 if tipo == 0 else .5)) ** .8 * (1 + .03 * np.sin(y * 60)); d = an - np.abs(x); d = np.where((y < -.7) | (y > .9), -1, d)
            for i in range(7): q = -.55 + i * .19; ven += [((0, q), (l * .62, q + .42)) for l in (-1, 1)]
        elif tipo == 1:
            t = np.clip((y + .75) / 1.68, 0, 1); an = np.sin(np.pi * t ** .85) ** .6 * (.30 + .34 * np.abs(np.sin(np.pi * (t * 4.2 + .12))) ** .8 * (.55 + t * .6)); d = an - np.abs(x + .03 * np.sin(y * 5)); d = np.where((y < -.75) | (y > .93), -1, d)
            for i in range(5): q = -.5 + i * .28; ven += [((0, q), (l * .6, q + .33)) for l in (-1, 1)]
        else:
            a = np.arctan2(x, y + .28); r = np.hypot(x, y + .28); R = np.zeros_like(a)
            for c, L, w in ((0, 1.12, .44), (.95, 1.02, .42), (-.95, 1.02, .42), (1.95, .70, .40), (-1.95, .70, .40)): R = np.maximum(R, L * (np.clip(1 - np.abs(a - c) / (w * 1.9), 0, 1) ** .75) * (1 + .10 * np.sign(np.sin((a - c) * 34)) * (np.abs(a - c) > .06)))
            d = np.maximum(R, .46 * (np.abs(a) < 2.6)) - r; ven = [((0, -.95), (0, .8))] + [((0, -.28), (np.sin(c) * L, np.cos(c) * L - .28)) for c, L in ((.95, .95), (-.95, .95), (1.95, .6), (-1.95, .6))]
        tallo = suave(.03, .012, np.abs(x - .05 * np.sin(y * 4))) * (y < -.2) * (y > -.97); al = np.maximum(suave(-.004, .022, d), tallo)
        v = np.min([seg(*p, *q) for p, q in ven], 0); g = gr(7); f = gr(40); c = np.ones((n, n, 3)) * np.array([.80, .77, .70]); c = c * (.72 + .5 * g)[..., None] * (.88 + .24 * f)[..., None] * (1 + .22 * suave(.05, .0, v) - .16 * suave(.0, .10, np.abs(v - .07)))[..., None]
        c = c * (.72 + .34 * suave(0, .2, d))[..., None]; c = c + (np.array([.34, .24, .16]) - c) * (suave(.70, .86, gr(18)) * .75)[..., None]; c = np.where((tallo > .3)[..., None] & (d < 0)[..., None], np.array([.45, .34, .22]), c); c = np.where((al > .02)[..., None], c, np.array([.6, .55, .46])); out.append(np.dstack([c, al]))
    escribe("sueltas", np.concatenate(out, 1), 84)


def plumas():
    n = 512; w = n // 2; A = np.zeros((n * 2, n * 2, 4), np.float32); rg = np.random.default_rng(1); t, s = np.mgrid[0:n, 0:w].astype(np.float32); t = t / (n - 1); s = (s + .5) / w * 2 - 1
    lin = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
    ru = lambda x, f: np.interp(x * f, np.arange(int(f) + 3), rg.random(int(f) + 3))
    for tipo in range(4):
        raq = .42 if tipo == 0 else (.18 if tipo == 1 else 0); pun = {0: .9, 1: .84, 2: .72, 3: .9}[tipo]
        an = np.where(t < pun, 1, np.sqrt(np.clip(1 - ((t - pun) / (1 - pun)) ** 2, 0, 1))) * suave(-.02, .14 if tipo != 2 else .3, t); 
        if tipo == 0: an = an * np.where(s > raq, 1 - .45 * suave(.42, .62, t), 1 - .25 * suave(.5, .7, t))
        d = s - raq * (1 - .3 * t); lad = np.where(d > 0, 1 - raq, 1 + raq); r = np.abs(d) / lad; barba = t * 60 - r * (20 if tipo != 2 else 14); corte = np.zeros_like(t)
        for k in range(5): y = rg.uniform(.35, .92); e = rg.choice([-1, 1]); corte = np.maximum(corte, (np.sign(d) == e) * suave(.012, .0, np.abs(t - r * .3 - y)) * suave(.45, .8, r))
        al = suave(0, .035, an * .97 - r - .03 * ru((barba * .23) % 40, 40)) * (1 - corte * .9); cal = suave(.05 if tipo != 2 else .06, .02, np.abs(d) / (1.05 - t * .75)); al = np.maximum(al, cal * (t > .004) * (t < .97)); fino = .5 + .5 * np.sin(barba * 6.283 * 1.6); 
        for cara in (0, 1):
            if cara == 0: base, bar, punta = lin("#7a5433"), lin("#3a2616"), lin("#2b1b10")
            else: base, bar, punta = lin("#efe4cc"), lin("#8b6a49"), lin("#4a3424")
            f = {0: 8, 1: 7, 2: 3, 3: 7}[tipo]; on = t * f + r * .5 + .35 * ru(s * 6 + tipo * 7 + 12, 40 / 40.) + .5 * ru(t * 9, 9); b = suave(.30, .16, np.abs(on - np.round(on))) * suave(.06, .2, t)
            c = base + (bar - base) * (b * (.85 if cara == 0 else .7))[..., None]; pt = suave(.8, .95, t - r * .05) if tipo != 3 else suave(.80, .85, t) * suave(.965, .93, t)
            if tipo == 2: c = base * 1.05 + (bar - base) * (suave(.35, .0, r) * (.8 if cara == 0 else .55))[..., None]; c = c + (lin("#c39a68") - c) * (suave(.72, .97, t + r * .1) * (.75 if cara == 0 else .2))[..., None]
            else: c = c + (punta - c) * (pt * (.95 if tipo in (0, 3) else .5))[..., None]
            c = c * (1 - .10 * fino - .1 * r + .06 * ru(barba % 60, 60))[..., None]; c = c + ((lin("#d9c7a4") if cara == 0 else lin("#fbf6ea")) - c) * (cal * .75)[..., None]
            A[cara * n:(cara + 1) * n, tipo * w:(tipo + 1) * w] = np.dstack([c, al])
    A[..., :3] = np.where(A[..., 3:] > .02, A[..., :3], np.array([.45, .34, .23])); escribe("plumas", A, 86)


for n in solo or ["corteza", "suelo", "roca", "helecho", "pasto", "sueltas", "plumas"]: globals()[n]()
