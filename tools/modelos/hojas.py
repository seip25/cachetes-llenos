"""Ramitas con hojas (atlas 2×2) hechas con fotos CC0 de hojas y dibujadas con Cycles.

Uso: blender -b --factory-startup -P hojas.py -- CARPETA_POLYHAVEN CARPETA_DE_PARTES
El color queda casi neutro: el tono de cada árbol lo pone el juego.
"""
import bpy, os, sys, math
import numpy as np
import OpenImageIO as oi

ph, partes = map(os.path.abspath, sys.argv[sys.argv.index("--") + 1:][:2]); sal = os.path.join(partes, "tex"); rg = np.random.default_rng(12); RES, HOJA = 1536, .66     # tamaño del atlas y de cada hoja
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# hojas limpias de la foto: centro, medio largo, medio ancho y giro (en fracciones de la imagen)
FOTO = [(172, 446, 36, 21, 0), (157, 219, 38, 19.5, 0), (164, 278, 37, 20, -.1), (63, 174, 33, 20, 0), (168, 384, 37, 20, .05), (60, 309, 36, 20, -.22)]


def material(nombre, tex=None, col=(.2, .13, .07)):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; t = m.node_tree; n = t.nodes; n.clear(); out = n.new("ShaderNodeOutputMaterial"); d = n.new("ShaderNodeBsdfDiffuse"); a = n.new("ShaderNodeVertexColor"); a.layer_name = "C"
    if tex:
        i = n.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(tex); bw = n.new("ShaderNodeRGBToBW"); cr = n.new("ShaderNodeMapRange"); cr.inputs[1].default_value = .07; cr.inputs[2].default_value = .30; cr.inputs[3].default_value = .38; cr.inputs[4].default_value = 1.
        mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
        t.links.new(i.outputs[0], bw.inputs[0]); t.links.new(bw.outputs[0], cr.inputs[0]); ins = [s for s in mx.inputs if s.type == "RGBA"]; t.links.new(cr.outputs[0], ins[0]); t.links.new(a.outputs[0], ins[1]); c = next(s for s in mx.outputs if s.type == "RGBA")
        tr = n.new("ShaderNodeBsdfTranslucent"); ad = n.new("ShaderNodeMixShader"); ad.inputs[0].default_value = .3; t.links.new(c, d.inputs[0]); t.links.new(c, tr.inputs[0]); t.links.new(d.outputs[0], ad.inputs[1]); t.links.new(tr.outputs[0], ad.inputs[2]); t.links.new(ad.outputs[0], out.inputs[0])
    else: d.inputs[0].default_value = (*col, 1); t.links.new(d.outputs[0], out.inputs[0])
    return m


class Malla:
    def __init__(s): s.P, s.F, s.UV, s.C, s.M = [], [], [], [], []

    def hoja(s, p, d, up, largo, ancho, color, curva):
        d = d / np.linalg.norm(d); l = np.cross(d, up); l /= np.linalg.norm(l); u = np.cross(l, d); cx, cy, hl, hw, g = FOTO[rg.integers(len(FOTO))]; o = len(s.P); N = 9; dob = rg.uniform(.05, .35); tw = rg.normal(0, .25)
        for i in range(N + 1):
            t = i / N; w = math.sin(math.pi * t ** .8) ** .75 * (1 - .15 * t) if 0 < t < 1 else .02
            for k in (-1, 0, 1):
                q = p + d * largo * t + u * (-curva * t * t * largo + dob * abs(k) * w * ancho) + (l * math.cos(tw * t) + u * math.sin(tw * t)) * k * w * ancho
                a, b = (1 - 2 * t) * hl * .97, k * w * hw * .93; s.P.append(q); s.UV.append(((cx + a * math.cos(g) - b * math.sin(g)) / 480, 1 - (cy + a * math.sin(g) + b * math.cos(g)) / 480)); s.C.append((*color, 1))
        for i in range(N):
            for k in (0, 1): a = o + i * 3 + k; s.F.append((a, a + 1, a + 4, a + 3)); s.M.append(0)

    def palo(s, pts, r0, r1):
        o = len(s.P); n = len(pts)
        for i, p in enumerate(pts):
            d = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; d = d / np.linalg.norm(d); a = np.cross(d, [0, 0, 1.]); a /= np.linalg.norm(a) + 1e-6; b = np.cross(d, a); r = r0 + (r1 - r0) * i / (n - 1)
            for j in range(6): an = j / 6 * 2 * math.pi; s.P.append(p + (a * math.cos(an) + b * math.sin(an)) * r); s.UV.append((0, 0)); s.C.append((1, 1, 1, 1))
        for i in range(n - 1):
            for j in range(6): a, b = o + i * 6 + j, o + i * 6 + (j + 1) % 6; s.F.append((a, b, b + 6, a + 6)); s.M.append(1)


