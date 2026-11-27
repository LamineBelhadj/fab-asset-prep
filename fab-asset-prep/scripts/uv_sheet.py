"""Make the honest 'Texture + UV layout' image from render_references.py output (plain Python + Pillow).

    python uv_sheet.py <out_dir>

For every <Name>_uv.json in <out_dir>: writes <Name>_06_Texture_UV.png (1920x1080: real texture on the left,
real UV edges on the right), prints the stats (tris, verts, size) to use in listing text, then deletes the json.
"""
import os, sys, json
from PIL import Image, ImageDraw

out = sys.argv[1]
for f in sorted(os.listdir(out)):
    if not f.endswith("_uv.json"): continue
    d = json.load(open(os.path.join(out, f))); info = d["info"]; name = f[:-8]
    S = 1024
    uvimg = Image.new("RGB", (S, S), (16, 14, 30)); dr = ImageDraw.Draw(uvimg)
    for a, b in d["edges"]:
        dr.line([(a[0] * S, (1 - a[1]) * S), (b[0] * S, (1 - b[1]) * S)], fill=(190, 150, 255), width=1)
    sheet = Image.new("RGB", (1920, 1080), (12, 10, 24)); g = ImageDraw.Draw(sheet)
    if info.get("texture") and os.path.exists(info["texture"]):
        sheet.paste(Image.open(info["texture"]).convert("RGB").resize((860, 860)), (80, 140))
    sheet.paste(uvimg.resize((860, 860)), (980, 140))
    g.rectangle([79, 139, 940, 1000], outline=(120, 100, 170)); g.rectangle([979, 139, 1840, 1000], outline=(120, 100, 170))
    sheet.save(os.path.join(out, f"{name}_06_Texture_UV.png"))
    os.remove(os.path.join(out, f))
    print(name, f"{info['tris']:,} tris", f"{info['verts']:,} verts", "size m", info["dims"])
