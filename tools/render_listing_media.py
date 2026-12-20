"""Render the images for the extensions.blender.org listing into docs/listing/.

blender --background --factory-startup --python tools/render_listing_media.py [-- icon featured models gap]

- icon.png          256 x 256 PNG (transparent)
- featured.png      1920 x 1080
- preview_models.png 1920 x 1080, all models cut open, with their names
- preview_gap.png   1920 x 1080, gap and open/closed ends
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

OUT = os.path.join(ROOT, "docs", "listing")
os.makedirs(OUT, exist_ok=True)
CUT = math.radians(270)
NOTCH = math.radians(315)     # bisector of the removed quarter


# ---------------------------------------------------------------------------
# Scene helpers
# ---------------------------------------------------------------------------

def reset(x=1920, y=1080):
    """Empty scene; the resolution is set first because camera framing uses it."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x = x
    scene.render.resolution_y = y
    scene.render.resolution_percentage = 100
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.color = (0.02, 0.022, 0.028)
    tree = world.node_tree
    bg = next(n for n in tree.nodes if n.type == 'BACKGROUND')
    bg.inputs["Color"].default_value = (0.035, 0.04, 0.05, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    return scene


def add(op, loc=(0, 0, 0), rot_z=0.0, **kw):
    """Add a model, stand it on z = 0, return its objects."""
    kw.setdefault("segments", 128)
    kw.setdefault("sweep", CUT)
    getattr(bpy.ops.mesh, op)(location=loc, rotation=(0, 0, rot_z), **kw)
    root = bpy.context.view_layer.objects.active
    objs = [root] + list(root.children)
    bpy.context.view_layer.update()
    zmin = min((o.matrix_world @ Vector(c)).z for o in objs if o.type == 'MESH'
               for c in o.bound_box)
    root.location.z -= zmin
    bpy.context.view_layer.update()
    return objs


def polish_materials(roughness=0.35):
    for mat in bpy.data.materials:
        if not mat.name.startswith("Cyl_") or mat.node_tree is None:
            continue
        for node in mat.node_tree.nodes:
            if node.type == 'BSDF_PRINCIPLED':
                node.inputs["Roughness"].default_value = roughness
                if "Coat Weight" in node.inputs:
                    node.inputs["Coat Weight"].default_value = 0.25


def area_light(name, loc, target, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy
    data.size = size
    data.color = color
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


def lights(center, scale=1.0):
    c = Vector(center)
    area_light("Key", c + Vector((-6, -8, 9)) * scale, c, 1500 * scale ** 2, 6 * scale)
    area_light("Fill", c + Vector((9, -5, 4)) * scale, c, 500 * scale ** 2, 8 * scale,
               (0.85, 0.9, 1.0))
    area_light("Rim", c + Vector((2, 9, 7)) * scale, c, 900 * scale ** 2, 5 * scale,
               (1.0, 0.95, 0.9))


def floor(size=200.0, color=(0.05, 0.055, 0.065)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    ob = bpy.context.active_object
    mat = bpy.data.materials.new("Floor")
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.6
    ob.data.materials.append(mat)
    return ob


def camera(objs, azimuth, elevation, lens=50.0, margin=1.1, ortho=False):
    scene = bpy.context.scene
    data = bpy.data.cameras.new("Cam")
    data.lens = lens
    if ortho:
        data.type = 'ORTHO'
    cam = bpy.data.objects.new("Cam", data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    direction = Vector((math.cos(elevation) * math.cos(azimuth),
                        math.cos(elevation) * math.sin(azimuth),
                        math.sin(elevation)))
    cam.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type in ('MESH', 'FONT')
           for c in o.bound_box]
    center = sum(pts, Vector()) / len(pts)
    pts = [center + (p - center) * margin for p in pts]
    flat = [x for p in pts for x in p]
    loc, scale = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), flat)
    cam.location = loc
    if ortho:
        data.ortho_scale = scale
        return cam, center
    # Tighten: move the camera along its axis until the projected extent
    # fills the frame (camera_fit_coords leaves a generous border).
    from bpy_extras.object_utils import world_to_camera_view
    for _ in range(6):
        bpy.context.view_layer.update()
        ndc = [world_to_camera_view(scene, cam, p) for p in pts]
        xs = [v.x for v in ndc]
        ys = [v.y for v in ndc]
        span = max(max(xs) - min(xs), max(ys) - min(ys))
        # recentre
        cx = (max(xs) + min(xs)) / 2 - 0.5
        cy = (max(ys) + min(ys)) / 2 - 0.5
        dist = (cam.location - center).length
        right = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
        up = cam.matrix_world.to_3x3() @ Vector((0, 1, 0))
        aspect = scene.render.resolution_y / scene.render.resolution_x
        half_w = dist * (data.sensor_width / 2) / data.lens
        if aspect > 1.0:
            half_w /= aspect
        cam.location += right * (cx * 2 * half_w) + up * (cy * 2 * half_w * aspect)
        cam.location = center + (cam.location - center) * span
    return cam, center


def view_axes(azimuth):
    """Unit vectors on the floor: toward the camera, and to the camera's right."""
    toward = Vector((math.cos(azimuth), math.sin(azimuth), 0.0))
    right = Vector((-math.sin(azimuth), math.cos(azimuth), 0.0))
    return toward, right


def label(text, loc, size, azimuth):
    """Text lying flat on the floor, readable from a camera at ``azimuth``."""
    curve = bpy.data.curves.new(text, 'FONT')
    curve.body = text
    curve.size = size
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    ob = bpy.data.objects.new(text, curve)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (loc[0], loc[1], 0.005)
    ob.rotation_euler = (0.0, 0.0, azimuth + math.pi / 2)
    mat = bpy.data.materials.get("Label") or bpy.data.materials.new("Label")
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Base Color"].default_value = (0.9, 0.9, 0.92, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    bsdf.inputs["Emission Strength"].default_value = 0.8
    curve.materials.append(mat)
    return ob


def render(name, x, y, transparent=False, samples=None):
    scene = bpy.context.scene
    scene.render.resolution_x = x
    scene.render.resolution_y = y
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent
    scene.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    if samples:
        scene.cycles.samples = samples
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", scene.render.filepath)


# ---------------------------------------------------------------------------
# Images
# ---------------------------------------------------------------------------

def icon():
    reset(512, 512)
    objs = add("cylmod_multi_core_shell_cylinder", radius=0.55, length=1.5, n_shells=3,
               thickness=0.3, face_thickness=0.3, gap=0.06)
    polish_materials()
    cam, center = camera(objs, NOTCH, math.radians(34), lens=60, margin=1.05)
    lights(center, 0.6)
    # Rendered at 512 px and scaled down by the caller for clean edges.
    render("icon_512.png", 512, 512, transparent=True, samples=128)


def featured():
    reset()
    floor()
    objs = []
    objs += add("cylmod_core_shell_bicelle", loc=(-6.2, 1.2, 0), rot_z=0.25,
                radius=1.6, thick_rim=0.35, thick_face=0.3, length=1.0, gap=0.06)
    objs += add("cylmod_multi_core_shell_cylinder", loc=(-2.6, -0.4, 0),
                radius=0.5, length=3.6, n_shells=3, thickness=0.28,
                face_thickness=0.28, gap=0.06)
    objs += add("cylmod_hollow_cylinder", loc=(0.6, 1.4, 0), radius=0.75,
                thickness=0.3, length=4.4)
    objs += add("cylmod_multi_core_shell_cylinder", loc=(3.6, -0.6, 0),
                radius=0.35, length=3.0, n_shells=4, thickness=0.18, gap=0.05)
    objs += add("cylmod_stacked_disks", loc=(6.6, 1.2, 0), radius=1.15,
                thick_core=0.22, thick_layer=0.1, n_stacking=6, gap=0.04)
    polish_materials()
    cam, center = camera(objs, NOTCH - math.radians(8), math.radians(20), lens=55,
                         margin=1.12)
    lights(center, 1.2)
    render("featured.png", 1920, 1080, samples=128)


MODELS = [
    # back row: tall models
    ("Cylinder", "cylmod_cylinder", dict(radius=0.9, length=3.0)),
    ("HollowCylinder", "cylmod_hollow_cylinder", dict(radius=0.7, thickness=0.25, length=3.0)),
    ("CoreShellCylinder", "cylmod_core_shell_cylinder",
     dict(radius=0.7, thickness=0.25, length=2.6, gap=0.05)),
    ("MultiCoreShellCylinder", "cylmod_multi_core_shell_cylinder",
     dict(radius=0.4, length=2.6, n_shells=3, thickness=0.2, face_thickness=0.2, gap=0.05)),
    # front row: short models, so that the labels behind them stay visible
    ("CoreShellBicelle", "cylmod_core_shell_bicelle",
     dict(radius=1.0, thick_rim=0.3, thick_face=0.25, length=0.6, gap=0.05)),
    ("EllipticalCylinder", "cylmod_elliptical_cylinder",
     dict(radius_minor=0.6, axis_ratio=1.6, length=1.4)),
    ("CappedCylinder", "cylmod_capped_cylinder", dict(radius=0.7, radius_cap=0.9, length=0.8)),
    ("StackedDisks", "cylmod_stacked_disks",
     dict(radius=1.0, thick_core=0.2, thick_layer=0.08, n_stacking=4, gap=0.03)),
]


def models():
    reset()
    floor()
    toward, right = view_axes(NOTCH)
    objs, labels = [], []
    spacing = 3.3
    for i, (name, op, kw) in enumerate(MODELS):
        row, col = divmod(i, 4)          # row 0 at the back, row 1 in front
        u = (col - 1.5) * spacing + (0.25 if row else -0.25) * spacing
        v = 5.4 if row == 0 else 0.0     # distance away from the camera
        pos = right * u - toward * v
        objs += add(op, loc=tuple(pos), **kw)
        labels.append(label(name, pos + toward * 1.45, 0.3, NOTCH))
    polish_materials()
    cam, center = camera(objs + labels, NOTCH, math.radians(34), lens=45, margin=1.04)
    lights(center, 1.1)
    render("preview_models.png", 1920, 1080, samples=96)


def gap():
    reset()
    floor()
    toward, right = view_axes(NOTCH)
    common = dict(radius=0.5, length=3.0, n_shells=3, thickness=0.28)
    cases = [
        ("gap = 0", dict(face_thickness=0.28, gap=0.0)),
        ("gap = 0.08", dict(face_thickness=0.28, gap=0.08)),
        ("face thickness = 0", dict(face_thickness=0.0, gap=0.08)),
        ("Per Shell", dict(shell_mode='PER_SHELL', gap=0.06, n_shells=4,
                           shells=[{"name": "", "thickness": t, "face_thickness": f}
                                   for t, f in ((0.12, 0.3), (0.35, 0.0),
                                                (0.15, 0.15), (0.3, 0.0))])),
    ]
    objs, labels = [], []
    for i, (text, kw) in enumerate(cases):
        pos = right * ((i - 1.5) * 3.3)
        params = dict(common)
        params.update(kw)
        objs += add("cylmod_multi_core_shell_cylinder", loc=tuple(pos), **params)
        labels.append(label(text, pos + toward * 1.7, 0.3, NOTCH))
    polish_materials()
    cam, center = camera(objs + labels, NOTCH, math.radians(22), lens=55, margin=1.05)
    lights(center, 1.0)
    render("preview_gap.png", 1920, 1080, samples=96)


JOBS = {"icon": icon, "featured": featured, "models": models, "gap": gap}

if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(JOBS)
    for n in names:
        JOBS[n]()
