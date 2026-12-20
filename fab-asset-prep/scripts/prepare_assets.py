"""Prepare, clean and export AI-generated models for a marketplace (Blender background mode).

    blender -b --factory-startup --python prepare_assets.py -- <config.json>

Run it on COPIES inside a neutral folder (e.g. C:/Users/Public/FabWork) so no personal paths end up
inside the exported files.

config.json
{
  "sources": ["C:/Users/Public/FabWork/src.blend"],      # .blend / .fbx / .glb files, imported together
  "output_root": "C:/Users/Public/FabWork/out",
  "layout": "pack",                                        # "pack" -> <root>/<pack_name>/{Blender_Project,FBX,GLB,Textures}
                                                           # "single" -> <root>/<Folder>_{Blender,FBX,GLB}/...
  "pack_name": "Old_Houses_Pack",                          # pack layout only
  "folder_name": "Abandoned_Camp",                         # single layout only (also .blend / collection name)
  "flip_exposed_inward_faces": true,                       # buildings/closed objects: yes; open cloth/foliage: think twice
  "remove_floating": {"max_verts": 40, "min_gap": 0.05, "delete": false},   # false = only REPORT candidates
                                                        # (debris, leaves, chain links can be "floating" on purpose;
                                                        #  highlight-render them, then rerun with delete true)
  "assets": [
    {"match": "tripo_4dbe519f", "name": "OldHouse_Bakery", "rot_z": 0,   "scale": 12.0},
    {"match": "aa77c48b",       "name": "OldHouse_Chapel", "rot_z": -90, "scale": 13.0}
  ]
}
"match" = substring of the imported object name (or of the source file name for single-object files).
rot_z rotates so the front faces -Y; scale makes it real-world size (Tripo models are ~1 unit).

Pack naming:   object/mesh SM_<name>, material M_<name>, texture T_<name>_BaseColor.<ext>, pack files <pack_name>.fbx/.glb
Single naming: object/mesh <name>,     material M_<name>, texture <name>_BaseColor.<ext>
<ext> follows the texture's real format (.jpg for JPEG data, .png for PNG, ...).
Prints PREPARE{json} with per-asset stats (dims, tris, floating pieces removed, faces flipped).
"""
import bpy, bmesh, sys, os, json, math, shutil
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

cfg = json.load(open(sys.argv[sys.argv.index("--") + 1]))
layout = cfg.get("layout", "pack")
root = cfg["output_root"]
log = {}

# ---------------------------------------------------------------- load sources
first = True
for src in cfg["sources"]:
    ext = os.path.splitext(src)[1].lower()
    before = set(bpy.data.objects)
    if ext == ".blend":
        if first:
            bpy.ops.wm.open_mainfile(filepath=src, load_ui=False)
        else:
            with bpy.data.libraries.load(src) as (a, b): b.objects = a.objects
            for o in b.objects:
                if o: bpy.context.scene.collection.objects.link(o)
    else:
        if first: bpy.ops.wm.read_factory_settings(use_empty=True)
        if ext == ".fbx": bpy.ops.import_scene.fbx(filepath=src)
        else: bpy.ops.import_scene.gltf(filepath=src)
    for o in set(bpy.data.objects) - before:
        o["_src"] = os.path.basename(src)
    first = False

def find(match):
    for o in bpy.data.objects:
        if o.type == 'MESH' and (match in o.name or match in o.get("_src", "")):
            return o
    raise SystemExit(f"no object matches {match!r}; objects: {[o.name for o in bpy.data.objects]}")

objs = []
for a in cfg["assets"]:
    o = find(a["match"]); objs.append((o, a))
keep = {o for o, _ in objs}
for o in list(bpy.data.objects):
    if o not in keep: bpy.data.objects.remove(o)

# ---------------------------------------------------------------- helpers
def islands(bm):
    bm.verts.ensure_lookup_table(); seen = {}; isl = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; k = len(isl); seen[v.index] = k; ids = []
        while st:
            x = st.pop(); ids.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen[y.index] = k; st.append(y)
        isl.append(ids)
    return seen, isl

def remove_floating(me, max_verts, min_gap, delete):
    bm = bmesh.new(); bm.from_mesh(me); seen, isl = islands(bm)
    allv = [v.co.copy() for v in bm.verts]; kill = []; removed = []
    for k, ids in enumerate(isl):
        if len(ids) >= max_verts: continue
        others = [[v.index for v in f.verts] for f in bm.faces if seen[f.verts[0].index] != k]
        if not others: continue
        gap = min(BVHTree.FromPolygons(allv, others).find_nearest(allv[i])[3] for i in ids)
        if gap > min_gap:
            c = sum((allv[i] for i in ids), Vector()) / len(ids)
            kill += [bm.verts[i] for i in ids]; removed.append({"verts": len(ids), "gap": round(gap, 3), "centre": [round(x, 2) for x in c]})
    if delete:
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me)
    bm.free(); me.update()
    return removed

