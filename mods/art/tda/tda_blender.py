"""Passerelle .3DA <-> Blender (à lancer dans Blender : blender -b --python ...).

import_model : armature (pose de liaison tirée de Model.bind_matrices), maillages skinnés (LOD 0..2) avec UV,
groupes de sommets par os et texture. Axes : le .3DA a Y en haut ; on garde les coordonnées telles quelles et on
tourne l'objet racine de +90° autour de X pour l'affichage Blender (Z en haut).

export_meshes : relit les objets maillage d'une scène et renvoie {nom de nœud: tda.Mesh} prêts pour
Model.replace_meshes.
"""
import os
import sys
import math

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tda  # noqa: E402


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _material(name, tex_path):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if tex_path and os.path.exists(tex_path):
        img = bpy.data.images.load(tex_path, check_existing=True)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = 0.8
    return mat


def import_model(path, texture=None, lods=(0, 1, 2), name=None):
    m = tda.Model(path)
    bind = m.bind_matrices()
    name = name or os.path.splitext(os.path.basename(path))[0]
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.rotation_euler = (math.radians(90), 0, 0)

    # --- armature en pose de liaison ---
    arm_data = bpy.data.armatures.new(name + "_rig")
    arm = bpy.data.objects.new(name + "_rig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    arm.parent = root
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    ebones = {}
    for b, (s, R, t, res) in sorted(bind.items()):
        node = m.nodes[b]
        eb = arm_data.edit_bones.new(node.name)
        head = Vector(t)
        axis = Vector(R[:, 0]) * s  # axe X local du Biped
        eb.head = head
        eb.tail = head + axis * 4.0
        z = Vector(R[:, 2])
        eb.align_roll(z)
        ebones[b] = eb
    for b, eb in ebones.items():
        p = m.nodes[b].parent
        while p != 0xFFFF and p not in ebones:
            p = m.nodes[p].parent
        if p != 0xFFFF:
            eb.parent = ebones[p]
    # longueur des os : jusqu'au premier enfant s'il est dans l'axe
    for b, eb in ebones.items():
        kids = [c for c in ebones.values() if c.parent == eb]
        if kids:
            d = (kids[0].head - eb.head).length
            if d > 0.5:
                eb.tail = eb.head + (eb.tail - eb.head).normalized() * d
    bpy.ops.object.mode_set(mode="OBJECT")

    objs = []
    skinned = m.skinned()
    for lod, n in enumerate(skinned):
        if lod not in lods:
            continue
        me = n.mesh
        mesh = bpy.data.meshes.new(n.name)
        mesh.from_pydata(me.verts.tolist(), [], me.faces.astype(int).tolist())
        mesh.update()
        uv = mesh.uv_layers.new(name="UVMap")
        uvs = me.uvs
        loops = np.zeros((len(mesh.loops), 2), np.float32)
        for fi, poly in enumerate(mesh.polygons):
            for c, li in enumerate(poly.loop_indices):
                u, v = uvs[me.tfaces[fi][c]]
                loops[li] = (u, 1.0 - v)
        uv.data.foreach_set("uv", loops.ravel())
        mesh.attributes.new("tda_fmat", "INT", "FACE").data.foreach_set("value", me.fmat.astype(np.int32))
        ob = bpy.data.objects.new(n.name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = root
        mat = _material(n.name + "_mat", texture)
        mesh.materials.append(mat)
        for b in bind:
            ob.vertex_groups.new(name=m.nodes[b].name)
        for k, e in enumerate(me.skin):
            for b, w in ((int(e["b0"]), float(e["w0"])), (int(e["b1"]), float(e["w1"]))):
                if w > 0 and b in bind:
                    ob.vertex_groups[m.nodes[b].name].add([k], w, "ADD")
        mod = ob.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
        for p in mesh.polygons:
            p.use_smooth = True
        ob["tda_lod"] = lod
        ob["tda_node"] = n.name
        if lod > 0:
            ob.location.x = 90 * lod  # LOD décalés pour les voir côte à côte
        objs.append(ob)
    return m, bind, root, arm, objs


def export_mesh(ob, model, bind):
    """Objet Blender (coordonnées .3DA, sans transformation propre) -> tda.Mesh skinné."""
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = ob.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    uv_lay = bm.loops.layers.uv.active
    verts = np.array([v.co[:] for v in bm.verts], np.float64)
    faces = np.array([[l.vert.index for l in f.loops] for f in bm.faces], np.int64)
    # UV : un sommet de texture par couple (uv) distinct
    uv_index, uvs, tfaces = {}, [], []
    for f in bm.faces:
        tri = []
        for l in f.loops:
            u, v = l[uv_lay].uv
            key = (round(u, 5), round(1.0 - v, 5))
            if key not in uv_index:
                uv_index[key] = len(uvs)
                uvs.append(key)
            tri.append(uv_index[key])
        tfaces.append(tri)
    fmat_lay = bm.faces.layers.int.get("tda_fmat")
    fmat = np.array([f[fmat_lay] if fmat_lay else 0 for f in bm.faces], np.uint16)
    name_to_node = {model.nodes[b].name: b for b in bind}
    deform = bm.verts.layers.deform.active
    weights = []
    for v in bm.verts:
        ws = []
        if deform:
            for gi, w in v[deform].items():
                gname = ob.vertex_groups[gi].name
                if gname in name_to_node and w > 1e-4:
                    ws.append((name_to_node[gname], w))
        if not ws:
            raise ValueError(f"{ob.name} : sommet {v.index} sans os")
        weights.append(ws)
    bm.free()
    norms = tda.vertex_normals(verts, faces)
    m = tda.Mesh(verts, norms, faces, fmat, np.array(tfaces), np.array(uvs))
    m.skin = tda.make_skin(verts, weights, bind)
    return m


def render_views(path_prefix, objs, views=((0, "face"), (90, "profil"), (180, "dos"), (35, "3q")), res=512,
                 focus=None):
    """focus : (centre (x,y,z) en coordonnées .3DA, taille) pour un gros plan."""
    """Rendus Workbench (texture) de la sélection, caméra orthographique tournant autour de Z."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.render.resolution_x = scene.render.resolution_y = res
    scene.render.film_transparent = False
    scene.world = scene.world or bpy.data.worlds.new("w")
    # boîte englobante (monde)
    pts = []
    for ob in objs:
        pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    center = (lo + hi) / 2
    size = max(hi - lo) * 1.15
    if focus:
        (fx, fy, fz), size = focus
        center = Vector((fx, -fz, fy))  # .3DA (Y haut, Z avant) -> monde après +90° en X
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = size
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    hidden = [o for o in scene.objects if o.type == "MESH" and o not in objs]
    for o in hidden:
        o.hide_render = True
    out = []
    for ang, tag in views:
        a = math.radians(ang)
        # face : caméra devant (-Y monde, le .3DA regarde vers +Z local, soit -Y après la rotation de 90° en X ?)
        d = Vector((math.sin(a), -math.cos(a), 0.15)).normalized()
        cam.location = center + d * size * 3
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        p = f"{path_prefix}_{tag}.png"
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        out.append(p)
    for o in hidden:
        o.hide_render = False
    bpy.data.objects.remove(cam)
    return out
