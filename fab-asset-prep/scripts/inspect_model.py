"""Inspect AI-generated models and render quick review images.

Run with Blender in background mode (never touches the source):
    blender -b --factory-startup --python inspect_model.py -- <source> <out_dir> [--grid]

<source>: .fbx / .glb / .gltf / .obj file, or a .blend (opened read-only, never saved).
Writes <out_dir>/<object>_<view>.png (4 sides + top, textured, orthographic) and prints a
JSON line prefixed with INSPECT containing per-object stats.
--grid : also draws nothing itself, but frames views with ground at the bottom (0.1 unit margin) so
         you can overlay a height grid with PIL to read door / character heights in source units.
"""
import bpy, bmesh, sys, os, json
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
src, out = args[0], args[1]
grid = "--grid" in args
os.makedirs(out, exist_ok=True)

ext = os.path.splitext(src)[1].lower()
if ext == ".blend":
    bpy.ops.wm.open_mainfile(filepath=src, load_ui=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext == ".fbx": bpy.ops.import_scene.fbx(filepath=src)
    elif ext in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=src)
    elif ext == ".obj": bpy.ops.wm.obj_import(filepath=src)

rep = {"objects": [], "images": [(i.name, list(i.size), bool(i.packed_file)) for i in bpy.data.images if i.source == 'FILE']}
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in bpy.data.objects:
    d = {"name": o.name, "type": o.type, "loc": [round(x, 3) for x in o.location],
         "rot": [round(x, 3) for x in o.rotation_euler], "scale": [round(x, 3) for x in o.scale],
         "dims": [round(x, 3) for x in o.dimensions]}
    if o.type == 'MESH':
        me = o.data
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        seen = set(); isl = 0
        for v in bm.verts:
            if v.index in seen: continue
            isl += 1; st = [v]; seen.add(v.index)
            while st:
                x = st.pop()
                for e in x.link_edges:
                    y = e.other_vert(x)
                    if y.index not in seen: seen.add(y.index); st.append(y)
        d["open_edges"] = sum(1 for e in bm.edges if e.is_boundary); bm.free()
        d.update(verts=len(me.vertices), tris=sum(len(p.vertices) - 2 for p in me.polygons),
                 tri_faces=sum(1 for p in me.polygons if len(p.vertices) == 3),
                 quad_faces=sum(1 for p in me.polygons if len(p.vertices) == 4),
                 ngon_faces=sum(1 for p in me.polygons if len(p.vertices) > 4),
                 islands=isl, uv_maps=[u.name for u in me.uv_layers], custom_normals=me.has_custom_normals,
                 color_attributes=len(me.color_attributes))
        mats = []
        for s in o.material_slots:
            m = s.material
            if not m: mats.append(None); continue
            nodes = [(n.type, n.image.name if getattr(n, "image", None) else None) for n in m.node_tree.nodes] if m.node_tree else []
            links = [(l.from_node.type, l.to_socket.name) for l in m.node_tree.links] if m.node_tree else []
            mats.append({"name": m.name, "nodes": nodes, "links": links})
        d["materials"] = mats
    rep["objects"].append(d)

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 800; sc.render.resolution_y = 800
camd = bpy.data.cameras.new("cam"); camd.type = 'ORTHO'
cam = bpy.data.objects.new("cam", camd); sc.collection.objects.link(cam); sc.camera = cam
for o in meshes:
    for x in meshes: x.hide_render = x is not o
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector([min(p[i] for p in bb) for i in range(3)]); hi = Vector([max(p[i] for p in bb) for i in range(3)])
    ctr = (lo + hi) / 2; size = max(hi - lo)
    camd.ortho_scale = size * 1.2; camd.clip_end = size * 30
    views = {"negY": (0, -1, 0), "posX": (1, 0, 0), "posY": (0, 1, 0), "negX": (-1, 0, 0), "top": (0.05, -0.1, 1)} if grid else \
            {"negY": (0, -1, 0.2), "posX": (1, 0, 0.2), "posY": (0, 1, 0.2), "negX": (-1, 0, 0.2), "top": (0.05, -0.1, 1)}
    for name, v in views.items():
        t = ctr.copy()
        if grid and name != "top":
            camd.ortho_scale = size * 1.2
            t.z = lo.z - 0.1 * size / 1.0 + camd.ortho_scale / 2     # ground sits 0.1*size above the bottom edge
        d = Vector(v).normalized(); cam.location = t + d * size * 10
        cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in o.name)[:40]
        sc.render.filepath = os.path.join(out, f"{safe}_{name}.png"); bpy.ops.render.render(write_still=True)
rep["render_note"] = "grid mode: frame height = 1.2*size units, ground 0.1*size above bottom edge" if grid else ""
print("INSPECT" + json.dumps(rep))