def exposed_inward(me):
    """Faces that point INTO the object while their back side is visible from outside.
    Blender draws back faces, game engines usually cull them -> holes in Unreal/Unity."""
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    co = np.array([v.co[:] for v in bm.verts])
    ctr = Vector(((co[:, 0].min() + co[:, 0].max()) / 2, (co[:, 1].min() + co[:, 1].max()) / 2, 0))
    out = []
    for f in bm.faces:
        n = f.normal
        if abs(n.z) > 0.6 or f.calc_area() < 0.01: continue
        c = f.calc_center_median(); radial = Vector((c.x - ctr.x, c.y - ctr.y, 0))
        if radial.length < 0.5: continue
        if Vector((n.x, n.y, 0)).normalized().dot(radial.normalized()) > -0.5: continue
        if bvh.ray_cast(c - n * 0.01, -n, 1000)[0] is None: out.append(f.index)
    bm.free(); return out

def flip_faces(me, idx):
    """Reverse winding of faces `idx`, keeping custom split normals (negated for those faces)."""
    idx = set(idx)
    old = {(p.index, me.loops[li].vertex_index): Vector(me.corner_normals[li].vector)
           for p in me.polygons for li in p.loop_indices}
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in idx], flip_multires=False)
    bm.to_mesh(me); bm.free()
    new = [(-old[(p.index, me.loops[li].vertex_index)] if p.index in idx else old[(p.index, me.loops[li].vertex_index)])
           for p in me.polygons for li in p.loop_indices]
    me.normals_split_custom_set(new); me.update()

def image_ext(im):
    """File extension matching the image's real data (a PNG must not be saved as .jpg)."""
    if im.packed_file:
        head = bytes(im.packed_file.data[:8])
        if head.startswith(b"\x89PNG"): return ".png"
        if head.startswith(b"\xff\xd8"): return ".jpg"
    ext = os.path.splitext(bpy.path.abspath(im.filepath))[1].lower()
    return {".jpeg": ".jpg"}.get(ext, ext) if ext in (".jpg", ".jpeg", ".png", ".tga", ".tif", ".tiff", ".webp", ".exr", ".bmp") else ".png"

def clear_file_browser():
    for scr in bpy.data.screens:
        for area in scr.areas:
            for sp in area.spaces:
                if sp.type == 'FILE_BROWSER' and sp.params:
                    sp.params.directory = ("_" * 1000).encode(); sp.params.directory = b"//"; sp.params.filename = ""

# ---------------------------------------------------------------- output folders
if layout == "pack":
    P = os.path.join(root, cfg["pack_name"])
    blend_path = os.path.join(P, "Blender_Project", cfg["pack_name"] + ".blend")
    tex_dirs = [os.path.join(P, "Textures")]
    fbx_dir, glb_dir = os.path.join(P, "FBX"), os.path.join(P, "GLB")
    coll_name = cfg["pack_name"]
else:
    F = cfg["folder_name"]
    blend_path = os.path.join(root, F + "_Blender", "Blender_Project", F + ".blend")
    tex_dirs = [os.path.join(root, F + "_Blender", "Textures"), os.path.join(root, F + "_FBX", "Textures")]
    fbx_dir, glb_dir = os.path.join(root, F + "_FBX", "FBX"), os.path.join(root, F + "_GLB")
    coll_name = F
for d in tex_dirs + [fbx_dir, glb_dir, os.path.dirname(blend_path)]:
    os.makedirs(d, exist_ok=True)

