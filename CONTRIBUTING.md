# Contributing

Thanks for helping. Bug reports, fixes and support for more marketplaces or model sources are welcome.

## Ground rules
- **Never commit real models, textures, renders or zips** (`.gitignore` blocks the usual formats). Tests generate
  their own tiny model (`tests/make_test_model.py`); add to that generator if you need a new case.
- Keep the skill's principles: don't damage the user's files, don't remodel, keep listings honest.
- Scripts must keep working when run directly (`blender -b --factory-startup --python script.py -- …` or plain `python`).

## Set up
```bash
pip install pytest pillow ruff "bpy==5.2.6"   # bpy = Blender as a Python module, needs Python 3.13
pytest
ruff check .
```
Without `bpy` the Blender pipeline tests are skipped; CI runs them on Linux. Headless rendering on Linux needs
`libegl1` (`sudo apt-get install libegl1`).

## Pull requests
- One topic per PR, with a test when behaviour changes (a failing test first is ideal).
- Update `README.md` / `SKILL.md` / `CHANGELOG.md` when you change what a script does or prints.
- Describe how you tested it (Blender version, OS).
