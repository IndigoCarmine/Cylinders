"""Screenshot Blender's UI with the add-on's Redo panel open.

blender --factory-startup --enable-event-simulate --python tools/capture_ui.py -- <en|ja> <out.png>

Run with a throw-away BLENDER_USER_RESOURCES so that no preferences are saved.
Blender opens a window, adds a model, saves a screenshot and quits.
"""

import math
import os
import sys

import bpy
from mathutils import Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import cylinder_models  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
LANG, OUT = args[0], os.path.abspath(args[1])

prefs = bpy.context.preferences
prefs.view.show_splash = False
if LANG == "ja":
    prefs.view.language = 'ja_JP'
    prefs.view.use_translate_interface = True
    prefs.view.use_translate_tooltips = True
    prefs.view.use_translate_reports = True
cylinder_models.register()


def view3d():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == 'VIEW_3D'),
               key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == 'WINDOW')
    return win, area, region


def steps():
    win, area, region = view3d()
    with bpy.context.temp_override(window=win, area=area, region=region):
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob)
        space = area.spaces.active
        space.shading.type = 'SOLID'
        space.shading.color_type = 'MATERIAL'
        space.shading.show_cavity = True
        space.overlay.show_floor = True
        # undo=True registers the operator, so that its Redo panel is shown.
        bpy.ops.mesh.cylmod_multi_core_shell_cylinder(
            'INVOKE_DEFAULT', True,
            radius=0.5, length=3.0, n_shells=4, shell_mode='PER_SHELL', gap=0.05,
            sweep=math.radians(270), segments=96,
            shells=[{"name": "", "thickness": t, "face_thickness": f}
                    for t, f in ((0.15, 0.25), (0.3, 0.0), (0.15, 0.15), (0.25, 0.0))])
    yield 0.5
    with bpy.context.temp_override(window=win, area=area, region=region):
        r3d = area.spaces.active.region_3d
        r3d.view_perspective = 'PERSP'
        r3d.view_rotation = Euler((math.radians(68), 0, math.radians(45)), 'XYZ').to_quaternion()
        bpy.ops.view3d.view_selected()
        r3d.view_distance *= 1.15
    yield 1.0
    # Expand the collapsed Redo panel by clicking its header
    # (needs --enable-event-simulate).
    hud = next((r for r in area.regions if r.type == 'HUD'), None)
    if hud is not None and hud.height < 60:
        x, y = hud.x + 30, hud.y + hud.height // 2
        win.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
        win.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
        win.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
        yield 0.5
        win.event_simulate(type='MOUSEMOVE', value='NOTHING',
                           x=area.x + area.width - 40, y=area.y + area.height // 2)
    yield 1.5
    with bpy.context.temp_override(window=win):
        bpy.ops.screen.screenshot(filepath=OUT)
    # 3D viewport bounds (top-left origin) for tools/crop_ui.py
    top = win.height - (area.y + area.height)
    with open(OUT + ".box", "w") as f:
        f.write(f"{area.x} {top} {area.width} {area.height}")
    print("WROTE", OUT)
    yield 0.3
    bpy.ops.wm.quit_blender()


gen = steps()


def tick():
    try:
        return next(gen)
    except StopIteration:
        return None


bpy.app.timers.register(tick, first_interval=2.0)
