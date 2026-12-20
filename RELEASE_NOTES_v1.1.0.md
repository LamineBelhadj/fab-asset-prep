# fab-asset-prep v1.1.0

Bug fixes, cross-platform support, tests and CI.

### Fixed
- Textures keep their real format in the file name. PNG textures were saved as `…_BaseColor.jpg`, which some tools refuse to open.
- `verify_package.py` no longer crashes when Blender isn't at the default Windows path.
- `make_zips.py` stops with an error instead of writing an empty zip when a folder is missing.

### New
- `verify_package.py` finds Blender automatically on Windows, macOS and Linux (`--blender`, `BLENDER`, `PATH`, standard install folders).
- `--no-blender` runs the zip and trace checks only.
- Unsafe zip entries are refused.
- Ready-to-edit example configs in `fab-asset-prep/examples/`.
- Automated tests, including a full Blender pipeline run on a generated model, plus GitHub Actions CI on Windows, macOS and Linux.

### Heads-up
FBX files store the absolute path of the export folder. Export from a neutral folder, and pass your user name in `--forbid` so the verifier warns you if it leaks.

**Install:** download `fab-asset-prep.skill` below and open it in the Claude app (Save skill), or copy the `fab-asset-prep` folder into `~/.claude/skills/` for Claude Code.

Tested with Blender 5.2 LTS (automated tests on Linux; plain-Python tests on Windows, macOS and Linux).
