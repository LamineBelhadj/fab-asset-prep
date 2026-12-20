import os, zipfile
import pytest
import make_zips


def touch(p, data=b"x"):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f: f.write(data)


def names(z):
    with zipfile.ZipFile(z) as zf: return sorted(zf.namelist())


def test_single_layout(tmp_path):
    r = tmp_path / "out"
    touch(r / "Camp_FBX" / "FBX" / "Camp.fbx"); touch(r / "Camp_FBX" / "Textures" / "Camp_BaseColor.jpg")
    touch(r / "Camp_GLB" / "Camp.glb")
    touch(r / "Camp_Blender" / "Blender_Project" / "Camp.blend"); touch(r / "Camp_Blender" / "Blender_Project" / "Camp.blend1")
    touch(r / "Camp_Blender" / "Textures" / "Camp_BaseColor.jpg")
    os.makedirs(r / "Camp_FBX" / "FBX" / "Camp.fbm")
    made = make_zips.build_single(str(r), "Camp", str(tmp_path / "zips"))
    assert [os.path.basename(m) for m in made] == ["Camp_FBX.zip", "Camp_GLB.zip", "Camp_Blender.zip"]
    assert names(made[0]) == ["Camp/FBX/Camp.fbx", "Camp/Textures/Camp_BaseColor.jpg"]
    assert names(made[1]) == ["Camp/Camp.glb"]
    assert names(made[2]) == ["Camp/Blender_Project/Camp.blend", "Camp/Textures/Camp_BaseColor.jpg"]   # .blend1 removed
    assert not (r / "Camp_FBX" / "FBX" / "Camp.fbm").exists()
    assert not list((tmp_path / "zips").glob("*.new"))


def test_pack_layout(tmp_path):
    p = tmp_path / "Old_Houses_Pack"
    for f in ["FBX/SM_A.fbx", "FBX/Old_Houses_Pack.fbx", "GLB/SM_A.glb", "Blender_Project/Old_Houses_Pack.blend", "Textures/T_A_BaseColor.png"]:
        touch(p / f)
    made = make_zips.build_pack(str(p), str(tmp_path / "zips"))
    fbx, glb, blend = (names(m) for m in made)
    assert fbx == ["Old_Houses_Pack/FBX/Old_Houses_Pack.fbx", "Old_Houses_Pack/FBX/SM_A.fbx", "Old_Houses_Pack/Textures/T_A_BaseColor.png"]
    assert glb == ["Old_Houses_Pack/GLB/SM_A.glb"]
    assert blend == ["Old_Houses_Pack/Blender_Project/Old_Houses_Pack.blend", "Old_Houses_Pack/Textures/T_A_BaseColor.png"]


def test_missing_folder_stops_without_writing(tmp_path):
    touch(tmp_path / "Camp_FBX" / "FBX" / "Camp.fbx")
    with pytest.raises(SystemExit, match="missing folder"):
        make_zips.build_single(str(tmp_path), "Camp", str(tmp_path / "zips"))


def test_empty_folder_stops(tmp_path):
    os.makedirs(tmp_path / "Camp_FBX")
    with pytest.raises(SystemExit, match="nothing to put"):
        make_zips.build_single(str(tmp_path), "Camp", str(tmp_path / "zips"))
    assert not (tmp_path / "zips" / "Camp_FBX.zip").exists()


def test_bad_arguments_print_usage():
    with pytest.raises(SystemExit, match="make_zips.py pack"):
        make_zips.main(["nope"])
