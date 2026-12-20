"""Run with:
blender --background --factory-startup --python tests/test_in_blender.py
Exits with status 1 if any check fails.
"""

import math
import os
import sys
import traceback

import bmesh
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import cylinder_models  # noqa: E402

cylinder_models.register()

PI = math.pi
SEG = 256
FAILURES = []
CHECKS = 0


def check(cond, msg):
    global CHECKS
    CHECKS += 1
    if not cond:
        FAILURES.append(msg)
        print("FAIL:", msg)


def close(a, b, rel=5e-3, what=""):
    ok = abs(a - b) <= rel * max(abs(b), 1e-12)
    check(ok, f"{what}: got {a:.6g}, expected {b:.6g}")


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)


def add(op, **kw):
    clear()
    kw.setdefault("segments", SEG)
    result = getattr(bpy.ops.mesh, op)(**kw)
    check(result == {'FINISHED'}, f"{op} returned {result}")
    root = bpy.context.view_layer.objects.active
    parts = {}
    if root.type == 'MESH':
        parts[root.name] = root
    for ch in root.children:
        parts[ch.name.split(".", 1)[1]] = ch
    return root, parts


def mesh_stats(ob, tag):
    """Closed manifold, consistent winding, outward normals; returns volume."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    manifold = all(len(e.link_faces) == 2 for e in bm.edges)
    check(manifold, f"{tag}: not a closed manifold")
    consistent = all(
        e.link_loops[0].vert != e.link_loops[1].vert
        for e in bm.edges if len(e.link_loops) == 2)
    check(consistent, f"{tag}: inconsistent face winding")
    vol = bm.calc_volume(signed=True)
    check(vol > 0, f"{tag}: signed volume {vol} is not positive (normals inward?)")
    bm.free()
    return vol


def cyl(r, h_full, b=None):
    return PI * r * (r if b is None else b) * h_full


def bbox(objs):
    pts = [ob.matrix_world @ v.co for ob in objs for v in ob.data.vertices]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return [h - l for l, h in zip(lo, hi)]


def test_cylinder():
    _, p = add("cylmod_cylinder", radius=1.2, length=3.0)
    close(mesh_stats(p["Cylinder"], "cylinder"), cyl(1.2, 3.0), what="cylinder volume")


def test_elliptical():
    _, p = add("cylmod_elliptical_cylinder", radius_minor=1.0, axis_ratio=2.0, length=3.0)
    ob = p["EllipticalCylinder"]
    close(mesh_stats(ob, "elliptical"), cyl(1.0, 3.0, 2.0), what="elliptical volume")
    d = bbox([ob])
    close(d[0], 2.0, 1e-6, "elliptical x extent")
    close(d[1], 4.0, 1e-6, "elliptical y extent")


def test_hollow():
    r, t, L = 0.8, 0.3, 4.0
    _, p = add("cylmod_hollow_cylinder", radius=r, thickness=t, length=L)
    close(mesh_stats(p["HollowCylinder"], "hollow"),
          PI * ((r + t) ** 2 - r ** 2) * L, what="hollow volume")


def test_core_shell():
    r, t, L = 0.8, 0.2, 4.0
    root, p = add("cylmod_core_shell_cylinder", radius=r, thickness=t, length=L)
    check(root.type == 'EMPTY', "core_shell root should be an empty")
    check(set(p) == {"core", "shell"}, f"core_shell parts {set(p)}")
    close(mesh_stats(p["core"], "cs core"), cyl(r, L), what="cs core volume")
    close(mesh_stats(p["shell"], "cs shell"),
          cyl(r + t, L + 2 * t) - cyl(r, L), what="cs shell volume")
    close(bbox(p.values())[2], L + 2 * t, 1e-6, "cs total length")
    check(root["cylinder_model"] == "core_shell_cylinder", "custom property model")
    check(abs(root["cylinder_params"]["thickness"] - t) < 1e-6, "custom property params")


def test_core_shell_elliptical():
    r, t, L, x = 0.8, 0.2, 4.0, 1.5
    _, p = add("cylmod_core_shell_cylinder", radius=r, thickness=t, length=L, axis_ratio=x)
    close(mesh_stats(p["shell"], "cs ell shell"),
          cyl(r + t, L + 2 * t, r * x + t) - cyl(r, L, r * x), what="cs ell shell volume")


def test_bicelle():
    r, tr, tf, L = 1.5, 0.3, 0.2, 1.0
    _, p = add("cylmod_core_shell_bicelle", radius=r, thick_rim=tr, thick_face=tf, length=L)
    check(set(p) == {"core", "face", "rim"}, f"bicelle parts {set(p)}")
    close(mesh_stats(p["core"], "bic core"), cyl(r, L), what="bicelle core")
    close(mesh_stats(p["face"], "bic face"), 2 * cyl(r, tf), what="bicelle face")
    close(mesh_stats(p["rim"], "bic rim"),
          cyl(r + tr, L + 2 * tf) - cyl(r, L + 2 * tf), what="bicelle rim")


def test_multi_uniform():
    r, t, f, L, n = 0.5, 0.2, 0.1, 4.0, 3
    _, p = add("cylmod_multi_core_shell_cylinder", radius=r, length=L,
               shell_mode='UNIFORM', n_shells=n, thickness=t, face_thickness=f)
    check(set(p) == {"core", "shell1", "shell2", "shell3"}, f"multi parts {set(p)}")
    close(mesh_stats(p["core"], "multi core"), cyl(r, L), what="multi core")
    for k in range(1, n + 1):
        ro, ri = r + k * t, r + (k - 1) * t
        Lo, Li = L + 2 * k * f, L + 2 * (k - 1) * f
        close(mesh_stats(p[f"shell{k}"], f"multi shell{k}"),
              cyl(ro, Lo) - cyl(ri, Li), what=f"multi shell{k}")


def test_multi_custom_open_hollow():
    r, L = 0.5, 4.0
    ts = [0.2, 0.3, 0.1]
    _, p = add("cylmod_multi_core_shell_cylinder", radius=r, length=L,
               shell_mode='PER_SHELL', hollow_core=True,
               shells=[{"name": "", "thickness": t, "face_thickness": 0.0} for t in ts])
    check(set(p) == {"shell1", "shell2", "shell3"}, f"hollow multi parts {set(p)}")
    ri = r
    for k, t in enumerate(ts, 1):
        close(mesh_stats(p[f"shell{k}"], f"open shell{k}"),
              cyl(ri + t, L) - cyl(ri, L), what=f"open shell{k}")
        ri += t


def test_multi_per_shell_count():
    shells = [{"name": "a", "thickness": 0.2, "face_thickness": 0.1},
              {"name": "b", "thickness": 0.4, "face_thickness": 0.3}]
    # Number of shells taken from the list when n_shells is not given.
    _, p = add("cylmod_multi_core_shell_cylinder", radius=0.5, length=2.0,
               shell_mode='PER_SHELL', shells=shells)
    check(set(p) == {"core", "shell1", "shell2"}, f"n from list: {set(p)}")
    close(bbox(p.values())[2], 2.0 + 2 * 0.4, 1e-6, "per-shell total length")
    close(bbox(p.values())[0], 2 * (0.5 + 0.6), 1e-6, "per-shell total width")
    # More shells than entries: new shells copy the last entry.
    _, p = add("cylmod_multi_core_shell_cylinder", radius=0.5, length=2.0,
               shell_mode='PER_SHELL', shells=shells, n_shells=4)
    check(len(p) == 5, f"extended to 4 shells: {set(p)}")
    close(bbox(p.values())[0], 2 * (0.5 + 0.2 + 3 * 0.4), 1e-6, "extended width")
    # Fewer shells than entries: only the first ones are used.
    _, p = add("cylmod_multi_core_shell_cylinder", radius=0.5, length=2.0,
               shell_mode='PER_SHELL', shells=shells, n_shells=1)
    check(set(p) == {"core", "shell1"}, f"truncated to 1 shell: {set(p)}")
    root = bpy.context.view_layer.objects.active
    check(len(root["cylinder_params"]["shell_thicknesses"]) == 1,
          "params record only the shells in use")
    close(root["cylinder_params"]["shell_thicknesses"][0], 0.2, 1e-6, "recorded thickness")
    # Uniform mode ignores the per-shell values.
    _, p = add("cylmod_multi_core_shell_cylinder", radius=0.5, length=2.0,
               shell_mode='UNIFORM', shells=shells, n_shells=2,
               thickness=0.1, face_thickness=0.0)
    close(bbox(p.values())[0], 2 * 0.7, 1e-6, "uniform overrides shells")
    close(bbox(p.values())[2], 2.0, 1e-6, "uniform open ends")


def test_capped():
    r, R, L = 0.8, 1.0, 3.0
    _, p = add("cylmod_capped_cylinder", radius=r, radius_cap=R, length=L)
    h = math.sqrt(R * R - r * r)
    H = R - h
    cap = PI * H * H * (3 * R - H) / 3
    close(mesh_stats(p["CappedCylinder"], "capped"), cyl(r, L) + 2 * cap, 1e-2,
          "capped volume")
    _, p = add("cylmod_capped_cylinder", radius=1.0, radius_cap=1.0, length=0.0)
    close(mesh_stats(p["CappedCylinder"], "sphere"), 4 / 3 * PI, 1e-2, "sphere volume")


def test_stacked():
    tc, tl, r, n = 0.2, 0.1, 1.5, 4
    _, p = add("cylmod_stacked_disks", thick_core=tc, thick_layer=tl, radius=r, n_stacking=n)
    close(mesh_stats(p["core"], "stack core"), n * cyl(r, tc), what="stack core")
    close(mesh_stats(p["layer"], "stack layer"), 2 * n * cyl(r, tl), what="stack layer")
    close(bbox(p.values())[2], n * (tc + 2 * tl), 1e-6, "stack height")


def test_sweep():
    r, t, f, L, n = 0.5, 0.2, 0.2, 4.0, 3
    kw = dict(radius=r, length=L, n_shells=n, thickness=t, face_thickness=f)
    _, full = add("cylmod_multi_core_shell_cylinder", **kw)
    vols = {k: mesh_stats(ob, "full " + k) for k, ob in full.items()}
    _, cut = add("cylmod_multi_core_shell_cylinder", sweep=math.radians(270), **kw)
    for k, ob in cut.items():
        close(mesh_stats(ob, "cut " + k), 0.75 * vols[k], 1e-4, f"sweep 270 {k}")
    _, cut = add("cylmod_core_shell_bicelle", sweep=math.radians(90), gap=0.05, thick_face=0.3)
    for k, ob in cut.items():
        mesh_stats(ob, "bicelle cut " + k)
    _, cut = add("cylmod_capped_cylinder", sweep=math.radians(200))
    mesh_stats(cut["CappedCylinder"], "capped cut")


def test_joined():
    root, _ = add("cylmod_core_shell_bicelle", output='JOINED', thick_face=0.3)
    check(root.type == 'MESH', "joined root should be a mesh")
    check(len(root.children) == 0, "joined should have no children")
    check(len(root.material_slots) == 3, f"joined slots {len(root.material_slots)}")
    check(len({p.material_index for p in root.data.polygons}) == 3, "joined material indices")
    check(len(bpy.context.selected_objects) == 1, "joined selection")


def test_unit_scale():
    _, p1 = add("cylmod_core_shell_cylinder")
    v1 = sum(mesh_stats(ob, "us1") for ob in p1.values())
    _, p2 = add("cylmod_core_shell_cylinder", unit_scale=0.1)
    v2 = sum(mesh_stats(ob, "us2") for ob in p2.values())
    close(v2, v1 * 1e-3, 1e-6, "unit scale volume")


def test_materials():
    add("cylmod_multi_core_shell_cylinder", shell_alpha=0.3)
    m = bpy.data.materials.get("Cyl_Shell2")
    check(m is not None, "material Cyl_Shell2 exists")
    check(abs(m.diffuse_color[3] - 0.3) < 1e-6, "shell alpha in viewport colour")
    check(m.surface_render_method == 'BLENDED', "blended render method")
    core = bpy.data.materials.get("Cyl_Core")
    check(abs(core.diffuse_color[3] - 1.0) < 1e-6, "core stays opaque")
    root, p = add("cylmod_core_shell_cylinder", use_materials=False)
    check(all(len(ob.material_slots) == 0 for ob in p.values()), "no materials")


def test_errors():
    def fails(op, **kw):
        clear()
        try:
            res = getattr(bpy.ops.mesh, op)(**kw)
        except RuntimeError:
            return True
        return res == {'CANCELLED'}

    check(fails("cylmod_stacked_disks", thick_core=0.1, thick_layer=0.1,
                n_stacking=1, gap=1.0),
          "gap that removes everything should fail")
    check(fails("cylmod_capped_cylinder", radius=1.0, radius_cap=0.5),
          "radius_cap < radius should fail")
    check(len(bpy.data.objects) == 0, "failed operators leave nothing behind")


def test_gap_core_shell():
    r, t, L, g = 0.8, 0.2, 4.0, 0.06
    _, p0 = add("cylmod_core_shell_cylinder", radius=r, thickness=t, length=L)
    b0 = bbox(p0.values())
    _, p = add("cylmod_core_shell_cylinder", radius=r, thickness=t, length=L, gap=g)
    close(mesh_stats(p["core"], "gap core"), cyl(r - g / 2, L - g), what="gap core")
    close(mesh_stats(p["shell"], "gap shell"),
          cyl(r + t, L + 2 * t) - cyl(r + g / 2, L + g), what="gap shell")
    for a, b in zip(bbox(p.values()), b0):
        close(a, b, 1e-6, "gap keeps outer bbox")
    core_r = max(math.hypot(v.co.x, v.co.y) for v in p["core"].data.vertices)
    inner = [math.hypot(v.co.x, v.co.y) for v in p["shell"].data.vertices
             if math.hypot(v.co.x, v.co.y) > 1e-6]
    close(min(inner) - core_r, g, 1e-4, "radial gap distance")


def test_gap_multi():
    r, t, L, n, g = 0.5, 0.2, 4.0, 3, 0.04
    _, p = add("cylmod_multi_core_shell_cylinder", radius=r, length=L, n_shells=n,
               thickness=t, face_thickness=t, gap=g)
    a = [r + k * t for k in range(n + 1)]
    h = [L / 2 + k * t for k in range(n + 1)]
    close(mesh_stats(p["core"], "gm core"), cyl(a[0] - g / 2, 2 * (h[0] - g / 2)),
          what="gap multi core")
    for k in range(1, n + 1):
        sh = g / 2 if k < n else 0.0
        vo = cyl(a[k] - sh, 2 * (h[k] - sh))
        vi = cyl(a[k - 1] + g / 2, 2 * (h[k - 1] + g / 2))
        close(mesh_stats(p[f"shell{k}"], f"gm shell{k}"), vo - vi, what=f"gap multi shell{k}")


def test_gap_bicelle():
    r, tr, tf, L, g = 1.5, 0.3, 0.2, 1.0, 0.05
    _, p = add("cylmod_core_shell_bicelle", radius=r, thick_rim=tr, thick_face=tf,
               length=L, gap=g)
    close(mesh_stats(p["core"], "gb core"), cyl(r - g / 2, L - g), what="gap bicelle core")
    close(mesh_stats(p["face"], "gb face"), 2 * cyl(r - g / 2, tf - g / 2),
          what="gap bicelle face")
    close(mesh_stats(p["rim"], "gb rim"),
          cyl(r + tr, L + 2 * tf) - cyl(r + g / 2, L + 2 * tf), what="gap bicelle rim")


def test_gap_stacked():
    tc, tl, r, n, g = 0.2, 0.1, 1.5, 4, 0.02
    _, p = add("cylmod_stacked_disks", thick_core=tc, thick_layer=tl, radius=r,
               n_stacking=n, gap=g)
    close(mesh_stats(p["core"], "gs core"), n * cyl(r, tc - g), what="gap stack core")
    close(mesh_stats(p["layer"], "gs layer"), cyl(r, 2 * n * tl - (2 * n - 1) * g),
          what="gap stack layer")
    close(bbox(p.values())[2], n * (tc + 2 * tl), 1e-6, "gap stack height")


def test_gap_drops_thin_parts():
    # Shell thinner than the gap: only the core is left.
    _, p = add("cylmod_core_shell_cylinder", thickness=0.1, gap=0.3)
    check(set(p) == {"core"}, f"thin shell dropped: {set(p)}")
    mesh_stats(p["core"], "drop cs core")
    # Bicelle faces thinner than gap/2: core and rim are kept.
    _, p = add("cylmod_core_shell_bicelle", thick_face=0.02, gap=0.05)
    check(set(p) == {"core", "rim"}, f"thin faces dropped: {set(p)}")
    for k, ob in p.items():
        mesh_stats(ob, "drop bicelle " + k)
    # Shell faces too thin: the side walls stay as open tubes.
    r, t, f, L, g = 0.5, 0.3, 0.02, 4.0, 0.05
    _, p = add("cylmod_multi_core_shell_cylinder", radius=r, length=L, n_shells=2,
               thickness=t, face_thickness=f, gap=g)
    check(set(p) == {"core", "shell1", "shell2"}, f"face-less shells kept: {set(p)}")
    for k, ob in p.items():
        mesh_stats(ob, "drop multi " + k)
    zmax = max(v.co.z for v in p["shell2"].data.vertices)
    close(zmax, L / 2 + 2 * f, 1e-4, "outer shell keeps its height")
    # Only the middle shell is too thin.
    _, p = add("cylmod_multi_core_shell_cylinder", shell_mode='PER_SHELL', gap=0.05,
               shells=[{"name": "", "thickness": t, "face_thickness": 0.0} for t in (0.2, 0.04, 0.2)])
    check(set(p) == {"core", "shell1", "shell3"}, f"middle shell dropped: {set(p)}")
    # Stacked disks with layers thinner than the gap.
    _, p = add("cylmod_stacked_disks", thick_core=0.2, thick_layer=0.02, gap=0.05,
               n_stacking=3)
    check(set(p) == {"core"}, f"thin layers dropped: {set(p)}")
    close(mesh_stats(p["core"], "drop stack core"), 3 * cyl(1.5, 0.2 - 0.05), what="drop stack core")


def test_face_defaults_zero():
    _, p = add("cylmod_multi_core_shell_cylinder", radius=0.5, length=4.0)
    close(bbox(p.values())[2], 4.0, 1e-6, "multi default: open ends")
    _, p = add("cylmod_multi_core_shell_cylinder", shell_mode='PER_SHELL',
               radius=0.5, length=4.0)
    close(bbox(p.values())[2], 4.0, 1e-6, "multi per-shell default: open ends")
    _, p = add("cylmod_core_shell_bicelle")
    check(set(p) == {"core", "rim"}, f"bicelle default has no faces: {set(p)}")


def test_location_rotation():
    root, p = add("cylmod_core_shell_cylinder", location=(1, 2, 3),
                  rotation=(math.radians(90), 0, 0))
    close(root.matrix_world.translation.z, 3.0, 1e-6, "root location")
    bb = bbox(p.values())
    close(bb[1], 4.4, 1e-6, "rotated: length along y")


def test_japanese_ui():
    """Every UI string of every model has a Japanese translation (ours or
    Blender's), and the reports are translated too."""
    from bpy.app.translations import pgettext_iface, pgettext_tip
    from cylinder_models import operators as ops, translations as trm
    view = bpy.context.preferences.view
    old = (view.language, view.use_translate_interface, view.use_translate_tooltips,
           view.use_translate_reports)
    view.language = 'ja_JP'
    view.use_translate_interface = True
    view.use_translate_tooltips = True
    view.use_translate_reports = True
    try:
        missing = []

        def need(text, tip=False, ctx="*"):
            if not text:
                return
            out = pgettext_tip(text, ctx) if tip else pgettext_iface(text, ctx)
            if out == text:
                missing.append(text)

        need(ops.VIEW3D_MT_cylinder_models_add.bl_label, ctx=trm.CONTEXT)
        for cls in ops.OPERATORS:
            need(cls.bl_label, ctx=trm.CONTEXT)
            rna = getattr(bpy.ops.mesh, cls.bl_idname.split(".")[1]).get_rna_type()
            need(rna.description, tip=True, ctx=trm.CONTEXT)
            props = list(rna.properties)
            if cls is ops.MESH_OT_cylmod_multi_core_shell_cylinder:
                props += list(ops.CYLMOD_PG_shell.bl_rna.properties)
            for prop in props:
                if prop.identifier in ("rna_type", "name"):
                    continue
                need(prop.name, ctx=prop.translation_context or "*")
                need(prop.description, tip=True)
                if prop.type == 'ENUM':
                    for item in prop.enum_items:
                        need(item.name)
                        need(item.description, tip=True)
        check(not missing, f"untranslated UI strings: {sorted(set(missing))}")

        for msg in ("gap is too large: nothing would be left", "radius_cap must be >= radius",
                    "Gap: left out {}", "core", "shell{n}", "faces of shell{n}", "face",
                    "rim", "{n} core disk(s)", "{n} layer disk(s)", "Outer radius: {}"):
            check(trm.rpt(msg) != msg and trm.iface(msg) != msg, f"untranslated message: {msg}")
        check(trm.rpt("faces of shell{n}").format(n=2) == "シェル2の端面", "formatted report")
        thick = ops.CYLMOD_PG_shell.bl_rna.properties["thickness"]
        check(pgettext_iface(thick.name, thick.translation_context) == trm.iface("Thickness"),
              "Thickness property matches the per-shell header")
        # Operators still run with the Japanese UI.
        _, p = add("cylmod_core_shell_cylinder", thickness=0.1, gap=0.3)
        check(set(p) == {"core"}, "operator under Japanese UI")
    finally:
        (view.language, view.use_translate_interface, view.use_translate_tooltips,
         view.use_translate_reports) = old


TESTS = [v for k, v in sorted(globals().items()) if k.startswith("test_")]

for t in TESTS:
    try:
        t()
        print("ok  ", t.__name__)
    except Exception:
        traceback.print_exc()
        FAILURES.append(f"{t.__name__} raised")

cylinder_models.unregister()
print(f"\n{CHECKS} checks, {len(FAILURES)} failures")
sys.stdout.flush()
os._exit(1 if FAILURES else 0)