def ramita(s, ox, oy, tipo):
    """crece desde abajo al centro de la celda; x,y en el plano del dibujo, z hacia la cámara"""
    ini = len(s.P)
    def rama(p, ang, largo, r, nivel):
        n = 17 if nivel == 0 else 12 if nivel == 1 else 9; pts = [p]; a = ang; cv = rg.normal(0, .3); lado = 1 if tipo % 2 else -1
        for i in range(n): a += cv / n + rg.normal(0, .07); pts.append(pts[-1] + np.array([math.sin(a), math.cos(a), rg.normal(0, .15)]) * largo / n)
        s.palo(pts, r, r * .3)
        for i in range(1, n + 1):
            t = i / n
            if nivel < 2 and 1 < i < n and (i % 2 == 0 and (nivel == 0 or i % 4 == 0) or nivel == 0 and tipo > 1): lado = -lado; rama(pts[i], a + lado * rg.uniform(.7, 1.05), largo * (rg.uniform(.42, .56) * (1.15 - .75 * t)), r * .55, nivel + 1)
            if nivel == 0 and i < 4: continue
            for q in ((-1, 1) if nivel and i % 3 or i == n else (rg.choice([-1, 1]),)):
                b = a + q * rg.uniform(.4, 1.2) * (1 if i < n else .5); d = np.array([math.sin(b), math.cos(b), rg.normal(0, .5)]); base = rg.uniform(.8, 1.06); am = rg.random() ** 3 * .22
                s.hoja(pts[i] + np.array([0, 0, rg.normal(0, .03)]), d, np.array([rg.normal(0, .4), rg.normal(.15, .4), 1.]), rg.uniform(.07, .13) * HOJA * (.88 if tipo % 2 else 1), rg.uniform(.026, .038) * HOJA, (base * (.96 + am), base, base * (.84 - am)), rg.uniform(.0, .55))
    rama(np.array([0, 0, 0.]), rg.normal(0, .06), .74, .0075, 0)
    q = np.array(s.P[ini:]); k = min(.48 / np.abs(q[:, 0]).max(), .97 / q[:, 1].max()); print("escala", k)
    for i in range(ini, len(s.P)): s.P[i] = np.array([ox + .5 + s.P[i][0] * k, max(oy + .002, oy + .004 + s.P[i][1] * k), s.P[i][2] * k])


s = Malla()
for i in range(4): ramita(s, (i % 2) * 1.0, (i // 2) * 1.0, i)
P = np.array(s.P); me = bpy.data.meshes.new("ramitas"); me.from_pydata([tuple(p) for p in P], [], s.F)
uv = me.uv_layers.new(name="U"); ca = me.color_attributes.new("C", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.array(s.C, np.float32).ravel())
li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); uv.data.foreach_set("uv", np.array(s.UV, np.float32)[li].ravel()); me.polygons.foreach_set("material_index", s.M); me.polygons.foreach_set("use_smooth", [True] * len(s.F))
me.materials.append(material("hoja", os.path.join(ph, "tree_small_02_leaves_diff.jpg"))); me.materials.append(material("palo", col=(.30, .24, .17))); ob = bpy.data.objects.new("ramitas", me); sc.collection.objects.link(ob)
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = 2; co = bpy.data.objects.new("c", cam); co.location = (1, 1, 5); sc.collection.objects.link(co); sc.camera = co
su = bpy.data.lights.new("s", "SUN"); su.energy = 2.0; su.angle = .5; so = bpy.data.objects.new("s", su); so.rotation_euler = (-.75, .35, 0); sc.collection.objects.link(so)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (1, 1, 1, 1); next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[1].default_value = .55
r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = False; r.resolution_x = r.resolution_y = RES; r.film_transparent = True; r.filter_size = 1.2; sc.view_settings.view_transform = "Standard"; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
png = os.path.join(partes, "ramitas.png"); r.filepath = png; bpy.ops.render.render(write_still=True)
# color derramado bajo los bordes transparentes, para que no asome un filo oscuro de lejos
b = oi.ImageBuf(png); a = b.get_pixels(oi.FLOAT); al = a[..., 3:]; rgb = a[..., :3]
if b.spec().get_int_attribute("oiio:UnassociatedAlpha", 0) == 0: rgb = np.where(al > .01, rgb / np.maximum(al, .01), 0)
R, Wt = rgb * al, al.copy()
for k in (1, 2, 4, 8, 16, 32):
    for ax in (0, 1):
        R = R + .5 * (np.roll(R, k, ax) + np.roll(R, -k, ax)) * .6; Wt = Wt + .5 * (np.roll(Wt, k, ax) + np.roll(Wt, -k, ax)) * .6
rel = R / np.maximum(Wt, 1e-5); rgb = rgb * al + rel * (1 - al); m = (rgb * al).sum((0, 1)) / al.sum(); print("medio", m)
o = np.concatenate([np.clip(rgb, 0, 1), al], 2).astype(np.float32); sp = oi.ImageSpec(RES, RES, 4, "uint8"); sp.attribute("Compression", "webp:80"); sp.alpha_channel = 3; sp.attribute("oiio:UnassociatedAlpha", 1); f = oi.ImageBuf(sp); f.set_pixels(sp.roi, np.ascontiguousarray(o)); d = os.path.join(sal, "ramitas.webp"); assert f.write(d), f.geterror(); print("ramitas", os.path.getsize(d) // 1024, "KB", "cobertura", float((al > .5).mean()))
