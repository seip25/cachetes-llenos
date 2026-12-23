"""Nubes de verdad: marcha de rayos por un volumen de ruido, con el sol del juego y dispersión múltiple aproximada.

Uso: python cielo.py CARPETA_DE_PARTES [ancho]      (solo numpy y OpenImageIO, el Python de Blender sirve)
Deja tex/nubes.webp: rojo = luz del sol, verde = luz del cielo, azul = cuánto tapan. El juego les pone color según la hora.
"""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import OpenImageIO as oi

partes = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 2560; H = W // 4; t0 = time.time()
f4 = np.float32; SUN = np.array([.54, .52, .62], f4); SUN /= np.linalg.norm(SUN); rg = np.random.default_rng(5)
sat = lambda x: np.clip(x, 0, 1); suave = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(sat((x - a) / (b - a)))


def rejilla(n): return np.meshgrid(*[np.arange(n, dtype=f4) / n] * 3, indexing="ij")


def perlin(n, f):
    g = rg.normal(size=(f, f, f, 3)).astype(f4); g /= np.linalg.norm(g, axis=-1, keepdims=True); q = [x * f for x in rejilla(n)]; i = [x.astype(int) for x in q]; r = [a - b for a, b in zip(q, i)]; s = [a * a * a * (a * (a * 6 - 15) + 10) for a in r]; o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                G = g[(i[0] + a) % f, (i[1] + b) % f, (i[2] + c) % f]; o = o + (G[..., 0] * (r[0] - a) + G[..., 1] * (r[1] - b) + G[..., 2] * (r[2] - c)) * (s[0] if a else 1 - s[0]) * (s[1] if b else 1 - s[1]) * (s[2] if c else 1 - s[2])
    return o


def worley(n, f):
    p = rg.random((f, f, f, 3)).astype(f4); q = [x * f for x in rejilla(n)]; i = [x.astype(int) for x in q]; r = [a - b for a, b in zip(q, i)]; m = np.full((n, n, n), 9., f4)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1): P = p[(i[0] + a) % f, (i[1] + b) % f, (i[2] + c) % f]; m = np.minimum(m, (P[..., 0] + a - r[0]) ** 2 + (P[..., 1] + b - r[1]) ** 2 + (P[..., 2] + c - r[2]) ** 2)
    return 1 - np.sqrt(np.minimum(m, 1))


with ThreadPoolExecutor(6) as ex:
    trab = [ex.submit(perlin, 112, f) for f in (4, 8, 16)] + [ex.submit(worley, 112, f) for f in (5, 10, 20)] + [ex.submit(worley, 56, f) for f in (4, 8, 14)]; R = [t.result() for t in trab]
pe = sat((R[0] + R[1] * .5 + R[2] * .25) * .75 + .5); wo = R[3] * .62 + R[4] * .26 + R[5] * .12; FORMA = sat(pe * .42 + wo * .72).astype(f4); FORMA = (FORMA - FORMA.min()) / np.ptp(FORMA); DET = (R[6] * .6 + R[7] * .28 + R[8] * .12).astype(f4)
n = 96; y, x = np.mgrid[0:n, 0:n] / n; clima = sum(a * np.sin(2 * np.pi * (x * i + y * j) + p) for a, i, j, p in [(rg.normal() / (1 + i * i + j * j) ** .55, i, j, rg.random() * 6.3) for i in range(-5, 6) for j in range(0, 6) if i or j]); clima = ((clima - clima.min()) / np.ptp(clima)).astype(f4)


def tri(v, p):
    n = v.shape[0]; q = p * n; i = np.floor(q).astype(np.int32); r = (q - i).astype(f4); i %= n; j = (i + 1) % n; f = v.ravel(); x0, x1 = i[:, 0] * n * n, j[:, 0] * n * n; y0, y1 = i[:, 1] * n, j[:, 1] * n; z0, z1 = i[:, 2], j[:, 2]; a, b, c = r.T
    e = lambda X, Y: f[X + Y + z0] * (1 - c) + f[X + Y + z1] * c
    return (e(x0, y0) * (1 - b) + e(x0, y1) * b) * (1 - a) + (e(x1, y0) * (1 - b) + e(x1, y1) * b) * a


def bi(v, p):
    n = v.shape[0]; q = p * n; i = np.floor(q).astype(np.int32); r = q - i; i %= n; j = (i + 1) % n; a, b = r.T; return ((v[i[:, 0], i[:, 1]] * (1 - b) + v[i[:, 0], j[:, 1]] * b) * (1 - a) + (v[j[:, 0], i[:, 1]] * (1 - b) + v[j[:, 0], j[:, 1]] * b) * a).astype(f4)


B0, B1 = 1.25, 3.3                   # base y techo de las nubes, en km


