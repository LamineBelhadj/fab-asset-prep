import zipfile
import pytest
import verify_package as vp


def make_zip(path, files):
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in files.items(): zf.writestr(name, data)


def test_scan_finds_tool_names_uuids_and_backups(tmp_path):
    (tmp_path / "clean.fbx").write_bytes(b"Kaydara FBX Binary SM_House")
    (tmp_path / "named_tripo.png").write_bytes(b"\x89PNG")
    (tmp_path / "inside.fbx").write_bytes(b"...C:/Users/Bob/OneDrive/tripo_4dbe519f...")
    (tmp_path / "id.glb").write_bytes(b"node 4dbe519f-1a2b-3c4d-5e6f")
    (tmp_path / "scene.blend1").write_bytes(b"")
    hits = vp.scan_traces(str(tmp_path), "tripo|OneDrive")
    assert "clean.fbx" not in hits
    assert {"named_tripo.png", "inside.fbx", "id.glb"} <= set(hits)
    assert any(h.startswith("scene.blend1") for h in hits)


def test_scan_is_case_insensitive_and_uses_custom_patterns(tmp_path):
    (tmp_path / "a.fbx").write_bytes(b"path C:/Users/LAMINE_PC/")
    assert vp.scan_traces(str(tmp_path), "lamine_pc") == ["a.fbx"]
    assert vp.scan_traces(str(tmp_path), "tripo") == []


def test_safe_extract_refuses_zip_slip(tmp_path):
    z = tmp_path / "evil.zip"; make_zip(z, {"../escape.txt": "x"})
    dest = tmp_path / "dest"; dest.mkdir()
    with zipfile.ZipFile(z) as zf, pytest.raises(ValueError, match="unsafe path"):
        vp.safe_extract(zf, str(dest))
    assert not (tmp_path / "escape.txt").exists()


def test_no_blender_mode_passes_clean_zips(tmp_path, capsys):
    zips = tmp_path / "zips"; zips.mkdir()
    make_zip(zips / "House_FBX.zip", {"House/FBX/House.fbx": b"clean"})
    assert vp.main([str(zips), "unused.json", "--no-blender"]) == 0
    assert "RESULT: ALL OK" in capsys.readouterr().out


def test_no_blender_mode_fails_on_traces(tmp_path, capsys):
    zips = tmp_path / "zips"; zips.mkdir()
    make_zip(zips / "House_FBX.zip", {"House/FBX/House.fbx": b"made with Tripo"})
    assert vp.main([str(zips), "unused.json", "--no-blender"]) == 1
    out = capsys.readouterr().out
    assert "House/FBX/House.fbx" in out and "PROBLEMS FOUND" in out


def test_empty_zip_dir_fails(tmp_path):
    assert vp.main([str(tmp_path), "ref.json", "--no-blender"]) == 1


def test_missing_blender_is_a_clear_error(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("BLENDER", raising=False)
    assert vp.main([str(tmp_path), "ref.json", "--blender", str(tmp_path / "nope")]) == 2
    assert "Blender not found" in capsys.readouterr().out


def test_find_blender_order(tmp_path, monkeypatch):
    exe = tmp_path / "myblender"; exe.write_text("")
    monkeypatch.setenv("BLENDER", str(exe))
    assert vp.find_blender() == str(exe)                        # env var
    assert vp.find_blender(str(tmp_path / "missing")) is None   # explicit path wins, even if wrong
    monkeypatch.delenv("BLENDER")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    monkeypatch.setattr(vp.glob, "glob", lambda pat: [])
    assert vp.find_blender() is None


def test_help(capsys):
    assert vp.main([]) == 2
    assert "verify_package.py" in capsys.readouterr().out
