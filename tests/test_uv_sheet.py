import json, os, subprocess, sys
import pytest
from conftest import SCRIPTS

PIL = pytest.importorskip("PIL.Image")


def test_uv_sheet_writes_image_and_removes_json(tmp_path):
    tex = tmp_path / "tex.png"; PIL.new("RGB", (32, 32), (200, 50, 50)).save(tex)
    info = {"name": "SM_A", "tris": 12, "verts": 8, "dims": [1, 1, 1], "texture": str(tex)}
    (tmp_path / "SM_A_uv.json").write_text(json.dumps({"info": info, "edges": [[[0, 0], [1, 1]], [[0, 1], [1, 0]]]}))
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "uv_sheet.py"), str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    img = PIL.open(tmp_path / "SM_A_06_Texture_UV.png")
    assert img.size == (1920, 1080)
    assert not (tmp_path / "SM_A_uv.json").exists()
    assert "12 tris" in r.stdout
