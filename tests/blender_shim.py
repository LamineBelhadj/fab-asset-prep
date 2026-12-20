"""Stand-in for the Blender executable when only the `bpy` Python module is installed (tests / CI).

Accepts the command line the scripts use - `-b --factory-startup --python <script> -- <args>` - and runs
<script> with this Python, so `import bpy` comes from the pip module.
"""
import runpy, sys

a = sys.argv[1:]
script = a[a.index("--python") + 1]
rest = a[a.index("--") + 1:] if "--" in a else []
sys.argv = [script, "--", *rest]
runpy.run_path(script, run_name="__main__")
