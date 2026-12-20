# Changelog

## 1.1.0 — 2026-12-20
### Fixed
- `prepare_assets.py`: texture files get the extension of their real format — PNG textures were saved with a `.jpg` name.
- `verify_package.py`: no more traceback when Blender is not at the default Windows path; clear message instead.
- `make_zips.py`: stops with an error instead of writing an empty zip when a source folder is missing or empty.

### Added
- `verify_package.py`: finds Blender via `--blender`, `BLENDER`, `PATH` or the usual install folders on Windows/macOS/Linux;
  `--no-blender` for zip + trace checks only; refuses zip entries that would extract outside the temp folder.
- Example configs in `fab-asset-prep/examples/`.
- Tests: plain-Python tests and end-to-end Blender pipeline tests on a generated model (`bpy` module).
- GitHub Actions CI (lint, tests on Windows/macOS/Linux, Blender tests on Linux), CONTRIBUTING, issue templates.

## 1.0.0 — 2026-11-27
First release. See `RELEASE_NOTES_v1.0.0.md`.
