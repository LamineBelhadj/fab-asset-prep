# Targeted fixes for AI-generated meshes

All of these run in Blender background mode on a copy. Always: highlight the selection in red and render it
*before* deleting/changing anything, then render before/after from several angles and look. Revert a fix that
looks worse (e.g. backing panels that stick out of the silhouette).

Highlight trick: append a red emissive material and set `material_index` on the candidate faces, render, inspect.

## Contents
1. Finding problems
2. Stray pieces / spikes / extra tails
3. Inside-out (exposed inward) faces
4. Broken section on a symmetric object → mirror the good side
5. See-through gaps → dark backing panels
6. Baked marks in the texture → inpaint over the 3D surface
7. Wrong size / facing
8. Small things that leak data or confuse buyers
9. Shell / Blender pitfalls met in practice

## 1. Finding problems
- Render 4 sides + top + a "cut" view (camera `clip_start` through the middle) — shows hollowness.
- Islands: list connected parts with bbox, vert count, gap to the rest (BVH `find_nearest`). Floating = small + gap > ~5 cm.
  `prepare_assets.py` only *reports* these (`floating_candidates` with centres) unless `"delete": true` — ruins,
  debris and foliage have many intended loose pieces, so highlight-render them and decide per asset.
- Exposed inward faces: see section 3.
- See-through: cast rays along X and Y over a grid covering the silhouette; cells whose ray escapes AND that are
  *not connected to the grid border* are enclosed holes (border-connected escapes are just sky around the shape).
- Smeared/stretched texture: per-face UV area / 3D area far below the median. (On Tripo models usually none — the
  "dark smeared sheet" was actually inside-out faces.)
- Texture overlap: rasterise UV triangles, count pixels covered twice; check where in 3D they are.
- Ask the user for screenshots of anything they spotted; locate it by the colours/props in the screenshot
  (e.g. banner on the right, buttress on the left) and by the axis lines visible in their viewport.

## 2. Stray pieces / spikes / extra tails
- Small detached islands with a clear purpose-less shape (spikes made of many tiny tan segments, a second tail stub,
  ear-shaped plates on a collar): select by **texture colour** of the piece (sample the base-colour texture at its UVs:
  mean brightness, warm/cool) plus a **proximity grow** (other small islands within ~12 cm), never by size alone —
  window posts and shutters are also thin islands.
- Exclude intended parts by vert count (pots ~50 verts, ledges) and check with the red highlight first.
- After deleting, a baked mark may remain on the surface it touched → section 6.

## 3. Inside-out faces (flip, keep shading)
```python
# faces pointing INTO the object whose back side is visible from outside
for f in bm.faces:
    if abs(f.normal.z) > 0.6 or f.calc_area() < 0.01: continue
    radial = (center_of_face - object_centre_xy); radial.z = 0
    if normal_xy.dot(radial_dir) > -0.5: continue          # must point inward
    if bvh.ray_cast(c - n*0.01, -n, 1000)[0] is None: flag  # back side escapes to the sky
```
Flip with `bmesh.ops.reverse_faces` and re-apply custom normals: read `me.corner_normals` keyed by
(polygon index, vertex index) before, write them back negated for flipped faces with `normals_split_custom_set`.
`prepare_assets.py` does this with `"flip_exposed_inward_faces": true`. For open cloth/foliage (tents, flags)
think first — single-sided cloth is visible from one side only in engines whichever way it faces.

## 4. Broken section on a symmetric object → mirror the good side
Used for a chapel corner that had pale grey panels and shards while the opposite corner was clean.
1. Draw horizontal sections (intersect faces with z-planes) of both sides with the mirrored outline overlaid to confirm
   the walls line up (within ~1 cm) and to choose a box around the section.
2. `bisect_plane` all faces touching the box (and its mirror) on all 6 box planes so the cut is exact.
3. Duplicate the object, delete everything outside the good box, set `scale.x = -1`, `transform_apply(scale=True)`
   (Blender flips winding and custom normals correctly for negative scale).
