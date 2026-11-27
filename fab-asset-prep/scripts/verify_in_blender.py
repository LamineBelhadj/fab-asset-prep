"""Blender side of verify_package.py (run by it; not usually called directly)."""
import bpy, sys, os, json
root, refp = sys.argv[sys.argv.index("--") + 1:]
ref = json.load(open(refp))

def check(label):
    out = {"meshes": 0, "problems": []}
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        out["meshes"] += 1
        bpy.context.view_layer.update()
        base = o.name.split(".")[0]
        r = ref.get(base) or ref.get("SM_" + base) or ref.get(base.replace("SM_", ""))
        if r and any(abs(a - b) > 0.01 for a, b in zip([round(d, 3) for d in o.dimensions], r["dims"])):
            out["problems"].append(f"{base}: size {[round(d, 2) for d in o.dimensions]} != {r['dims']}")
        if not r and ref:
            out["problems"].append(f"{base}: not in reference")
        if len(o.data.uv_layers) != 1:
            out["problems"].append(f"{base}: {len(o.data.uv_layers)} UV maps")
        for s in o.material_slots:
            m = s.material
            if not m or not m.node_tree: continue
            tex = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE']
            if not tex: continue                      # e.g. a plain colour helper material
            t = tex[0]
            if not t.image or t.image.size[0] == 0:
                out["problems"].append(f"{base}: texture missing ({m.name})")
            elif not any(l.from_node == t and l.to_socket.name == "Base Color" for l in m.node_tree.links):
                out["problems"].append(f"{base}: texture not connected ({m.name})")
    if out["meshes"] == 0: out["problems"].append("no meshes")
    return out

res = {}
for rt, ds, fs in os.walk(root):
    for f in sorted(fs):
        p = os.path.join(rt, f); rel = os.path.relpath(p, root)
        ext = f.lower().rsplit(".", 1)[-1]
        if ext == "blend":
            bpy.ops.wm.open_mainfile(filepath=p)
        elif ext in ("fbx", "glb", "gltf"):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            (bpy.ops.import_scene.fbx if ext == "fbx" else bpy.ops.import_scene.gltf)(filepath=p)
        else:
            continue
        res[rel] = check(rel)
print("VERIFY" + json.dumps(res))
