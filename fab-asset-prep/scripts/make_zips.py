"""Build one zip per format for Fab (plain Python, no Blender needed).

    python make_zips.py pack   <pack_folder> <zip_out_dir>
        <pack_folder> = .../Old_Houses_Pack  (contains Blender_Project, FBX, GLB, Textures)
        -> <Pack>_FBX.zip (FBX + Textures), <Pack>_GLB.zip (GLB), <Pack>_Blender.zip (Blender_Project + Textures)

    python make_zips.py single <root> <Folder> <zip_out_dir>
        <root>/<Folder>_FBX, <Folder>_GLB, <Folder>_Blender
        -> <Folder>_FBX.zip, <Folder>_GLB.zip, <Folder>_Blender.zip, each with one root folder <Folder>/

Removes *.blend1 files and *.fbm folders first. Writes to *.new then renames, so a failed run never
leaves a half-written zip behind. Stops with an error instead of writing an empty zip when a folder is
missing or empty. Prints size, file list and CRC result for every zip.
"""
import os, sys, zipfile, shutil


def clean(path):
    for r, ds, fs in os.walk(path, topdown=False):
        for f in fs:
            if f.endswith(".blend1"): os.remove(os.path.join(r, f))
        for d in ds:
            if d.endswith(".fbm"): shutil.rmtree(os.path.join(r, d))


def write(zpath, entries):
    if not entries:
        raise SystemExit(f"nothing to put in {os.path.basename(zpath)} - check the source folders")
    tmp = zpath + ".new"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for src, arc in entries: zf.write(src, arcname=arc)
    os.replace(tmp, zpath)
    with zipfile.ZipFile(zpath) as zf:
        print(os.path.basename(zpath), round(os.path.getsize(zpath) / 1e6, 1), "MB |", len(zf.namelist()), "files | CRC", zf.testzip() or "OK")


def walk(src_dir, arc_prefix):
    if not os.path.isdir(src_dir):
        raise SystemExit(f"missing folder: {src_dir}")
    out = []
    for r, ds, fs in os.walk(src_dir):
        ds.sort()
        for f in sorted(fs):
            p = os.path.join(r, f); out.append((p, arc_prefix + "/" + os.path.relpath(p, src_dir).replace(os.sep, "/")))
    return out


def build_pack(pack, out):
    name = os.path.basename(os.path.normpath(pack)); os.makedirs(out, exist_ok=True); clean(pack)
    made = []
    for z, dirs in {f"{name}_FBX.zip": ["FBX", "Textures"], f"{name}_GLB.zip": ["GLB"], f"{name}_Blender.zip": ["Blender_Project", "Textures"]}.items():
        entries = []
        for d in dirs: entries += walk(os.path.join(pack, d), f"{name}/{d}")
        write(os.path.join(out, z), entries); made.append(os.path.join(out, z))
    return made


def build_single(root, F, out):
    os.makedirs(out, exist_ok=True); made = []
    for fmt in ("FBX", "GLB", "Blender"):
        src = os.path.join(root, f"{F}_{fmt}"); clean(src)
        write(os.path.join(out, f"{F}_{fmt}.zip"), walk(src, F)); made.append(os.path.join(out, f"{F}_{fmt}.zip"))
    return made


def main(argv):
    if len(argv) == 3 and argv[0] == "pack": build_pack(argv[1], argv[2])
    elif len(argv) == 4 and argv[0] == "single": build_single(argv[1], argv[2], argv[3])
    else: raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
