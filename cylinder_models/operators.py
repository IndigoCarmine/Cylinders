# SPDX-License-Identifier: GPL-3.0-or-later
"""Add-mesh operators for the cylinder models."""

import math

import bmesh
import bpy
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty,
                       FloatProperty, IntProperty)
from bpy_extras import object_utils

from . import geometry as geo
from . import translations as tr

# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

_COLORS = {
    "Core": (0.95, 0.55, 0.15),
    "Face": (0.25, 0.55, 0.95),
    "Rim": (0.20, 0.75, 0.45),
    "Layer": (0.30, 0.60, 0.95),
}
_SHELL_COLORS = [
    (0.20, 0.45, 0.90), (0.15, 0.70, 0.65), (0.60, 0.35, 0.85),
    (0.90, 0.30, 0.35), (0.45, 0.75, 0.20), (0.95, 0.80, 0.20),
]


def _color(key):
    if key.startswith("Shell"):
        try:
            i = int(key[5:]) - 1
        except ValueError:
            i = 0
        return _SHELL_COLORS[i % len(_SHELL_COLORS)]
    return _COLORS.get(key, (0.7, 0.7, 0.7))


def _principled(mat):
    if mat.node_tree is None:
        try:
            mat.use_nodes = True        # Blender < 5.0
        except (AttributeError, TypeError):
            return None
    if mat.node_tree is None:
        return None
    for node in mat.node_tree.nodes:
        if node.type == 'BSDF_PRINCIPLED':
            return node
    return None


def get_material(key, alpha):
    """Return material ``Cyl_<key>``; create it with the palette colour if it
    does not exist.  Only the alpha of an existing material is updated."""
    name = "Cyl_" + key
    mat = bpy.data.materials.get(name)
    created = mat is None
    if created:
        mat = bpy.data.materials.new(name)
    bsdf = _principled(mat)
    if created:
        rgb = _color(key)
        mat.diffuse_color = (*rgb, alpha)
        if bsdf is not None and "Base Color" in bsdf.inputs:
            bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    else:
        c = mat.diffuse_color
        mat.diffuse_color = (c[0], c[1], c[2], alpha)
    if bsdf is not None and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = 'BLENDED' if alpha < 1.0 else 'DITHERED'
    elif hasattr(mat, "blend_method"):
        mat.blend_method = 'BLEND' if alpha < 1.0 else 'OPAQUE'
    return mat


# ---------------------------------------------------------------------------
# Mesh / object creation
# ---------------------------------------------------------------------------

def make_mesh(name, items, scale):
    """``items``: list of (MeshData, material_index)."""
    bm = bmesh.new()
    for md, mat_index in items:
        bv = [bm.verts.new((x * scale, y * scale, z * scale)) for x, y, z in md.verts]
        for f in md.faces:
            face = bm.faces.new([bv[i] for i in f])
            face.smooth = True
            face.material_index = mat_index
        for i, j in md.sharp:
            edge = bm.edges.get((bv[i], bv[j]))
            if edge is not None:
                edge.smooth = False
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


