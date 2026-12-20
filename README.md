# fab-asset-prep — a Claude skill for selling 3D models on Fab

A [Claude skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview) that turns raw AI-generated 3D models (Tripo, Meshy, …) into clean, honest, upload-ready products for the [Fab](https://www.fab.com) marketplace, using Blender in background mode.

It was built from a real workflow: a 14-prop Christmas pack, three single characters, a 5-building medieval pack and an abandoned camp scene, all prepared and published on Fab.

## What it does

| Step | What happens |
|---|---|
| 1. Inspect | Stats per object (tris, verts, islands, open edges, UV maps, materials) + renders from 4 sides and top |
| 2. Scale & facing | Real-world scale (doors ≈ 2 m), front facing −Y, pivot at bottom centre |
| 3. Prepare & export | Clean names (`SM_`/`M_`/`T_` for packs), AI-tool names and personal paths removed, textures extracted, FBX (embedded textures) + GLB + `.blend` |
| 4. Package | One zip per format (`_FBX.zip`, `_GLB.zip`, `_Blender.zip`) with a single root folder |
| 5. Verify | Unzips into an empty folder, re-imports everything, checks mesh count, size, UVs, texture links, and scans the bytes for leftover tool names / usernames / IDs |
| 6. Listing images | 1920×1080 hero, front, side, back, wireframe, texture + UV sheet, pack lineup |
| 7. Listing text | Title, description, tags, Fab form values, price guidance, AI-image prompts that keep the model unchanged |

Plus a guide to targeted fixes: stray spikes, inside-out faces, mirroring a broken symmetric section, see-through gaps, and inpainting baked marks in the texture.

### Principles
- **Never overwrites your work** — runs on copies in background Blender, backs up before replacing.
- **Honest listings** — no "Game Ready", "PBR", "Clean Topology" or "LODs" badges unless true; keeps Fab's "AI-generated: Yes".
- **Doesn't remodel** — only fixes real defects; small floating pieces are *reported*, not deleted, until you confirm.

## Requirements
- Claude (Claude Code or the Claude app with skills enabled)
- [Blender](https://www.blender.org/) 4.x / 5.x (tested with 5.2 LTS; the automated tests run on 5.2)
- Python 3 with [Pillow](https://pypi.org/project/pillow/) (for the UV sheet)
- Windows, macOS or Linux

## Install
**Claude app:** download `fab-asset-prep.skill` from the releases and open it / click **Save skill**.

**Claude Code:** copy the `fab-asset-prep` folder into `~/.claude/skills/` (or your project's `.claude/skills/`).

## Usage
Just ask Claude, e.g.:

> Get the models in `7.Pirate_Ship` ready for Fab as a pack.
> Fix the floating bits on the reindeer and rebuild the zips.
> Give me the title, description and tags for the camp fire listing.

The scripts can also be run on their own:

```bash
blender -b --factory-startup --python scripts/inspect_model.py -- model.fbx out/ [--grid]
blender -b --factory-startup --python scripts/prepare_assets.py -- config.json
python scripts/make_zips.py single <root> <Folder> <zip_out_dir>
python scripts/make_zips.py pack <pack_folder> <zip_out_dir>
python scripts/verify_package.py <zip_dir> <reference.json> [--blender "<path to blender>"] [--forbid "tripo|<username>"]
python scripts/verify_package.py <zip_dir> <reference.json> --no-blender   # zip + trace checks only
blender -b --factory-startup --python scripts/render_references.py -- file.blend out/ [--pack]
python scripts/uv_sheet.py out/
```

See `fab-asset-prep/examples/` for ready-to-edit configs and the docstring at the top of `prepare_assets.py` for every field.

`verify_package.py` finds Blender from `--blender`, then the `BLENDER` environment variable, then `blender` on `PATH`, then the usual install folders.

## Structure
```
fab-asset-prep/
├── SKILL.md                 # workflow Claude follows
├── examples/                # config_single.json, config_pack.json
├── references/
│   ├── fixes.md             # targeted mesh/texture fixes and pitfalls
│   └── listing.md           # images, prompts, description template, tags, Fab form, pricing
└── scripts/
    ├── inspect_model.py
    ├── prepare_assets.py
    ├── make_zips.py
    ├── verify_package.py
    ├── verify_in_blender.py
    ├── render_references.py
    └── uv_sheet.py
```

## Development and tests
```bash
pip install pytest pillow ruff
pytest            # plain-Python tests (zips, trace scan, UV sheet)
pip install "bpy==5.2.6"   # Blender as a Python module (Python 3.13)
pytest            # now also runs the full pipeline on a generated test model
ruff check .
```
The Blender tests build a small fake "AI" model, run `prepare_assets.py` → `make_zips.py` → `verify_package.py`
and check scale, floating-piece detection, texture format, the fresh-unzip verification and the trace scan.
GitHub Actions runs the plain tests on Windows, macOS and Linux and the Blender tests on Linux.
See [CONTRIBUTING.md](CONTRIBUTING.md).

## Limitations
- Built for static, single-texture (Base Color) AI meshes — no rigging, LODs or PBR baking.
- Examples use Windows paths (`C:\Users\Public\…` as the neutral export folder); on macOS/Linux use a folder without your user name in its path, e.g. `/Users/Shared/FabWork`.
- FBX files store the absolute export path. The trace scan in `verify_package.py` catches it if you pass your user name in `--forbid`, but it cannot remove it — export from a neutral folder.
- Price guidance is a starting point, not based on Fab sales data.
