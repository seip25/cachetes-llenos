"""Herramientas para esculpir los modelos del juego en Blender.

Los cuerpos se arman sumando volúmenes que se funden entre sí (campos de distancia) y se
convierten en una sola malla. El mismo volumen que da la forma dice a qué hueso sigue cada
vértice, así las articulaciones doblan suave sin pintar pesos a mano.
"""
import bpy, bmesh, json, os
import numpy as np
import openvdb as vdb

DESTINO = os.environ.get("CACHETES_PARTES") or globals().get("PARTES") or bpy.app.tempdir
v3 = lambda *a: np.array(a, np.float32)
mezcla = lambda a, b, t: a + (b - a) * t
suave = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


# ---------- ruido ----------
def _h(ix, iy, iz):
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz.astype(np.int64) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((n ^ (n >> 15)) & 0xFFFFFF).astype(np.float32) / 16777216


def ruido(p, f=1., s=0):
    """Ruido de valor en 3D, 0..1. p: (...,3)"""
    q = np.asarray(p, np.float32) * f + s * 17.13
    i = np.floor(q).astype(np.int64); u = q - i; u = u * u * (3 - 2 * u); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (u[..., 0] if a else 1 - u[..., 0]) * (u[..., 1] if b else 1 - u[..., 1]) * (u[..., 2] if c else 1 - u[..., 2])
                r = r + w * _h(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c)
    return r


def fbm(p, f=1., oct=4, s=0):
    r = 0; a = .5; t = 0
    for o in range(oct):
        r = r + a * ruido(p, f * 2.03 ** o, s + o); t += a; a *= .5
    return r / t


# ---------- volúmenes ----------
def rot(rx=0, ry=0, rz=0):
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])).astype(np.float32)


def elipsoide(c, r, R=None):
    c, r = v3(*c), v3(*r)
    m = float(r.max())
    def f(P):
        q = P - c
        if R is not None: q = q @ R          # al espacio local
        k0 = np.sqrt(((q / r) ** 2).sum(-1)); k1 = np.sqrt(((q / (r * r)) ** 2).sum(-1))
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    return f, c - m, c + m


def cono(a, b, ra, rb):
    """cápsula con radio distinto en cada punta"""
    a, b = v3(*a), v3(*b); ba = b - a; l2 = float(ba @ ba); rr = ra - rb; a2 = l2 - rr * rr; il2 = 1 / l2
    def f(P):
        pa = P - a; y = pa @ ba; z = y - l2
        x = pa * l2 - y[..., None] * ba; x2 = (x * x).sum(-1); y2 = y * y * l2; z2 = z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d = (np.sqrt(x2 * a2 * il2) + y * rr) * il2 - ra
        d = np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) * il2 - rb, d)
        return np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) * il2 - ra, d)
    m = max(ra, rb)
    return f, np.minimum(a, b) - m, np.maximum(a, b) + m


def triangulo(c, R, base, alto, fino, curva=0.):
    """triángulo grueso con punta redondeada: base en c, crece hacia +Y local"""
    c = v3(*c); g, _, _ = cono((0, 0, 0), (0, alto, 0), base, base * .16)
    def f(P):
        q = (P - c) @ R; q = np.stack([q[..., 0], q[..., 1], (q[..., 2] - curva * q[..., 0] ** 2 / base) / fino], -1); return g(q) * np.where(np.abs(q[..., 2]) > base * .3, max(fino, .35), .8)
    m = alto + base * 1.2; return f, c - m, c + m