class CylinderAddBase(object_utils.AddObjectHelper):
    """Options shared by all cylinder models."""

    bl_options = {'REGISTER', 'UNDO', 'PRESET'}
    bl_translation_context = tr.CONTEXT

    model_id = ""          # SasView model name
    params = ()            # model property names, in display order
    multi_part = False

    segments: IntProperty(
        name="Vertices", default=64, min=3, max=4096,
        description="Number of vertices around the circumference")
    sweep: FloatProperty(
        name="Sweep", subtype='ANGLE', default=math.tau,
        min=math.radians(1.0), max=math.tau,
        description="Angle swept around the axis; less than 360° cuts the "
                    "model open to show the inner layers")
    unit_scale: FloatProperty(
        name="Unit Scale", default=1.0, min=1e-9, soft_max=100.0,
        precision=4,
        description="Blender units per input length unit (e.g. 0.1 to enter "
                    "SasView values in Å and get nm)")
    output: EnumProperty(
        name="Output",
        items=(('SEPARATE', "Separate Objects",
                "One object per layer, parented to an empty"),
               ('JOINED', "Single Mesh",
                "One mesh; layers are told apart by material slots")),
        default='SEPARATE')
    use_materials: BoolProperty(
        name="Materials", default=True,
        description="Assign a material per layer (Cyl_Core, Cyl_Shell1, ...)")
    shell_alpha: FloatProperty(
        name="Shell Alpha", default=1.0, min=0.0, max=1.0, subtype='FACTOR',
        description="Opacity of the materials of all parts except the core")

    # -- to be provided by subclasses -------------------------------------
    def model_parts(self):
        raise NotImplementedError

    def draw_params(self, layout):
        for name in self.params:
            layout.prop(self, name)

    # -- common ------------------------------------------------------------
    def model_params(self):
        out = {}
        for name in self.params + (("gap",) if self.multi_part else ()):
            value = getattr(self, name)
            out[name] = value
        out["unit_scale"] = self.unit_scale
        out["sweep_deg"] = math.degrees(self.sweep)
        return out

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False

        col = layout.column()
        col.label(text=f"SasView: {self.model_id}", icon='INFO', translate=False)
        self.draw_params(col)
        if self.multi_part:
            col.prop(self, "gap")

        col = layout.column()
        col.separator()
        col.prop(self, "segments")
        col.prop(self, "sweep")
        col.prop(self, "unit_scale")
        if self.multi_part:
            col.prop(self, "output")
        col.prop(self, "use_materials")
        if self.use_materials:
            col.prop(self, "shell_alpha")

        col = layout.column()
        col.separator()
        col.prop(self, "align")
        col.prop(self, "location")
        col.prop(self, "rotation")

    def execute(self, context):
        self.dropped = []
        try:
            parts = self.model_parts()
            datas = [geo.build_part_mesh(p, self.segments, self.sweep) for p in parts]
        except ValueError as exc:
            self.report({'ERROR'}, tr.rpt(str(exc)))
            return {'CANCELLED'}

        scale = self.unit_scale
        label = self.bl_label
        matrix = object_utils.add_object_align_init(context, self)
        collection = context.collection

        for ob in context.selected_objects:
            ob.select_set(False)

        def material_for(part):
            alpha = 1.0 if part.material == "Core" else self.shell_alpha
            return get_material(part.material, alpha)

        created = []
        if not self.multi_part or self.output == 'JOINED':
            keys = list(dict.fromkeys(p.material for p in parts))
            items = [(md, keys.index(p.material) if self.use_materials else 0)
                     for p, md in zip(parts, datas)]
            me = make_mesh(label, items, scale)
            if self.use_materials:
                for key in keys:
                    part = next(p for p in parts if p.material == key)
                    me.materials.append(material_for(part))
            root = bpy.data.objects.new(label, me)
            collection.objects.link(root)
            root.matrix_world = matrix
            created.append(root)
        else:
            root = bpy.data.objects.new(label, None)
            root.empty_display_type = 'PLAIN_AXES'
            extent = max((math.hypot(v[0], v[1]) for md in datas for v in md.verts),
                         default=1.0)
            root.empty_display_size = max(extent * scale, 1e-6)
            collection.objects.link(root)
            root.matrix_world = matrix
            created.append(root)
            for part, md in zip(parts, datas):
                me = make_mesh(f"{label}.{part.name}", [(md, 0)], scale)
                if self.use_materials:
                    me.materials.append(material_for(part))
                ob = bpy.data.objects.new(f"{label}.{part.name}", me)
                collection.objects.link(ob)
                ob.parent = root
                created.append(ob)

        root["cylinder_model"] = self.model_id
        root["cylinder_params"] = self.model_params()

        for ob in created:
            ob.select_set(True)
        context.view_layer.objects.active = root
        if self.dropped:
            items = tr.rpt(", ").join(tr.rpt(t).format(**v) for t, v in self.dropped)
            self.report({'INFO'}, tr.rpt("Gap: left out {}").format(items))
        return {'FINISHED'}


class GapMixin:
    gap: FloatProperty(
        name="Gap", default=0.0, min=0.0, soft_max=10.0, precision=3,
        description="Display only: pull neighbouring layers apart by this "
                    "distance at every interface (each side moves by gap/2); "
                    "the outer surface keeps the SasView dimensions. Layers "
                    "thinner than the gap are left out")


