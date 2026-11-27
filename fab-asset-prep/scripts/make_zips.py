"""Build one zip per format for Fab (plain Python, no Blender needed).

    python make_zips.py pack   <pack_folder> <zip_out_dir>
        <pack_folder> = .../Old_Houses_Pack  (contains Blender_Project, FBX, GLB, Textures)
        -> <Pack>_FBX.zip (FBX + Textures), <Pack>_GLB.zip (GLB), <Pack>_Blender.zip (Blender_Project + Textures)

    python make_zips.py single <root> <Folder> <zip_out_dir>
        <root>/<Folder>_FBX, <Folder>_GLB, <Folder>_Blender
        -> <Folder>_FBX.zip, <Folder>_GLB.zip, <Folder>_Blender.zip, each with one root folder <Folder>/

Removes *.blend1 files and *.fbm folders first. Writes to *.new then renames, so a failed run never
leaves a half-written zip behind. Prints size, file list and CRC result for every zip.
"""
import os, sys, zipfile, shutil

def clean(path):
    for r, ds, fs in os.walk(path, topdown=False):
        for f in fs:
            if f.endswith(".blend1"): os.remove(os.path.join(r, f))
        for d in ds:
            if d.endswith(".fbm"): shutil.rmtree(os.path.join(r, d))

def write(zpath, entries):
    tmp = zpath + ".new"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for src, arc in entries: zf.write(src, arcname=arc)
    os.replace(tmp, zpath)
    with zipfile.ZipFile(zpath) as zf:
        print(os.path.basename(zpath), round(os.path.getsize(zpath) / 1e6, 1), "MB |", len(zf.namelist()), "files | CRC", zf.testzip() or "OK")

def walk(src_dir, arc_prefix):
    out = []
    for r, ds, fs in os.walk(src_dir):
        for f in sorted(fs):
            p = os.path.join(r, f); out.append((p, arc_prefix + "/" + os.path.relpath(p, src_dir).replace(os.sep, "/")))
    return out

mode = sys.argv[1]
if mode == "pack":
    pack, out = sys.argv[2], sys.argv[3]
    name = os.path.basename(os.path.normpath(pack)); os.makedirs(out, exist_ok=True); clean(pack)
    for z, dirs in {f"{name}_FBX.zip": ["FBX", "Textures"], f"{name}_GLB.zip": ["GLB"], f"{name}_Blender.zip": ["Blender_Project", "Textures"]}.items():
        entries = []
        for d in dirs: entries += walk(os.path.join(pack, d), f"{name}/{d}")
        write(os.path.join(out, z), entries)
elif mode == "single":
    root, F, out = sys.argv[2], sys.argv[3], sys.argv[4]; os.makedirs(out, exist_ok=True)
    for fmt in ("FBX", "GLB", "Blender"):
        src = os.path.join(root, f"{F}_{fmt}"); clean(src)
        write(os.path.join(out, f"{F}_{fmt}.zip"), walk(src, F))
else:
    raise SystemExit(__doc__)
