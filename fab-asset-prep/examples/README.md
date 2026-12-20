# Example configs for `prepare_assets.py`

- `config_single.json` – one product (`<Folder>_FBX`, `<Folder>_GLB`, `<Folder>_Blender`)
- `config_pack.json` – a pack (`<Pack>/{Blender_Project,FBX,GLB,Textures}`)

Paths use a neutral folder (`C:/Users/Public/FabWork` on Windows). On macOS/Linux use something like
`/Users/Shared/FabWork` or `/tmp/FabWork` — never a folder whose path contains your user name, because
FBX files store the absolute export path. Field meanings are in the docstring of `scripts/prepare_assets.py`.