# Names that Blender translates differently from what is meant here
# ("Thickness" becomes 幅, width, in Japanese) use the add-on's own context.
_OWN_CONTEXT = {"Thickness"}


def _length(name, default, desc, minimum=1e-6):
    ctx = tr.CONTEXT if name in _OWN_CONTEXT else "*"
    return FloatProperty(name=name, default=default, min=minimum,
                         soft_max=1000.0, precision=3, description=desc,
                         translation_context=ctx)


def _axis_ratio():
    return FloatProperty(
        name="Axis Ratio", default=1.0, min=1e-3, soft_max=10.0, precision=3,
        description="Ratio of the major (y) to the minor (x) semi-axis of the "
                    "core cross-section; shells add the same thickness to both axes")


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class MESH_OT_cylmod_cylinder(CylinderAddBase, bpy.types.Operator):
    """Add a solid cylinder (SasView: cylinder)"""
    bl_idname = "mesh.cylmod_cylinder"
    bl_label = "Cylinder"
    model_id = "cylinder"
    params = ("radius", "length")

    radius: _length("Radius", 1.0, "Cylinder radius")
    length: _length("Length", 4.0, "Cylinder length")

    def model_parts(self):
        return geo.cylinder(self.radius, self.length)


class MESH_OT_cylmod_elliptical_cylinder(CylinderAddBase, bpy.types.Operator):
    """Add an elliptical cylinder (SasView: elliptical_cylinder)"""
    bl_idname = "mesh.cylmod_elliptical_cylinder"
    bl_label = "EllipticalCylinder"
    model_id = "elliptical_cylinder"
    params = ("radius_minor", "axis_ratio", "length")

    radius_minor: _length("Radius Minor", 1.0, "Minor semi-axis (x)")
    axis_ratio: FloatProperty(
        name="Axis Ratio", default=1.5, min=1e-3, soft_max=10.0, precision=3,
        description="Major semi-axis (y) / minor semi-axis")
    length: _length("Length", 4.0, "Cylinder length")

    def model_parts(self):
        return geo.elliptical_cylinder(self.radius_minor, self.axis_ratio, self.length)


class MESH_OT_cylmod_hollow_cylinder(CylinderAddBase, bpy.types.Operator):
    """Add a hollow cylinder with open ends (SasView: hollow_cylinder)"""
    bl_idname = "mesh.cylmod_hollow_cylinder"
    bl_label = "HollowCylinder"
    model_id = "hollow_cylinder"
    params = ("radius", "thickness", "length", "axis_ratio")

    radius: _length("Radius", 0.8, "Core (inner) radius")
    thickness: _length("Thickness", 0.2, "Wall thickness")
    length: _length("Length", 4.0, "Cylinder length")
    axis_ratio: _axis_ratio()

    def model_parts(self):
        return geo.hollow_cylinder(self.radius, self.thickness, self.length,
                                   self.axis_ratio)


class MESH_OT_cylmod_core_shell_cylinder(GapMixin, CylinderAddBase, bpy.types.Operator):
    """Add a core-shell cylinder whose shell also covers the ends (SasView: core_shell_cylinder)"""
    bl_idname = "mesh.cylmod_core_shell_cylinder"
    bl_label = "CoreShellCylinder"
    model_id = "core_shell_cylinder"
    params = ("radius", "thickness", "length", "axis_ratio")
    multi_part = True

    radius: _length("Radius", 0.8, "Core radius")
    thickness: _length("Thickness", 0.2,
                       "Shell thickness, on the side and on both ends")
    length: _length("Length", 4.0,
                    "Core length (total length = length + 2 × thickness)")
    axis_ratio: _axis_ratio()

    def model_parts(self):
        return geo.core_shell_cylinder(self.radius, self.thickness, self.length,
                                       self.axis_ratio, self.gap, self.dropped)


