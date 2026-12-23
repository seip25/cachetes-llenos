"""Copias .glb de los modelos, para abrirlos en otro motor o visor. El juego NO las usa: carga modelos/bosque.js, que
abre con doble clic y sin servidor (un .glb con Draco necesita servidor y un decodificador aparte).

Se corre dentro de Blender, después de haber generado las piezas. Escala: 1 unidad del juego = 1 m en el .glb (y representa unos 20 cm).
La patita sale con su esqueleto (brazo > mano > dedos) y con sus clips, uno por animación: reposo, andar, galope, salto, caer,
colgada, trepar, sostener, juntar, escarbar, dejar y golpe. Los clips nacen en el juego (PATAS, en index.html) y llegan acá por
patita_clips.json; si cambian, se vuelven a pasar con hornear_clips.js. El origen es el ojo de Canela. Las cáscaras de pelo las
arma el juego, no van en el archivo.
"""
SALIDA = os.environ.get("CACHETES_GLB") or os.path.join(DESTINO, "glb"); os.makedirs(SALIDA, exist_ok=True)      # carpeta de salida
PIEZAS = ["Tocon", "Raiz", "Bellota", "Racimo", "Repisa", "Farol", "Patita"]


def con_huesos(ob, nombre):
    """arma el esqueleto con los mismos huesos y pesos que usa el juego"""
    z = np.load(os.path.join(DESTINO, nombre + ".npz")); hu = json.loads(str(z["_info"]))["huesos"]; ar = bpy.data.armatures.new(nombre + "_huesos"); ao = bpy.data.objects.new(nombre + "_huesos", ar); bpy.context.scene.collection.objects.link(ao); usar(ao); bpy.ops.object.mode_set(mode="EDIT")
    for i, (n, padre, c) in enumerate(hu):
        b = ar.edit_bones.new(n); b.head = c; hijo = next((h[2] for h in hu if h[1] == n), None); b.tail = hijo if hijo and np.linalg.norm(np.subtract(hijo, c)) > .01 else (c[0], c[1], c[2] - .05)
        if padre: b.parent = ar.edit_bones[padre]
    bpy.ops.object.mode_set(mode="OBJECT"); P, J, W = z["P"], z["J"], z["W"]; me = ob.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); ix = {tuple(k): i for i, k in enumerate(np.round(P * 1e4).astype(int).tolist())}
    for n, _, _ in hu: ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)
    for v, k in enumerate(np.round(co.reshape(-1, 3) * 1e4).astype(int).tolist()):
        i = ix.get(tuple(k))
        if i is not None:
            for j, w in zip(J[i], W[i]):
                if w > 0: ob.vertex_groups[hu[int(j)][0]].add([v], float(w), "REPLACE")
    ao.rotation_euler = ob.rotation_euler; ob.parent = ao; ob.rotation_euler = (0, 0, 0); m = ob.modifiers.new("huesos", "ARMATURE"); m.object = ao; return ao


def animar(ao, hu, clips):
    """una acción y una pista por clip, con el mismo nombre que en el juego. Allá los huesos no tienen giro propio: acá se pasa al de cada hueso"""
    from mathutils import Matrix, Quaternion, Vector
    c = {h[0]: Vector(h[2]) for h in hu}; padre = {h[0]: h[1] for h in hu}; L = {n: ao.data.bones[n].matrix_local.copy() for n in c}; ad = ao.animation_data_create(); acciones = []; mov = Matrix.Translation; giro = lambda x, y, z, w: Quaternion((w, x, y, z)).to_matrix().to_4x4()
    for nombre, k in clips.items():
        ac = bpy.data.actions.new(nombre); ad.action = ac; acciones.append(ac); N = len(k["cuadros"]) - 1
        for i, q in enumerate(k["cuadros"]):
            G = {"brazo": mov(q[:3]) @ giro(*q[3:7]) @ mov(c["brazo"])}; G["mano"] = G["brazo"] @ mov(c["mano"] - c["brazo"]) @ giro(*q[7:11]); G["dedos"] = G["mano"] @ mov(c["dedos"] - c["mano"]) @ Matrix.Rotation(q[11], 4, "X") @ Matrix.Diagonal((q[12], 1, 1, 1))
            M = {n: G[n] @ mov(-c[n]) @ L[n] for n in c}
            for n in c:
                b = ao.pose.bones[n]; p = padre[n]; b.rotation_mode = "QUATERNION"; b.matrix_basis = (L[p].inverted() @ L[n]).inverted() @ M[p].inverted() @ M[n] if p else L[n].inverted() @ M[n]
                for v in ("location", "rotation_quaternion", "scale"): b.keyframe_insert(v, frame=1 + i / N * k["dura"] * bpy.context.scene.render.fps)
        t = ad.nla_tracks.new(); t.name = nombre; st = t.strips.new(nombre, 1, ac); st.name = nombre
        if hasattr(st, "action_slot") and not st.action_slot and len(ac.slots): st.action_slot = ac.slots[0]
    ad.action = None; return acciones


for n in PIEZAS:
    ob = bpy.data.objects.get(n)
    if not ob: print("falta", n); continue
    p0, r0 = ob.location.copy(), ob.rotation_euler.copy(); ob.location = (0, 0, 0); ao = con_huesos(ob, "patita") if n == "Patita" else None; usar(ob)
    acciones = []; clips = os.path.join(os.environ.get("CACHETES_CLIPS", ""), "patita_clips.json")
    if ao:
        ao.select_set(True)
        if os.path.exists(clips): acciones = animar(ao, json.loads(str(np.load(os.path.join(DESTINO, "patita.npz"))["_info"]))["huesos"], json.load(open(clips, encoding="utf-8")))
    f = os.path.join(SALIDA, n.lower() + ".glb"); bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", use_selection=True, export_yup=True, export_apply=ao is None, export_animations=bool(acciones), export_animation_mode="NLA_TRACKS", export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
    if ao: ob.parent = None; ob.modifiers.remove(ob.modifiers["huesos"]); bpy.data.objects.remove(ao)
    for a in acciones: bpy.data.actions.remove(a)
    ob.location, ob.rotation_euler = p0, r0; print(n.lower() + ".glb", os.path.getsize(f) // 1024, "KB")
