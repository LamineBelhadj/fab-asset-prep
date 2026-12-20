---
name: fab-asset-prep
description: Prepare AI-generated 3D models (Tripo, Meshy, etc.) for sale on the Fab marketplace using Blender — inspect, fix defects, real-world scale, clean names, strip AI-tool traces and personal paths, export FBX/GLB/Blender with per-format zips, verify from a fresh unzip, render honest listing reference screenshots, and write the listing (title, description, tags, Fab form values, AI-image prompts). Use this skill whenever the user wants to get 3D models, a props pack, a single asset or a set of buildings "ready for Fab", "ready to upload", "ready to sell", wants to clean/fix/QC AI-generated models in Blender, needs FBX/GLB/Blender zips for a marketplace, needs thumbnails/screenshots/prompts for a 3D listing, or asks what to put in a Fab listing form — even if they don't say "Fab" explicitly (Sketchfab/CGTrader/Unreal/Unity marketplaces work the same way).
---

# Fab asset preparation

Turn raw AI-generated models into clean, honest, upload-ready Fab products, and give the user everything for the listing.

The user is usually a beginner seller with folders of `.fbx` files from Tripo and a `.blend` scene. They care about: files that open correctly for buyers, no traces of the AI tool or of their own PC paths, a fair honest listing, and not having their own work overwritten.

## Ground rules (why they matter)

- **Never damage the user's files.** Work in Blender **background mode** (`blender -b --factory-startup --python script.py -- args`) on copies. Only touch the user's live Blender (MCP) to *read* state or to open/reload a file when `bpy.data.is_dirty` is False — otherwise you destroy unsaved work. Back up a delivery folder (`_Backup_<name>_vN`) before replacing it, and keep the previous version when the user asks to swap versions.
- **Export from a neutral folder** like `C:\Users\Public\Fab<Name>` and delete it afterwards. FBX files embed absolute paths (`ApplicationNativeFile`, texture `FileName`) and `.blend` files keep the File Browser's last directory — exporting from the user's profile folder leaks their username/OneDrive path to buyers.
- **Honesty in the listing.** Never claim "Game Ready", "Clean/Optimized Topology", "PBR Materials", "Rigged", "LODs", "Interior" unless true. AI meshes usually have: 1 Base Color texture, auto-generated fragmented UVs, ~15–30k tris, no LODs/collision. Fab requires accurate media; misleading badges cause refunds and rejections. Keep the "AI-generated: Yes" checkbox — removing tool names from files is fine, hiding AI use is not.
- **Don't remodel.** Fix only real defects (spikes, floating bits, broken/inside-out faces, see-through gaps, baked marks) and keep the art. If something can't be fixed safely, report it instead (e.g. a smeared texture on the back → suggest removing the asset or regenerating).
- **Shell safety.** Guard every `rm -rf` with `${VAR:?}`; refuse to overwrite an existing temp/backup folder.

## Workflow

Keep a task list and give the user short progress updates — these jobs take many steps.

### 1. Inspect
Run `scripts/inspect_model.py` on each source (FBX/GLB/.blend). It prints per-object stats (verts, tris, islands, open edges, UV maps, materials/texture nodes, custom normals) and renders 4 sides + top to PNGs. Look at every render — problems hide on the back. Check for: duplicates (compare `md5sum` of source files — a "bell.fbx" can be a byte-identical copy of another model), missing objects (compare the .blend's objects with the folder's FBX files), wrong-side textures.

If the user's live Blender has unsaved changes they want used, save a **copy** from it (`bpy.ops.wm.save_as_mainfile(filepath=..., copy=True)`) — never save over their file.

### 2. Decide orientation and real-world scale
Tripo normalises everything to ~1 unit. Render the four sides with a height grid (see `inspect_model.py --grid`) and read off the door height (buildings) or obvious reference (character height, prop size). Target: doors ≈ 2.0 m, humans 1.7–1.8 m, props at real size (a cookie is 15 cm, a tree 2–2.5 m). Choose the rotation so the **front faces −Y** (Blender convention). Confirm odd choices with the user (e.g. "is the gingerbread house a building or a tabletop decoration?") but respect their answer.

### 3. Prepare + fix + export
Write a small JSON config and run `scripts/prepare_assets.py` (see the docstring for the format). It:
- bakes transforms, rotates/scales, sets pivot at bottom-centre, lays pack items out in a row
- reports small floating islands (gap > 5 cm) with their position — by default it does **not** delete them: AI models
  contain intended loose bits (debris, leaves, chain links). Highlight-render the candidates, then set `"delete": true`
  (a test on a 5-house pack flagged 30+ pieces on a ruin where only 1–2 were real junk)
- optionally flips **exposed inward-facing faces** (they look fine in Blender but become holes in Unreal/Unity) while preserving custom normals
- renames to `SM_<Name>` / `M_<Name>` / `T_<Name>_BaseColor.<ext>` (pack; the extension follows the real image format) or `<Name>` style (single), UV map → `UVMap`, removes dangling Normal Map nodes, purges orphans
- writes textures out of the FBX, uses relative paths, clears stale path buffers and File Browser dirs
- saves the .blend and exports FBX (textures embedded, `path_mode='COPY'`) and GLB, singles at origin + pack file

Then targeted fixes when needed — see `references/fixes.md` (spike/junk removal by texture colour, mirroring a broken symmetric section, see-through backing panels, texture inpainting of baked marks, collection renames). Always render before/after and look before keeping a fix; revert fixes that look worse.

### 4. Package
`scripts/make_zips.py` builds one zip per format with a single root folder (`<Name>/...`):
- `<Name>_FBX.zip` → FBX + `Textures/`
- `<Name>_GLB.zip` → GLB
- `<Name>_Blender.zip` → `Blender_Project/*.blend` + `Textures/`
Delete `*.blend1` and `.fbm` folders first.

### 5. Verify (from a fresh unzip)
Run `scripts/verify_package.py`: extracts all zips to an empty temp folder, opens the .blend and imports every FBX/GLB in clean scenes, checks mesh count, dimensions vs. a reference, 4096 texture connected to Base Color, 1 UV map and UV area unchanged; then scans every file for `tripo|<username>|OneDrive|<source folder names>|uuid-like ids`. Report honestly — if something fails, say so.

### 6. Listing images
Run `scripts/render_references.py` + `scripts/uv_sheet.py`: 1920×1080 hero (3/4), front, side, back, wireframe (clay + glowing wire), texture+UV sheet; for packs also a lineup and per-asset close-ups. Check them (horizon band, crop, dark fronts) and re-render if needed. Send them to the user.

### 7. Listing text
Use `references/listing.md` for: AI-image prompts per image (with "keep the model identical" + "Environment not included"), title/description template, tags, Fab form values, pricing guidance, which files to upload.

## Fab form cheat sheet
Read numbers from the actual files (stats script): Total triangles, Triangles/Quads/Polygons(n-gons), Vertices, Unique meshes, Materials (count every material — e.g. an added shadow material), Textures (unique count — Fab often double-counts embedded+folder textures, tell the user to correct it), Texture resolution 4096, UV channels 1, Clean UV No (auto UVs), Overlapping UV No (unless real), UDIM No, Vertex colors No, Scanned No, LODs No, Collision No, all animation No / tracks 0, Characters empty for static models, bounding box optional (state metres/cm), Pack Yes/No, AI-generated Yes.

## Final report to the user
Short and concrete: what was fixed (with counts), what was not and why, file locations (zips to upload, backups), anything they must do (don't save the open Blender over the file, correct Fab's texture count, etc.).