class MESH_OT_cylmod_core_shell_bicelle(GapMixin, CylinderAddBase, bpy.types.Operator):
    """Add a bicelle: core, face layers and a rim (SasView: core_shell_bicelle)"""
    bl_idname = "mesh.cylmod_core_shell_bicelle"
    bl_label = "CoreShellBicelle"
    model_id = "core_shell_bicelle"
    params = ("radius", "thick_rim", "thick_face", "length", "axis_ratio")
    multi_part = True

    radius: _length("Radius", 1.5, "Core radius")
    thick_rim: _length("Thick Rim", 0.3, "Rim thickness (0: no rim)", 0.0)
    thick_face: _length("Thick Face", 0.0, "Face thickness on each end (0: no faces)", 0.0)
    length: _length("Length", 1.0,
                    "Core length (total length = length + 2 × thick_face)")
    axis_ratio: _axis_ratio()

    def model_parts(self):
        return geo.core_shell_bicelle(self.radius, self.thick_rim, self.thick_face,
                                      self.length, self.axis_ratio, self.gap,
                                      self.dropped)


class CYLMOD_PG_shell(bpy.types.PropertyGroup):
    """Thicknesses of one shell of MultiCoreShellCylinder."""
    thickness: _length("Thickness", 0.2, "Radial thickness of this shell")
    face_thickness: _length(
        "Face Thickness", 0.0,
        "Thickness of this shell on each end (0: open ends)", 0.0)


class MESH_OT_cylmod_multi_core_shell_cylinder(GapMixin, CylinderAddBase,
                                               bpy.types.Operator):
    """Add a cylinder with several concentric shells"""
    bl_idname = "mesh.cylmod_multi_core_shell_cylinder"
    bl_label = "MultiCoreShellCylinder"
    model_id = "multi_core_shell_cylinder"
    params = ("radius", "length", "axis_ratio", "hollow_core", "shell_mode",
              "n_shells")
    multi_part = True

    radius: _length("Radius", 0.5, "Core radius")
    length: _length("Length", 4.0, "Core length")
    axis_ratio: _axis_ratio()
    hollow_core: BoolProperty(
        name="Hollow Core", default=False,
        description="The core is solvent: do not create it")
    n_shells: IntProperty(
        name="Number of Shells", default=3, min=1, max=256, soft_max=32,
        description="Number of shells around the core")
    shell_mode: EnumProperty(
        name="Thickness", translation_context=tr.CONTEXT,
        items=(('UNIFORM', "Uniform", "All shells have the same thicknesses"),
               ('PER_SHELL', "Per Shell", "Set the thicknesses of each shell")),
        default='UNIFORM')
    thickness: _length("Thickness", 0.2, "Radial thickness of every shell")
    face_thickness: _length(
        "Face Thickness", 0.0,
        "Thickness of every shell on the ends (0: open-ended tubes)", 0.0)
    shells: CollectionProperty(
        type=CYLMOD_PG_shell, name="Shells",
        description="Thicknesses of each shell, from the inside out; one "
                    "entry per shell")

    def sync_shells(self):
        """Make ``shells`` hold at least ``n_shells`` entries.

        Called from a script with only ``shells``, the number of shells is
        taken from it.  New entries copy the last shell (or the uniform
        values).  In Uniform mode the entries mirror the uniform values, so
        that switching to Per Shell starts from them.  Entries beyond
        ``n_shells`` are kept, so lowering and raising the number restores
        their values.
        """
        props = self.properties
        if (props.is_property_set("shells") and not props.is_property_set("n_shells")
                and len(self.shells) > 0):
            self.n_shells = len(self.shells)
        while len(self.shells) < self.n_shells:
            last = self.shells[-1] if len(self.shells) else None
            item = self.shells.add()
            item.name = f"shell{len(self.shells)}"
            item.thickness = last.thickness if last else self.thickness
            item.face_thickness = last.face_thickness if last else self.face_thickness
        if self.shell_mode == 'UNIFORM':
            for item in self.shells[:self.n_shells]:
                item.thickness = self.thickness
                item.face_thickness = self.face_thickness

    def shell_lists(self):
        used = self.shells[:self.n_shells]
        return ([s.thickness for s in used], [s.face_thickness for s in used])

    def draw_params(self, layout):
        for name in ("radius", "length", "axis_ratio", "hollow_core",
                     "n_shells", "shell_mode"):
            layout.prop(self, name)
        if self.shell_mode == 'UNIFORM':
            layout.prop(self, "thickness")
            layout.prop(self, "face_thickness")
            return

        box = layout.box()
        box.use_property_split = False
        head = box.row()
        split = head.split(factor=0.22)
        split.label(text=tr.iface("Shell"), translate=False)
        cols = split.row(align=True)
        cols.label(text=tr.iface("Thickness"), translate=False)
        cols.label(text=tr.iface("Face Thickness"), translate=False)
        outer = self.radius
        for i, item in enumerate(self.shells[:self.n_shells], 1):
            outer += item.thickness
            row = box.row()
            split = row.split(factor=0.22)
            split.label(text=f"{i}", translate=False)
            cols = split.row(align=True)
            cols.prop(item, "thickness", text="")
            cols.prop(item, "face_thickness", text="")
        box.label(text=tr.iface("Outer radius: {}").format(f"{outer:.4g}"),
                  translate=False)

    def model_params(self):
        out = super().model_params()
        radial, face = self.shell_lists()
        out["shell_thicknesses"] = radial
        out["shell_face_thicknesses"] = face
        return out

    def model_parts(self):
        self.sync_shells()
        radial, face = self.shell_lists()
        return geo.multi_core_shell_cylinder(
            self.radius, radial, face, self.length, self.axis_ratio,
            self.hollow_core, self.gap, self.dropped)


