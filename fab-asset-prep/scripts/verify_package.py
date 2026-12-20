"""Verify upload zips the way a buyer would get them (plain Python; calls Blender for the 3D part).

    python verify_package.py <zip_dir> <reference.json> [--blender <path to blender>]
                             [--forbid "tripo|<username>|OneDrive|<source folder>"] [--no-blender]

1. Extracts every *.zip in <zip_dir> into a fresh temp folder (entries that would land outside it are refused).
2. Runs verify_in_blender.py: opens each .blend and imports each .fbx/.glb in a clean scene; per mesh checks
   texture connected to Base Color, exactly 1 UV map, dimensions within 1 cm of reference.json
   (written by prepare_assets.py; object names may carry .001 suffixes after import).
   Skipped with --no-blender (zip + trace checks only).
3. Scans every extracted file's name and bytes for forbidden patterns (AI tool names, the user's username,
   source folder names) plus uuid-like ids that Tripo puts in object/texture names, and leftover .blend1 backups.
Prints a table and exits non-zero if anything fails. Deletes the temp folder afterwards.

Blender is found from --blender, then the BLENDER environment variable, then `blender` on PATH, then the
usual install folders on Windows / macOS / Linux.
"""
import os, sys, re, json, zipfile, tempfile, shutil, subprocess, glob

UUIDISH = r"[0-9a-f]{8}[_-][0-9a-f]{4}[_-][0-9a-f]{4}[_-][0-9a-f]{4}"
HERE = os.path.dirname(os.path.abspath(__file__))


def find_blender(explicit=None):
    """Return a path to the Blender executable, or None."""
    for c in (explicit, os.environ.get("BLENDER")):
        if c: return c if (os.path.isfile(c) or shutil.which(c)) else None
    on_path = shutil.which("blender")
    if on_path: return on_path
    pats = [r"C:\Program Files\Blender Foundation\Blender *\blender.exe",
            "/Applications/Blender.app/Contents/MacOS/Blender",
            "/opt/blender*/blender", os.path.expanduser("~/blender*/blender")]
    found = [p for pat in pats for p in glob.glob(pat) if os.path.isfile(p)]
    return sorted(found)[-1] if found else None   # highest version folder name last


def safe_extract(zf, dest):
    """Extract a zip, refusing absolute paths and '..' entries (zip-slip)."""
    root = os.path.realpath(dest)
    for n in zf.namelist():
        target = os.path.realpath(os.path.join(root, n))
        if target != root and not target.startswith(root + os.sep):
            raise ValueError(f"unsafe path in zip: {n!r}")
    zf.extractall(root)


def scan_traces(root, forbid="tripo"):
    """Relative paths of files whose name or bytes match `forbid` or a uuid-like id, plus .blend1 leftovers."""
    pat = re.compile(f"(?:{forbid})|{UUIDISH}".encode(), re.I)
    hits = []
    for rt, ds, fs in os.walk(root):
        for f in sorted(fs):
            p = os.path.join(rt, f); rel = os.path.relpath(p, root).replace(os.sep, "/")
            if f.endswith(".blend1"): hits.append(rel + " (leftover .blend1 backup)"); continue
            with open(p, "rb") as fh: data = fh.read()
            if pat.search(f.encode()) or pat.search(data): hits.append(rel)
    return hits


def run_blender_checks(blender, root, ref):
    """Run verify_in_blender.py; return (ok, lines to print)."""
    r = subprocess.run([blender, "-b", "--factory-startup", "--python", os.path.join(HERE, "verify_in_blender.py"), "--", root, ref],
                       capture_output=True, text=True)
    line = next((l for l in r.stdout.splitlines() if l.startswith("VERIFY")), None)
    if not line:
        return False, [r.stdout[-3000:], r.stderr[-3000:]]
    ok, out = True, []
    for f, v in json.loads(line[6:]).items():
        good = not v["problems"]; ok &= good
        out.append(("OK   " if good else "FAIL ") + f + " | " + str(v["meshes"]) + " mesh(es) | " + "; ".join(v["problems"]))
    return ok, out


def main(argv):
    if len(argv) < 2 or argv[0] in ("-h", "--help"):
        print(__doc__); return 2
    zip_dir, ref = argv[0], argv[1]
    forbid = argv[argv.index("--forbid") + 1] if "--forbid" in argv else "tripo"
    use_blender = "--no-blender" not in argv
    blender = None
    if use_blender:
        blender = find_blender(argv[argv.index("--blender") + 1] if "--blender" in argv else None)
        if not blender:
            print("Blender not found: pass --blender <path>, set BLENDER, or use --no-blender for zip + trace checks only.")
            return 2
    zips = sorted(f for f in os.listdir(zip_dir) if f.lower().endswith(".zip"))
    if not zips:
        print(f"no .zip files in {zip_dir}"); return 1
    tmp = tempfile.mkdtemp(prefix="fabverify_")
    ok = True
    try:
        for z in zips:
            with zipfile.ZipFile(os.path.join(zip_dir, z)) as zf:
                bad = zf.testzip(); print(f"{z}: {len(zf.namelist())} files, CRC {'OK' if not bad else 'BAD ' + bad}")
                ok &= bad is None; safe_extract(zf, tmp)
        if use_blender:
            good, lines = run_blender_checks(blender, tmp, ref); ok &= good
            for l in lines: print(l)
        else:
            print("Blender checks skipped (--no-blender)")
        hits = scan_traces(tmp, forbid)
        print("traces:", hits or "none"); ok &= not hits
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("RESULT:", "ALL OK" if ok else "PROBLEMS FOUND")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
