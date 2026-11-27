"""Render honest 1920x1080 reference images of the real models for listing media (Blender background).

    blender -b --factory-startup --python render_references.py -- <file.blend> <out_dir> [--pack]

Opens the .blend read-only (never saves). Per mesh object:
  <Name>_01_Hero.png (3/4 front, slightly above), _02_Front, _03_Side, _04_Back, _05_Wireframe (clay + glowing wire)
  and <Name>_uv.json (UV edges + stats) for uv_sheet.py.
--pack additionally renders Pack_00_Lineup.png with all objects side by side.
Lighting: dusky blue world, warm key from the front-left (where the camera is), cool rim from behind.
Camera is kept high enough that the ground's horizon never shows; adjust PAD if a model looks small/cropped.
"""
import bpy, sys, os, math, json
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
blend, out = args[0], args[1]; pack = "--pack" in args
PAD = 0.9
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False)
sc = bpy.context.scene
objs = sorted([o for o in bpy.data.objects if o.type == 'MESH'], key=lambda o: o.name)

def uv_dump(o):
    me = o.data; uv = me.uv_layers.active.data; edges = set()
    for p in me.polygons:
        li = list(p.loop_indices)
        for a, b in zip(li, li[1:] + li[:1]):
            ua, ub = tuple(round(c, 5) for c in uv[a].uv), tuple(round(c, 5) for c in uv[b].uv)
            edges.add((ua, ub) if ua <= ub else (ub, ua))
    tex = None
    for s in o.material_slots:
        if s.material and s.material.node_tree:
            for n in s.material.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image: tex = bpy.path.abspath(n.image.filepath); break
        if tex: break
    info = {"name": o.name, "tris": sum(len(p.vertices) - 2 for p in me.polygons), "verts": len(me.vertices),
            "dims": [round(d, 2) for d in o.dimensions], "texture": tex}
    json.dump({"info": info, "edges": list(edges)}, open(os.path.join(out, f"{o.name}_uv.json"), "w"))
for o in objs: uv_dump(o)

sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 1920; sc.render.resolution_y = 1080
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
w = bpy.data.worlds.new("Dusk"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.05, 0.06, 0.12, 1); bg.inputs["Strength"].default_value = 1.6
bpy.ops.mesh.primitive_plane_add(size=5000, location=(0, 0, -0.002))
gm = bpy.data.materials.new("Ground"); gm.use_nodes = True
gb = gm.node_tree.nodes["Principled BSDF"]; gb.inputs["Base Color"].default_value = (0.04, 0.04, 0.05, 1); gb.inputs["Roughness"].default_value = 0.5
bpy.context.active_object.data.materials.append(gm)
def sun(name, energy, color, rot):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = energy; l.color = color; l.angle = math.radians(3)
    so = bpy.data.objects.new(name, l); sc.collection.objects.link(so); so.rotation_euler = [math.radians(a) for a in rot]
sun("Key", 3.4, (1.0, 0.82, 0.65), (50, 0, -35)); sun("Rim", 2.0, (0.6, 0.72, 1.0), (60, 0, 165)); sun("Fill", 1.0, (0.85, 0.88, 1.0), (70, 0, 40))
camd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", camd); sc.collection.objects.link(cam); sc.camera = cam
camd.lens = 60; camd.clip_end = 2000
fov = 2 * math.atan((36 * 1080 / 1920) / 2 / camd.lens)

def bounds(lst):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in lst:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi
def shoot(lst, path, d, pad=PAD):
    lo, hi = bounds(lst); ctr = (lo + hi) / 2; r = (hi - lo).length / 2
    for o in objs: o.hide_render = o not in lst
    cam.location = ctr + Vector(d).normalized() * (r * pad / math.sin(fov / 2))
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

if pack and len(objs) > 1:
    camd.lens = 50; fov = 2 * math.atan((36 * 1080 / 1920) / 2 / camd.lens)
    shoot(objs, os.path.join(out, "Pack_00_Lineup.png"), (0, -1.0, 0.38), 0.66)
    camd.lens = 60; fov = 2 * math.atan((36 * 1080 / 1920) / 2 / camd.lens)
for o in objs:
    n = o.name
    shoot([o], os.path.join(out, f"{n}_01_Hero.png"), (-0.6, -1.0, 0.3))
    shoot([o], os.path.join(out, f"{n}_02_Front.png"), (0, -1.0, 0.3))
    shoot([o], os.path.join(out, f"{n}_03_Side.png"), (1.0, 0, 0.3))
    shoot([o], os.path.join(out, f"{n}_04_Back.png"), (0, 1.0, 0.3))
# wireframe pass
clay = bpy.data.materials.new("Clay"); clay.use_nodes = True
clay.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.2, 0.21, 0.25, 1)
wire = bpy.data.materials.new("Wire"); wire.use_nodes = True
wb = wire.node_tree.nodes["Principled BSDF"]; wb.inputs["Base Color"].default_value = (0.75, 0.55, 1.0, 1)
wb.inputs["Emission Color"].default_value = (0.75, 0.55, 1.0, 1); wb.inputs["Emission Strength"].default_value = 2.0
sc.view_settings.view_transform = 'Standard'
for o in objs:
    lo, hi = bounds([o]); r = (hi - lo).length / 2
    dup = o.copy(); dup.data = o.data.copy(); sc.collection.objects.link(dup)
    o.data.materials.clear(); o.data.materials.append(clay)
    dup.data.materials.clear(); dup.data.materials.append(wire)
    m = dup.modifiers.new("W", 'WIREFRAME'); m.thickness = max(0.0015, r * 0.0025); m.use_replace = True
    m.use_even_offset = False; m.use_relative_offset = False   # even offset explodes at sharp angles on AI meshes
    for x in objs: x.hide_render = x is not o
    dup.hide_render = False
    lo2, hi2 = bounds([o]); ctr = (lo2 + hi2) / 2
    cam.location = ctr + Vector((-0.6, -1.0, 0.3)).normalized() * (r * PAD / math.sin(fov / 2))
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, f"{o.name}_05_Wireframe.png"); bpy.ops.render.render(write_still=True)
    dup.hide_render = True
print("REFS_DONE", sorted(os.listdir(out)))