class MESH_OT_cylmod_capped_cylinder(CylinderAddBase, bpy.types.Operator):
    """Add a cylinder with spherical end caps (SasView: capped_cylinder)"""
    bl_idname = "mesh.cylmod_capped_cylinder"
    bl_label = "CappedCylinder"
    model_id = "capped_cylinder"
    params = ("radius", "radius_cap", "length")

    radius: _length("Radius", 0.8, "Cylinder radius")
    radius_cap: _length("Radius Cap", 1.0,
                        "Radius of the spherical caps (>= radius; "
                        "equal to radius gives a spherocylinder)")
    length: _length("Length", 3.0, "Length of the cylindrical part", 0.0)

    def model_parts(self):
        return geo.capped_cylinder(self.radius, self.radius_cap, self.length,
                                   self.segments)


class MESH_OT_cylmod_stacked_disks(GapMixin, CylinderAddBase, bpy.types.Operator):
    """Add a stack of core/layer disks (SasView: stacked_disks)"""
    bl_idname = "mesh.cylmod_stacked_disks"
    bl_label = "StackedDisks"
    model_id = "stacked_disks"
    params = ("thick_core", "thick_layer", "radius", "n_stacking")
    multi_part = True

    thick_core: _length("Thick Core", 0.2, "Core thickness of each disk")
    thick_layer: _length("Thick Layer", 0.1,
                         "Layer thickness on each face of a disk", 0.0)
    radius: _length("Radius", 1.5, "Disk radius")
    n_stacking: IntProperty(name="N Stacking", default=5, min=1, max=1000,
                            description="Number of disks in the stack")

    def model_parts(self):
        return geo.stacked_disks(self.thick_core, self.thick_layer, self.radius,
                                 self.n_stacking, self.gap, self.dropped)


OPERATORS = (
    MESH_OT_cylmod_cylinder,
    MESH_OT_cylmod_elliptical_cylinder,
    MESH_OT_cylmod_hollow_cylinder,
    MESH_OT_cylmod_core_shell_cylinder,
    MESH_OT_cylmod_core_shell_bicelle,
    MESH_OT_cylmod_multi_core_shell_cylinder,
    MESH_OT_cylmod_capped_cylinder,
    MESH_OT_cylmod_stacked_disks,
)


class VIEW3D_MT_cylinder_models_add(bpy.types.Menu):
    bl_idname = "VIEW3D_MT_cylinder_models_add"
    bl_label = "Cylinder Models"
    bl_translation_context = tr.CONTEXT

    def draw(self, context):
        layout = self.layout
        layout.operator_context = 'INVOKE_REGION_WIN'
        for i, op in enumerate(OPERATORS):
            if i in (3, 6):
                layout.separator()
            layout.operator(op.bl_idname)


def menu_func(self, context):
    self.layout.separator()
    self.layout.menu(VIEW3D_MT_cylinder_models_add.bl_idname, icon='MESH_CYLINDER')


CLASSES = (CYLMOD_PG_shell,) + OPERATORS + (VIEW3D_MT_cylinder_models_add,)