class Cuerpo:
    def __init__(s, lo, hi, vox):
        s.lo, s.vox = v3(*lo), vox
        s.n = np.ceil((v3(*hi) - s.lo) / vox).astype(int) + 1
        s.ax = [s.lo[i] + np.arange(s.n[i], dtype=np.float32) * vox for i in range(3)]
        s.d = np.full(s.n, 1., np.float32); s.prims = []

    def _reg(s, lo, hi, m):
        a = np.clip(np.floor((lo - m - s.lo) / s.vox).astype(int), 0, s.n - 1); b = np.clip(np.ceil((hi + m - s.lo) / s.vox).astype(int) + 1, 1, s.n)
        sl = tuple(slice(i, j) for i, j in zip(a, b))
        return sl, np.stack(np.meshgrid(*[s.ax[i][sl[i]] for i in range(3)], indexing="ij"), -1)

    def mas(s, p, hueso, k=.03):
        f, lo, hi = p; sl, P = s._reg(lo, hi, k + s.vox * 4); d = f(P); a = s.d[sl]
        h = np.maximum(k - np.abs(a - d), 0) / k
        s.d[sl] = np.minimum(a, d) - h * h * k * .25; s.prims.append((f, hueso)); return s

    def menos(s, p, k=.01):
        f, lo, hi = p; sl, P = s._reg(lo, hi, k + s.vox * 4); d = -f(P); a = s.d[sl]
        h = np.maximum(k - np.abs(a - d), 0) / k
        s.d[sl] = np.maximum(a, d) + h * h * k * .25; return s

    def par(s, hacer):
        """repite de los dos lados: hacer(lado, sufijo)"""
        for l, t in ((-1, "I"), (1, "D")): hacer(l, t)
        return s

    def leer(s, P):
        q = np.clip((P - s.lo) / s.vox, 0, s.n - 1.001); i = q.astype(int); u = q - i; r = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = (u[:, 0] if a else 1 - u[:, 0]) * (u[:, 1] if b else 1 - u[:, 1]) * (u[:, 2] if c else 1 - u[:, 2])
                    r = r + w * s.d[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c]
        return r

    def malla(s, nombre, caras):
        """malla de Blender reducida a `caras` triángulos, con UV de densidad pareja"""
        g = vdb.FloatGrid(1.); g.copyFromArray(np.clip(s.d, -1, 1)); g.gridClass = vdb.GridClass.LEVEL_SET
        pts, tri, quad = g.convertToPolygons(isovalue=0., adaptivity=0.)
        pts = pts * s.vox + s.lo
        ob = objeto(nombre, pts, [t[::-1] for t in tri.tolist()] + [q[::-1] for q in quad.tolist()])
        # quedarse con la pieza grande
        bm = bmesh.new(); bm.from_mesh(ob.data); vis = set(); mejor = []
        for v0 in bm.verts:
            if v0 in vis: continue
            pila = [v0]; vis.add(v0); isla = []
            while pila:
                v = pila.pop(); isla.append(v)
                for e in v.link_edges:
                    o = e.other_vert(v)
                    if o not in vis: vis.add(o); pila.append(o)
            if len(isla) > len(mejor): mejor = isla
        m = set(mejor); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in m], context="VERTS"); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
        usar(ob); md = ob.modifiers.new("menos", "DECIMATE"); md.ratio = min(1, caras / len(ob.data.polygons)); bpy.ops.object.modifier_apply(modifier=md.name)
        return ob

    def normales(s, P):
        e = s.vox * 1.2; n = np.stack([s.leer(P + v3(*(e * (j == i) for j in range(3)))) - s.leer(P - v3(*(e * (j == i) for j in range(3)))) for i in range(3)], -1)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)

    def oclusion(s, P, N, r):
        o = 0; t = 0
        for i in range(1, 7):
            h = r * i / 6; w = .8 ** i; o = o + w * np.clip(h - s.leer(P + N * h), 0, h) / h; t += w
        return np.clip(1 - o / t * 1.15, 0, 1)

    def pesos(s, P, huesos, tau):
        D = np.full((len(P), len(huesos)), 9., np.float32); ix = {h: i for i, h in enumerate(huesos)}
        for f, h in s.prims:
            if h: D[:, ix[h]] = np.minimum(D[:, ix[h]], f(P))
        W = np.exp(-(D - D.min(1, keepdims=True)) / tau); return mejores(W)


def mejores(W):
    j = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, j, 1)
    if j.shape[1] < 4: j = np.pad(j, ((0, 0), (0, 4 - j.shape[1]))); w = np.pad(w, ((0, 0), (0, 4 - w.shape[1])))
    w = np.where(w < .02, 0, w); return j, w / w.sum(1, keepdims=True)


# ---------- Blender ----------
def usar(ob):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob


def coleccion(n):
    c = bpy.data.collections.get(n) or bpy.data.collections.new(n)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    for o in list(c.objects): bpy.data.objects.remove(o)
    return c


def objeto(n, pts, caras, col=None):
    if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
    me = bpy.data.meshes.new(n); me.from_pydata(np.asarray(pts).tolist(), [], [list(c) for c in caras]); me.update()
    ob = bpy.data.objects.new(n, me); (col or bpy.context.scene.collection).objects.link(ob); return ob


def desplegar(ob, angulo=1.15):
    usar(ob); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=angulo, island_margin=.002); bpy.ops.object.mode_set(mode="OBJECT")


def leer_malla(ob):
    """vértices separados por costura de UV: P, uv (1 unidad = 1 unidad de mundo), índices, vértice de origen"""
    me = ob.data; n = len(me.loops)
    vi = np.empty(n, np.int32); me.loops.foreach_get("vertex_index", vi)
    uv = np.empty(n * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    T = vi.reshape(-1, 3); U = uv.reshape(-1, 3, 2)
    aw = np.linalg.norm(np.cross(co[T[:, 1]] - co[T[:, 0]], co[T[:, 2]] - co[T[:, 0]]), axis=1).sum()
    e1, e2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; au = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum()
    uv = uv * np.sqrt(aw / max(au, 1e-9))
    cl = np.column_stack([vi, np.round(uv * 2e4).astype(np.int64)]); _, a, inv = np.unique(cl, axis=0, return_index=True, return_inverse=True)
    return co[vi[a]], uv[a], inv.reshape(-1).astype(np.uint32), vi[a]


def guardar(nombre, info=None, **attrs):
    """deja la pieza lista para empaquetar"""
    np.savez(os.path.join(DESTINO, nombre + ".npz"), _info=json.dumps(info or {}), **attrs)
    print(nombre, {k: v.shape for k, v in attrs.items()})
