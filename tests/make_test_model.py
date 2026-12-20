"""Write a small fake "AI-generated" model for the tests (run with Blender or the bpy module).

    python make_test_model.py -- <out_dir> [png|jpg]

<out_dir>/src.fbx: one object named like a Tripo export, a subdivided box (enough vertices not to be
treated as junk), a tiny detached box 1.5 m away (a floating-island candidate), smart-projected UVs and an
embedded Base Color texture named after the AI tool.
"""
import bpy, sys, os

args = sys.argv[sys.argv.index("--") + 1:]
out = args[0]; fmt = (args[1] if len(args) > 1 else "png").upper()
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
o = bpy.context.active_object; o.name = "tripo_4dbe519f_house"
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=3); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.mesh.primitive_cube_add(size=0.05, location=(1.5, 0, 0.5))
bpy.ops.object.select_all(action='SELECT'); bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project()
bpy.ops.object.mode_set(mode='OBJECT')
ext = {"PNG": ".png", "JPEG": ".jpg", "JPG": ".jpg"}[fmt]
img = bpy.data.images.new("tripo_texture", 64, 64); img.generated_color = (0.8, 0.3, 0.2, 1)
path = os.path.join(out, "tripo_texture" + ext)
sc = bpy.context.scene; sc.render.image_settings.file_format = "JPEG" if ext == ".jpg" else "PNG"
img.save_render(path, scene=sc)                 # writes in the scene's format (Image.save keeps PNG)
img.source = 'FILE'; img.filepath = path; img.reload()
m = bpy.data.materials.new("tripo_material"); m.use_nodes = True
t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img
m.node_tree.links.new(t.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
o.data.materials.append(m)
bpy.ops.export_scene.fbx(filepath=os.path.join(out, "src.fbx"), path_mode='COPY', embed_textures=True)
os.remove(path)            # only the copy embedded in the FBX remains
print("MODEL_OK")
