import importlib.util, os, stat, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "fab-asset-prep", "scripts")
TESTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS)

HAS_BPY = importlib.util.find_spec("bpy") is not None
needs_bpy = pytest.mark.skipif(not HAS_BPY, reason="needs the bpy module (pip install bpy) - Blender pipeline tests")


@pytest.fixture
def blender_shim(tmp_path):
    """An executable that behaves like `blender -b --python script -- args`, backed by the bpy module."""
    if os.name == "nt":
        p = tmp_path / "blender.cmd"
        p.write_text(f'@"{sys.executable}" "{os.path.join(TESTS, "blender_shim.py")}" %*\n')
    else:
        p = tmp_path / "blender"
        p.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{os.path.join(TESTS, "blender_shim.py")}" "$@"\n')
        p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return str(p)