def densidad(p, fino=True):
    h = (p[:, 1] + (p[:, 0] ** 2 + p[:, 2] ** 2) / 12742 - B0) / (B1 - B0); d = np.zeros(len(p), f4); k = np.where((h > 0) & (h < 1))[0]
    if not len(k): return d, h
    q, hk = p[k], h[k]; cob = sat(.12 + .80 * bi(clima, q[:, [0, 2]] / 19 + .37)); techo = .22 + .78 * suave(.35, .8, cob); perfil = suave(0, .06, hk) * suave(1, .45, hk / techo)
    b = tri(FORMA, q * f4(1 / 5.2) + np.array([.1, .3, .7], f4)); v = sat((b * perfil - (1 - cob)) / np.maximum(cob, .05)); m = v > 0
    if fino and m.any(): e = tri(DET, q[m] * f4(1 / .85)); e2 = tri(DET, q[m] * f4(1 / .29)); e = e * .7 + e2 * .3; v[m] = sat(v[m] - (1 - e) * .30 * (1 - v[m]) ** 2 - (1 - e) * .05)
    d[k] = sat(v * 2.4); return d, h


hg = lambda c, g: (1 - g * g) / (4 * np.pi * (1 + g * g - 2 * g * c) ** 1.5)
PASOS = np.array([.03, .08, .16, .3, .55, .95], f4); DP = np.diff(np.concatenate([[0], PASOS])).astype(f4); SIG = 26.


def fila(y0, y1):
    v, u = np.meshgrid((np.arange(y0, y1) + .5) / H, (np.arange(W) + .5) / W, indexing="ij"); el = ((1 - v) ** 1.35 * np.pi / 2).ravel(); az = (u.ravel() - .5) * 2 * np.pi; D = np.stack([np.cos(el) * np.cos(az), np.sin(el), np.cos(el) * np.sin(az)], 1).astype(f4); N = len(D)
    s = np.maximum(D[:, 1], .012); ta, tb = B0 / s, np.minimum(B1 / s, 46.); ta = np.minimum(ta * .93, 44.); c = D @ SUN; T = np.ones(N, f4); S = np.zeros(N, f4); A = np.zeros(N, f4); K = 72; dt = (tb - ta) / K; ji = np.random.default_rng(y0).random(N).astype(f4)
    fase = [.62 * hg(c, .72 * a) + .38 * hg(c, -.18 * a) for a in (1, .55, .3)]
    for i in range(K):
        act = np.where(T > .012)[0]
        if not len(act): break
        t = ta[act] + (i + ji[act]) * dt[act]; p = D[act] * t[:, None]; d, h = densidad(p); m = d > .004
        if not m.any(): continue
        a, p, d, h, t = act[m], p[m], d[m], h[m], t[m]; tau = sum(densidad(p + SUN * PASOS[j], j < 2)[0] * DP[j] for j in range(6)) * SIG
        luz = sum(.62 ** o * np.exp(-tau * .30 ** o) * fase[o][a] for o in range(3)) * 4 * np.pi * (1 - .55 * np.exp(-d * 5)); amb = .30 + .70 * sat(h) ** .8; bru = np.exp(-t / 30)
        ex = np.exp(-d * SIG * dt[a]); w = T[a] * (1 - ex); S[a] += w * luz * bru; A[a] += w * amb * bru; T[a] *= ex
    al = 1 - T; lej = np.exp(-ta / 34) * suave(.0, .05, el)
    # cirros: hilos altos y finos detrás de los cúmulos
    q = D / s[:, None] * 8.; q2 = np.stack([q[:, 0] * .8 + q[:, 2] * .6, q[:, 2] * .8 - q[:, 0] * .6], 1); w1 = bi(clima, q2 * np.array([.012, .05]) + .2); w2 = bi(clima, q2 * np.array([.05, .24]) + .6 + w1[:, None] * .12); w3 = bi(clima, q2 * np.array([.17, .75]) + .1 + w2[:, None] * .1)
    ci = suave(.40, .95, w1) * (.25 + .75 * suave(.25, .8, w2)) * (.45 + .55 * w3) * .42 * suave(.03, .25, el) * T; S = S + ci * (.75 + 1.1 * fase[0] * 4 * np.pi * .25); A = A + ci * .5
    return np.stack([S * .36, A, 1 - (1 - al * lej) * (1 - ci)], 1).reshape(y1 - y0, W, 3)


cortes = list(range(0, H, 16)) + [H]
with ThreadPoolExecutor(max(4, (os.cpu_count() or 8) - 4)) as ex: im = np.concatenate(list(ex.map(lambda k: fila(cortes[k], cortes[k + 1]), range(len(cortes) - 1))))
print("máximos", im.reshape(-1, 3).max(0), "cobertura", (im[..., 2] > .3).mean()); im = np.sqrt(sat(im)); im[..., 2] **= 2
sp = oi.ImageSpec(W, H, 3, "uint8"); sp.attribute("Compression", "webp:86"); b = oi.ImageBuf(sp); b.set_pixels(sp.roi, np.ascontiguousarray(im.astype(f4))); f = os.path.join(partes, "tex", "nubes.webp"); assert b.write(f), b.geterror(); print("nubes", os.path.getsize(f) // 1024, "KB", round(time.time() - t0), "s")
