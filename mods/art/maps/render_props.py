"""Planche de contrôle des décors (Blender) : importe des .obj et les rend côte à côte.

    D:\\Blender\\blender.exe -b --python mods\\art\\maps\\render_props.py -- <dossier des .obj> <image.png> [noms...]
"""
import math
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
src, out = argv[0], argv[1]
names = argv[2:] or sorted(os.path.splitext(f)[0] for f in os.listdir(src) if f.endswith(".obj"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
objs = []
x = 0.0
for n in names:
    bpy.ops.wm.obj_import(filepath=os.path.join(src, n + ".obj"), forward_axis="NEGATIVE_Z", up_axis="Y")
    o = bpy.context.selected_objects[0]
    o.name = n
    o.rotation_euler.z = math.pi / 2  # face -x du jeu vers la caméra
    dims = o.dimensions
    w = max(dims.x, dims.y)
    o.location.x = x + w / 2
    x += w + 150
    objs.append(o)
    for slot in o.material_slots:
        mat = slot.material
        if mat and mat.node_tree:
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            tex = [nd for nd in mat.node_tree.nodes if nd.type == "TEX_IMAGE"]
            if bsdf and tex:
                mat.node_tree.links.new(tex[0].outputs["Alpha"], bsdf.inputs["Alpha"])
                bsdf.inputs["Roughness"].default_value = 0.9
                try:
                    mat.surface_render_method = "DITHERED"
                except Exception:
                    pass

total = x
hmax = max(o.dimensions.z for o in objs)
# sol
bpy.ops.mesh.primitive_plane_add(size=1, location=(total / 2, 0, 0))
g = bpy.context.object
g.scale = (total * 1.3, 3000, 1)
gm = bpy.data.materials.new("sol")
gm.diffuse_color = (0.35, 0.5, 0.3, 1)
g.data.materials.append(gm)
# soleil et ciel
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 4.0
so = bpy.data.objects.new("sun", sun)
so.rotation_euler = (math.radians(50), 0, math.radians(-40))
scene.collection.objects.link(so)
world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.7, 0.8, 0.95, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
scene.world = world
# caméra : de face, un peu en hauteur (comme la caméra du jeu, qui regarde vers +x de la map = -y ici)
cam = bpy.data.cameras.new("cam")
cam.type = "ORTHO"
cam.clip_end = 200000
cam.ortho_scale = max(total, hmax * 2.2) * 1.05
co = bpy.data.objects.new("cam", cam)
co.location = (total / 2, -6000, hmax * 0.5 + 2600)
co.rotation_euler = (math.radians(68), 0, 0)
scene.collection.objects.link(co)
scene.camera = co
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1800
scene.render.resolution_y = int(1800 * max(0.35, min(1.0, hmax * 2.4 / total)))
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
