# Fab listing: images, text, tags, form, price

## Which files to upload
Upload the three zips **separately**, each under its matching format on Fab (FBX / GLB-glTF / Blender). Not the
folder that contains them, not the unzipped pack folder, not backups or test folders, not the raw source files.

## Honest badges
Use only what is true. Typical true set for AI-generated assets:
`4K Texture` · `Stylized` · `FBX • GLB • Blender` · `Real-World Scale` · (`5 Buildings` / `14 Models` for packs)
Do NOT use unless true: Game Ready, Clean Topology, Optimized Topology, PBR Materials, Rigged, Animated, LODs,
Modular, Interior. Add a small "Environment not included" / "Background not included" line when the scene shows
things that aren't in the files.

## Image set (16:9, 1920×1080)
1. Thumbnail (hero + title + badges)
2. Model showcase — front / side / back (or "Pack Contents" lineup for packs)
3. Atmosphere scene (no text)
4. Per-asset close-ups (packs)
5. Technical sheet — real wireframe + real texture/UV (these two can be uploaded as rendered, no AI needed)

Tell the user: attach the reference render to each prompt, compare the result with the real model, regenerate if
the AI changed the shape/face/colours; if the AI misspells text, generate without text and add it in Canva.

## Prompt templates
Every prompt starts with the "keep identical" sentence — it is what keeps the listing accurate.

**Thumbnail** (attach `_01_Hero`):
```
Use the attached 3D model exactly as it is — keep its shape, proportions, colors and details identical; do not redraw, restyle or add anything to the model itself. Place it on the right side of [SCENE: e.g. a magical Christmas night scene with snow, pine trees, a cozy cabin with glowing windows, full moon, purple night sky / a dark misty forest clearing at night with cold moonlight / a cinematic medieval village at dusk with wet cobblestones and warm lanterns]. Cinematic rim lighting, sharp focus on the model. Left side: large [STYLE: glowing white / golden fantasy / rough golden-brown] title "[NAME]", subtitle "Stylized 3D Model", and a row of four small glowing icons with labels: "4K Texture", "Stylized", "FBX • GLB • Blender", "Real-World Scale". Small text bottom-right: "Environment not included". 16:9, 1920x1080, marketplace thumbnail.
```
**Model showcase** (attach `_02_Front`, `_03_Side`, `_04_Back`):
```
Use the three attached renders exactly as they are — the same model from the front, side and back; do not change it. Arrange them side by side, evenly spaced, on [GROUND] in a [BACKGROUND] background. Title at the top: "Model Showcase" with thin decorative lines. Under each view a small label: "Front", "Side", "Back". 16:9, 1920x1080, clean turnaround showcase.
```
**Pack contents** (attach the lineup render):
```
Use the attached [N] 3D models exactly as they are — same order, same shapes, colors and details; do not change them. Place them side by side on a dark polished platform with soft reflections, [BACKGROUND], even lighting so every model is clearly visible. Title at the top center: "Pack Contents". Under each model, left to right, a small clean label: "[A]", "[B]", "[C]", ... 16:9, 1920x1080.
```
**Atmosphere** (attach `_01_Hero` or a group render):
```
Use the attached 3D model exactly as it is — keep it identical in shape and colors; do not add new objects, flames or effects onto the model. Create [SCENE] around it ... cinematic, shallow depth of field, no text. 16:9, 1920x1080.
```
**Technical sheet** (attach `_05_Wireframe` and `_06_Texture_UV`):
```
Use the two attached images exactly as they are — do not redraw or change the wireframe lines, the texture or the UV layout. Place the wireframe on the left and the texture-and-UV image on the right, each inside a thin glowing frame, on a [BACKGROUND]. Title at the top: "Technical Details". Small info text at the bottom: "[TRIS] triangles • [M] Material(s) • [T] × 4K Base Color Texture • FBX • GLB • Blender". 16:9, 1920x1080.
```
Never ask the AI to *invent* a wireframe or UV layout — that would show topology the product doesn't have.

## Title + description template
Match the user's existing style if they show one (emoji headers, bullet lists). Facts must come from the files.
```
[EMOJI] [Name] – [N] Stylized 3D [Models/Buildings/Model]
[One-line hook] [emoji]
[What it is + what it's perfect for, one or two lines.]

[EMOJI] Included Assets — [N] Models
* [emoji] [Asset] – [short honest detail]

📦 Formats Included
* 🟠 Blender (.blend)
* 🔵 FBX (.fbx) – textures embedded
* 🟢 GLB (.glb)
* (packs) Each asset as a separate file + one file with the full pack

🖼️ Textures
* High-resolution 4K textures (4096 × 4096)
* 1 material and 1 texture per model (Base Color)

📐 Technical Details
* Real-world scale ([sizes])
* Pivot at the bottom center, all models facing the same direction
* ~[min]–[max] triangles per model

✨ Perfect For
* 🎮 Game development  * [genre-specific]  * 🎬 Animations  * 🖥️ 3D rendering

⚠️ Please Note
* [Exterior only – no interiors; doors/windows are part of the model] (buildings)
* [Single combined mesh – parts are not separate objects] (scenes)
* Environment and props shown in the preview images are not included
* No LODs, collision or rigging

[Closing line]
Please review the included formats and files before purchasing.
```
Optional honest line: "Created with the help of AI tools and refined in Blender."

## Tags
10–20, most important first, only true ones. Example (medieval houses):
`medieval, house, building, village, fantasy, stylized, tavern, chapel, cottage, bakery, ruined house, old house, medieval village, environment, exterior, game asset, timber frame, rpg`
Avoid tags that promise missing features: interior, modular, PBR, game ready, optimized, rigged.

## Fab form fields
Read values from the files (stats from inspect/prepare output):
- Total triangles, Triangles, Quads, Polygons (n-gons), Vertices (GLB shows more vertices — split at UV seams; normal)
- Pack of multiple assets Yes/No, Assets, Unique meshes, Includes LODs No, Has collision No
- Bounding box: optional; give W × D × H in m and cm and tell the user to check the unit in Fab's help icon
- Texture resolution 4096, Materials (every material, incl. helper ones), Textures = unique texture files
  (Fab often shows double — embedded + Textures folder — tell the user to correct it), Custom shaders No,
  Normal map orientation: unselected, UV channels 1, Clean UV No (auto UVs), Overlapping UV No, UDIM No,
  Vertex colors No, Scanned No, Renderer: empty
- Rigging/animation: all No, animation tracks 0, IK bones No, Characters empty for static models
- Mature content No (usually), Generative AI used: **Yes**, NoAI meta tag: user's choice
- Category: characters (Santa, reindeer) sell better under Characters & Creatures than Tools/Objects/Decor

## Price guidance (beginner seller, AI-generated, base-colour only)
- Single prop/character: $2.99–$3.99 (hero character up to ~$3.99)
- Pack: under ~$1 per model reads as a good deal — 5 buildings $4.99–$7.99, 14 props $9.99–$12.99
- Keep singles cheaper than ~half the pack that contains them; mention the pack in each single's description
- Start low, raise after reviews; seasonal assets sell mostly Oct–Dec — publish early
- Assets with full PBR maps, clean UVs, LODs or an engine project can go higher
State that you can't see Fab sales data and these are starting points.
