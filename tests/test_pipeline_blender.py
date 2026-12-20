"""End-to-end: fake AI model -> prepare_assets -> make_zips -> verify_package, with real Blender code (bpy module)."""
import json, os, subprocess, sys
import pytest
from conftest import SCRIPTS, TESTS, needs_bpy

pytestmark = needs_bpy


def run(*args, **kw):
    r = subprocess.run([sys.executable, *args], capture_output=True, text=True, **kw)
    assert r.returncode == 0, (r.stdout[-3000:], r.stderr[-3000:])
    return r.stdout


def tagged(out, tag):
    line = next(l for l in out.splitlines() if l.startswith(tag))
    return json.loads(line[len(tag):])


def prepare(tmp_path, layout, fmt="png", delete=False):
    src = tmp_path / "src"
    run(os.path.join(TESTS, "make_test_model.py"), "--", str(src), fmt)
    cfg = {"sources": [str(src / "src.fbx")], "output_root": str(tmp_path / "out"), "layout": layout,
           "pack_name": "Test_Pack", "folder_name": "Test_House", "flip_exposed_inward_faces": True,
           "remove_floating": {"max_verts": 40, "min_gap": 0.05, "delete": delete},
           "assets": [{"match": "tripo_4dbe519f", "name": "Test_House", "rot_z": 90, "scale": 2.0}]}
    (tmp_path / "cfg.json").write_text(json.dumps(cfg))
    return tagged(run(os.path.join(SCRIPTS, "prepare_assets.py"), "--", str(tmp_path / "cfg.json")), "PREPARE")


@pytest.mark.parametrize("fmt,ext", [("png", ".png"), ("jpg", ".jpg")])
def test_single_pipeline(tmp_path, blender_shim, fmt, ext):
    log = prepare(tmp_path, "single", fmt)
    st = log["Test_House"]
    assert len(st["floating_candidates"]) == 1 and st["floating_candidates"][0]["verts"] == 8   # reported, not deleted
    assert st["dims"][2] == pytest.approx(2.0, abs=1e-3)                                        # scaled x2
    out = tmp_path / "out"
    tex = out / "Test_House_FBX" / "Textures" / f"Test_House_BaseColor{ext}"
    assert tex.exists(), sorted(p.name for p in (out / "Test_House_FBX" / "Textures").iterdir())
    magic = tex.read_bytes()[:4]
    assert magic.startswith(b"\x89PNG") if ext == ".png" else magic.startswith(b"\xff\xd8")
    run(os.path.join(SCRIPTS, "make_zips.py"), "single", str(out), "Test_House", str(tmp_path / "zips"))
    o = run(os.path.join(SCRIPTS, "verify_package.py"), str(tmp_path / "zips"), str(out / "_reference.json"),
            "--blender", blender_shim, "--forbid", "tripo|SomeUserName|OneDrive")
    assert "RESULT: ALL OK" in o, o
    assert o.count("OK   ") == 3          # .blend, .fbx, .glb


def test_verify_flags_the_export_folder(tmp_path, blender_shim):
    """FBX stores absolute paths: exporting from a personal folder leaks it. The trace scan must catch that."""
    prepare(tmp_path, "single")
    out = tmp_path / "out"
    run(os.path.join(SCRIPTS, "make_zips.py"), "single", str(out), "Test_House", str(tmp_path / "zips"))
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "verify_package.py"), str(tmp_path / "zips"),
                        str(out / "_reference.json"), "--no-blender", "--forbid", tmp_path.name], capture_output=True, text=True)
    assert r.returncode == 1 and "Test_House/FBX/Test_House.fbx" in r.stdout


def test_pack_pipeline_with_delete(tmp_path, blender_shim):
    log = prepare(tmp_path, "pack", delete=True)
    assert len(log["SM_Test_House"]["floating_removed"]) == 1
    assert log["SM_Test_House"]["dims"][1] < 2.1                 # the far-away bit is gone
    run(os.path.join(SCRIPTS, "make_zips.py"), "pack", str(tmp_path / "out" / "Test_Pack"), str(tmp_path / "zips"))
    o = run(os.path.join(SCRIPTS, "verify_package.py"), str(tmp_path / "zips"), str(tmp_path / "out" / "_reference.json"),
            "--blender", blender_shim)
    assert "RESULT: ALL OK" in o, o


def test_verify_catches_wrong_size(tmp_path, blender_shim):
    prepare(tmp_path, "single")
    out = tmp_path / "out"
    ref = json.loads((out / "_reference.json").read_text()); ref["Test_House"]["dims"][2] = 9.0
    (out / "_reference.json").write_text(json.dumps(ref))
    run(os.path.join(SCRIPTS, "make_zips.py"), "single", str(out), "Test_House", str(tmp_path / "zips"))
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "verify_package.py"), str(tmp_path / "zips"),
                        str(out / "_reference.json"), "--blender", blender_shim], capture_output=True, text=True)
    assert r.returncode == 1 and "FAIL" in r.stdout and "PROBLEMS FOUND" in r.stdout


def test_inspect_model(tmp_path):
    src = tmp_path / "src"
    run(os.path.join(TESTS, "make_test_model.py"), "--", str(src))
    o = run(os.path.join(SCRIPTS, "inspect_model.py"), "--", str(src / "src.fbx"), str(tmp_path / "renders"))
    rep = tagged(o, "INSPECT")
    house = next(x for x in rep["objects"] if x["type"] == "MESH")
    assert house["islands"] == 2 and house["uv_maps"] == ["UVMap"] and house["tris"] > 100
    assert len(list((tmp_path / "renders").glob("*.png"))) == 5
