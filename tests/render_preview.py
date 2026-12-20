"""Render a preview of all models (cut open with sweep 270°).

blender --background --factory-startup --python tests/render_preview.py -- out.png
"""

import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import cylinder_models  # noqa: E402

cylinder_models.register()
out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(ROOT, "preview.png")

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

cut = math.radians(270)
models = [
    ("cylmod_hollow_cylinder", dict()),
    ("cylmod_core_shell_cylinder", dict(gap=0.05)),
    ("cylmod_multi_core_shell_cylinder", dict(gap=0.05, face_thickness=0.2)),
    ("cylmod_multi_core_shell_cylinder", dict(gap=0.05, face_thickness=0.0, n_shells=4,
                                              thickness=0.15)),
    ("cylmod_core_shell_bicelle", dict(gap=0.05, thick_face=0.3)),
    ("cylmod_stacked_disks", dict(gap=0.03, radius=1.0)),
    ("cylmod_capped_cylinder", dict()),
    ("cylmod_elliptical_cylinder", dict(radius_minor=0.6)),
]
for i, (op, kw) in enumerate(models):
    x = (i % 4) * 3.2
    z = -(i // 4) * 5.5
    getattr(bpy.ops.mesh, op)(sweep=cut, segments=96, location=(x, 0, z), **kw)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'
scene.display.shading.show_cavity = True
scene.render.resolution_x = 1600
scene.render.resolution_y = 1200
scene.render.film_transparent = False

cam_data = bpy.data.cameras.new("Cam")
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 15.5
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
target = Vector((4.8, 0, -2.75))
cam.location = target + Vector((-9, -14, 7))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam

scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print("WROTE", out)
cylinder_models.unregister()
