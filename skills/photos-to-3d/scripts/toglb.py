# blender -b --python toglb.py -- in.usdz out.glb
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.usd_import(filepath=a[0]); bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_image_format='JPEG', export_jpeg_quality=92)
