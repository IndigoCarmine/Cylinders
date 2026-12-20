# SPDX-License-Identifier: GPL-3.0-or-later
"""Cylinder Models: add SasView-style cylinder models to Blender.

Add > Mesh > Cylinder Models: Cylinder, EllipticalCylinder, HollowCylinder,
CoreShellCylinder, CoreShellBicelle, MultiCoreShellCylinder, CappedCylinder,
StackedDisks.
"""

# Used only when installed as a legacy add-on; extensions read
# blender_manifest.toml instead.
bl_info = {
    "name": "Cylinder Models",
    "description": "Add SasView-style hollow, core-shell and multi-shell cylinders",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Add > Mesh > Cylinder Models",
    "category": "Add Mesh",
}

if "bpy" in locals():
    import importlib
    importlib.reload(geometry)  # noqa: F821
    importlib.reload(translations)  # noqa: F821
    importlib.reload(operators)  # noqa: F821

import bpy  # noqa: E402

from . import geometry, operators, translations  # noqa: E402,F401


def register():
    translations.register(__package__)
    for cls in operators.CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.VIEW3D_MT_mesh_add.append(operators.menu_func)


def unregister():
    bpy.types.VIEW3D_MT_mesh_add.remove(operators.menu_func)
    for cls in reversed(operators.CLASSES):
        bpy.utils.unregister_class(cls)
    translations.unregister(__package__)
