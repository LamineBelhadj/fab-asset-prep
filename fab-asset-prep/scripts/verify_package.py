"""Verify upload zips the way a buyer would get them (plain Python; calls Blender for the 3D part).

    python verify_package.py <zip_dir> <reference.json> [--blender "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"]
                             [--forbid "tripo|<username>|OneDrive|<source folder>"]

1. Extracts every *.zip in <zip_dir> into a fresh temp folder.
2. Runs verify_in_blender.py: opens each .blend and imports each .fbx/.glb in a clean scene; per mesh checks
   texture 4096 connected to Base Color, exactly 1 UV map, dimensions within 1 cm of reference.json
   (written by prepare_assets.py; object names may carry .001 suffixes after import).
3. Scans every extracted file's bytes for forbidden patterns (AI tool names, the user's username, source
   folder names) plus uuid-like ids that Tripo puts in object/texture names.
Prints a table and exits non-zero if anything fails. Deletes the temp folder afterwards.
"""
import os, sys, re, json, zipfile, tempfile, shutil, subprocess

args = sys.argv[1:]
zip_dir, ref = args[0], args[1]
blender = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
forbid = r"tripo"
if "--blender" in args: blender = args[args.index("--blender") + 1]
if "--forbid" in args: forbid = args[args.index("--forbid") + 1]
here = os.path.dirname(os.path.abspath(__file__))
tmp = tempfile.mkdtemp(prefix="fabverify_")
ok = True
try:
    for z in sorted(f for f in os.listdir(zip_dir) if f.lower().endswith(".zip")):
        with zipfile.ZipFile(os.path.join(zip_dir, z)) as zf:
            bad = zf.testzip(); print(f"{z}: {len(zf.namelist())} files, CRC {'OK' if not bad else 'BAD ' + bad}")
            ok &= bad is None; zf.extractall(tmp)
    r = subprocess.run([blender, "-b", "--factory-startup", "--python", os.path.join(here, "verify_in_blender.py"), "--", tmp, ref],
                       capture_output=True, text=True)
    line = next((l for l in r.stdout.splitlines() if l.startswith("VERIFY")), None)
    if not line:
        print(r.stdout[-3000:], r.stderr[-3000:]); ok = False
    else:
        for f, v in json.loads(line[6:]).items():
            good = not v["problems"]; ok &= good
            print(("OK   " if good else "FAIL ") + f, "|", v["meshes"], "mesh(es)", "|", "; ".join(v["problems"]))
    pat = re.compile((forbid + r"|[0-9a-f]{8}[_-][0-9a-f]{4}[_-][0-9a-f]{4}[_-][0-9a-f]{4}").encode(), re.I)
    hits = []
    for rt, ds, fs in os.walk(tmp):
        for f in fs:
            p = os.path.join(rt, f)
            if pat.search(f.encode()) or pat.search(open(p, "rb").read()): hits.append(os.path.relpath(p, tmp))
        if any(f.endswith(".blend1") for f in fs): hits.append("leftover .blend1 backup")
    print("traces:", hits or "none"); ok &= not hits
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("RESULT:", "ALL OK" if ok else "PROBLEMS FOUND")
sys.exit(0 if ok else 1)