4. Delete the faces inside the broken box on the original, `bpy.ops.object.join()`, weld the seam with
   `remove_doubles(dist=0.004)` limited to verts on the box planes.
For a flipped half that only needs texture (geometry fine): flip it (section 3), then for each loop find the nearest
point on the mirrored good faces (BVH of good triangles grouped by mirrored normal) and copy the UV with
`mathutils.geometry.barycentric_transform`.

## 5. See-through gaps → dark backing panels
Only for real gaps (enclosed holes, section 1). Place a two-sided quad (two faces with their own verts, 2 mm apart —
`faces.new` refuses a second face on the same verts) at the object's mid-plane covering the hole's bbox, with a new
plain material (`M_<Name>_InteriorShadow`, base colour ~0.025). It adds 1 material to the Fab count.
Check the outside renders: panels must not poke out of the silhouette. Skip intentional openings (open stalls,
woodsheds, ruins) — a flat black panel there looks worse than sky.

## 6. Baked marks in the texture → inpaint over the 3D surface
A removed piece often leaves its contact mark painted in the texture (pale ovals, outlines). 2D image inpainting
fails because the area spans many UV islands. What worked:
1. Locate: ray-cast from a camera through the mark → hit point (3D centre).
2. For all triangles within ~7 cm: rasterise their UV triangles (with a small gutter), store each texel's 3D position.
3. Classify the mark texels by colour (closer to the mark colour sampled at the centre than to the body colour sampled
   in a ring 4–6 cm away), grow 8 mm in 3D to include the soft outline.
4. Fill with a **harmonic (membrane) fill** in 3D: texels within 2.5 mm are neighbours; clean texels are the fixed
   boundary; iterate `value = mean(neighbours)` ~1500 times. (Nearest-neighbour averages looked blotchy; a fitted
   colour gradient drifted brighter — the membrane fill blended invisibly.)
5. Write back as JPG quality 95, subsampling 0; re-export FBX/GLB (their textures are embedded) and rebuild zips.
Back up the texture first and show before/after renders.

## 7. Wrong size / facing
- Read door height from a gridded orthographic render; scale so doors ≈ 2 m. Report the resulting sizes.
- If the user disagrees with a size (e.g. "it's a decorative fantasy prop"), keep theirs.
- Rotate about Z so the front (door, face, tent opening) looks along −Y.

## 8. Small things that leak data or confuse buyers
- Texture/UV/material/object names with tool ids (`tripo_…`, uuid) → rename; UV map → `UVMap`.
- Image `filepath` buffers keep old bytes: set `filepath = "_"*1000` before the real path.
- File Browser `params.directory` stores the user's Documents path inside the .blend: overwrite it after the last save step.
- FBX stores the absolute export path → export from `C:\Users\Public\…`.
- `.blend1` backups next to the .blend contain old data → delete before zipping.
- Collection named after a pack inside a single-asset file → rename to the product name.
- Unused materials/images from other generations → `orphans_purge` (recursive, 3×).
- Source files: rename Arabic/misspelled names on request; a byte-identical duplicate (`md5sum`) is not a second model.

## 9. Shell / Blender pitfalls met in practice
- `rm -rf "$P/$D"` is blocked by the safety check → `rm -rf "${P:?}/${D:?}"`.
- Windows can't delete a folder whose file is open in Blender ("Device or resource busy") — copying over still works.
- Case-only renames on Windows (`snowman` → `Snowman`): rename via a temp name.
- Blender's Python has no Pillow: export data as JSON and draw with system Python.
- Long full-image PIL median filters (k≥45 on 4K) take minutes — crop to the area first.
- After restoring/swapping files the user's open Blender still shows the old version in memory: tell them not to
  save; reload only if `is_dirty` is False.
- Workbench `color_type='TEXTURE'` renders back faces with texture — inside-out faces are invisible there; use
  `show_backface_culling=True` renders to reveal them.