# ---------------------------------------------------------------- per asset
rf = cfg.get("remove_floating", {"max_verts": 40, "min_gap": 0.05, "delete": False})
textures = []
for o, a in objs:
    me = o.data
    if me.users > 1: o.data = me = me.copy()
    me.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.parent = None
    me.transform(Matrix.Rotation(math.radians(a.get("rot_z", 0)), 4, 'Z'))
    s = a.get("scale", 1.0); me.transform(Matrix.Diagonal((s, s, s, 1)))
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    mn, mx = co.min(0), co.max(0)
    me.transform(Matrix.Translation((-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, -mn[2]))); me.update()
    fl = remove_floating(me, rf["max_verts"], rf["min_gap"], rf.get("delete", False)) if rf else []
    st = {("floating_removed" if rf and rf.get("delete") else "floating_candidates"): fl}
    if cfg.get("flip_exposed_inward_faces", False):
        idx = exposed_inward(me)
        if idx and me.has_custom_normals: flip_faces(me, idx)
        elif idx:
            bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
            bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in idx]); bm.to_mesh(me); bm.free()
        st["faces_flipped"] = len(idx)
    name = a["name"]
    oname = ("SM_" + name) if layout == "pack" else name
    o.name = oname; me.name = oname
    for uv in me.uv_layers: uv.name = "UVMap"
    for slot in o.material_slots:
        m = slot.material
        if not m or not m.node_tree: continue
        m.name = "M_" + name
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type == 'NORMAL_MAP' and not n.inputs["Color"].is_linked: nt.nodes.remove(n)
        for n in nt.nodes:
            if n.type != 'TEX_IMAGE' or not n.image: continue
            sock = [l.to_socket.name for l in nt.links if l.from_node == n]
            kind = "BaseColor" if "Base Color" in sock else (sock[0].replace(" ", "") if sock else "Unused")
            im = n.image; ext = image_ext(im)
            fname = (f"T_{name}_{kind}{ext}" if layout == "pack" else f"{name}_{kind}{ext}")
            im.name = fname
            p0 = os.path.join(tex_dirs[0], fname)
            if im.packed_file:
                open(p0, "wb").write(im.packed_file.data); im.unpack(method='REMOVE')
            else:
                shutil.copy2(bpy.path.abspath(im.filepath), p0)
            for d in tex_dirs[1:]: shutil.copy2(p0, os.path.join(d, fname))
            im.filepath = "_" * 1000; im.filepath = p0; im.reload()
            textures.append(fname)
    bpy.context.view_layer.update()
    st.update(dims=[round(x, 3) for x in o.dimensions], tris=sum(len(p.vertices) - 2 for p in me.polygons), verts=len(me.vertices))
    log[oname] = st

# ---------------------------------------------------------------- organise
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
coll = bpy.data.collections.new(coll_name); bpy.context.scene.collection.children.link(coll)
items = sorted((o for o, _ in objs), key=lambda o: o.name)
x = 0.0
for o in items:
    for c in list(o.users_collection): c.objects.unlink(o)
    coll.objects.link(o)
    if layout == "pack":
        w = o.dimensions.x; o.location = (x + w / 2, 0, 0); x += w + 4.0
    if "_src" in o: del o["_src"]
for o in list(bpy.data.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o)
for _ in range(3):
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

# ---------------------------------------------------------------- save .blend with relative texture paths
bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=False)
for im in bpy.data.images:
    if im.source == 'FILE' and im.name in textures:
        im.filepath = "_" * 1000; im.filepath = "//../Textures/" + im.name; im.reload()
        assert im.size[0] > 0, f"texture failed to load: {im.name}"
clear_file_browser()

# ---------------------------------------------------------------- export
fbxkw = dict(use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
             axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', use_mesh_modifiers=True,
             path_mode='COPY', embed_textures=True, bake_anim=False, add_leaf_bones=False)
glbkw = dict(export_format='GLB', use_selection=True, export_normals=True, export_materials='EXPORT',
             export_image_format='AUTO', export_animations=False, export_yup=True)
def select(lst):
    bpy.ops.object.select_all(action='DESELECT')
    for o in lst: o.select_set(True)
    bpy.context.view_layer.objects.active = lst[0]
for o in items:
    loc = o.location.copy(); o.location = (0, 0, 0); select([o])
    bpy.ops.export_scene.fbx(filepath=os.path.join(fbx_dir, o.name + ".fbx"), **fbxkw)
    bpy.ops.export_scene.gltf(filepath=os.path.join(glb_dir, o.name + ".glb"), **glbkw)
    o.location = loc
if layout == "pack":
    select(items)
    bpy.ops.export_scene.fbx(filepath=os.path.join(fbx_dir, cfg["pack_name"] + ".fbx"), **fbxkw)
    bpy.ops.export_scene.gltf(filepath=os.path.join(glb_dir, cfg["pack_name"] + ".glb"), **glbkw)
bpy.ops.object.select_all(action='DESELECT')
clear_file_browser()
bpy.ops.wm.save_mainfile(filepath=blend_path, compress=False)
ref = {o.name: {"dims": [round(d, 3) for d in o.dimensions], "faces": len(o.data.polygons)} for o in items}
json.dump(ref, open(os.path.join(root, "_reference.json"), "w"))
log["_blend"] = blend_path
print("PREPARE" + json.dumps(log))
