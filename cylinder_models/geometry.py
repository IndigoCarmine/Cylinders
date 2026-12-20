# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure-Python geometry for SasView-style cylinder models (no bpy dependency).

Every part is a solid of revolution: a closed profile polygon in the meridian
half-plane, given as points ``(a, b, z)``, is swept around the z axis.  ``a``
and ``b`` are the semi-axes along x and y of the cross-section ellipse that the
point lies on (``a == b`` for circular cross-sections, ``a == b == 0`` on the
axis).  A profile point becomes the ring ``(a cos t, b sin t, z)``.

Dimensions follow the SasView / sasmodels definitions.  ``gap`` is a
visualisation-only option: at every interface where two parts touch, both
parts are pulled back by ``gap / 2`` so that neighbouring surfaces are ``gap``
apart, while the outermost surface keeps its SasView dimensions.  A part (or the
end face of a shell) that the gap would squeeze to nothing is left out; its name
is appended to the optional ``dropped`` list as ``(template, values)``.
"""

import math

TAU = 2.0 * math.pi
EPS = 1e-9
SHARP_ANGLE = math.radians(30.0)


class Part:
    """One solid part of a model (core, a shell, ...)."""

    def __init__(self, name, material, profiles):
        self.name = name            # object-name suffix, e.g. "core", "shell1"
        self.material = material    # material key, e.g. "Core", "Shell1"
        self.profiles = profiles    # list of closed profile polygons


class MeshData:
    """Vertices, faces and sharp edges of one part."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.sharp = set()

    def add_sharp(self, i, j):
        if i != j:
            self.sharp.add((i, j) if i < j else (j, i))


# ---------------------------------------------------------------------------
# Profiles
# ---------------------------------------------------------------------------

def rect(a, b, z0, z1):
    """Solid cylinder (elliptical if a != b) between heights z0 < z1."""
    return [(0.0, 0.0, z0), (a, b, z0), (a, b, z1), (0.0, 0.0, z1)]


def annulus(ai, bi, ao, bo, z0, z1):
    """Tube with open ends: inner (ai, bi), outer (ao, bo), heights z0..z1."""
    return [(ai, bi, z0), (ao, bo, z0), (ao, bo, z1), (ai, bi, z1)]


def capped_shell(ai, bi, hi, ao, bo, ho):
    """Shell that also covers both ends: outer solid (ao, bo, +-ho) minus
    inner cavity (ai, bi, +-hi).  The cut through the meridian is C-shaped."""
    return [
        (0.0, 0.0, -ho), (ao, bo, -ho), (ao, bo, ho), (0.0, 0.0, ho),
        (0.0, 0.0, hi), (ai, bi, hi), (ai, bi, -hi), (0.0, 0.0, -hi),
    ]


def _close(p, q):
    return all(abs(x - y) < EPS for x, y in zip(p, q))


def _dedupe(profile):
    out = []
    for p in profile:
        p = tuple(float(c) for c in p)
        if out and _close(out[-1], p):
            continue
        out.append(p)
    while len(out) > 1 and _close(out[0], out[-1]):
        out.pop()
    return out


def _signed_area(profile):
    s = 0.0
    n = len(profile)
    for i in range(n):
        a1, _, z1 = profile[i]
        a2, _, z2 = profile[(i + 1) % n]
        s += a1 * z2 - a2 * z1
    return 0.5 * s


def _is_corner(prev, cur, nxt):
    d1 = (cur[0] - prev[0], cur[2] - prev[2])
    d2 = (nxt[0] - cur[0], nxt[2] - cur[2])
    l1 = math.hypot(*d1)
    l2 = math.hypot(*d2)
    if l1 < EPS or l2 < EPS:
        return True
    c = (d1[0] * d2[0] + d1[1] * d2[1]) / (l1 * l2)
    return math.acos(max(-1.0, min(1.0, c))) > SHARP_ANGLE


# ---------------------------------------------------------------------------
# Revolution
# ---------------------------------------------------------------------------

def revolve(profile, segments, sweep, mesh=None):
    """Sweep a closed profile around z and append the solid to ``mesh``.

    ``sweep`` < 2*pi gives a cut-away solid whose two cut planes are closed
    with the profile polygon.  Normals point outwards.
    """
    if mesh is None:
        mesh = MeshData()
    prof = _dedupe(profile)
    if len(prof) < 3:
        raise ValueError("profile has fewer than 3 distinct points")
    if any(a < -EPS or b < -EPS for a, b, _ in prof):
        raise ValueError("profile has a negative radius")
    if _signed_area(prof) < 0.0:
        prof.reverse()

    segments = max(3, int(segments))
    full = sweep >= TAU - 1e-6
    n = segments
    nring = n if full else n + 1
    cs = [(math.cos(sweep * j / n), math.sin(sweep * j / n)) for j in range(nring)]
    m = len(prof)
    axis = [a < EPS and b < EPS for a, b, _ in prof]
    corner = [_is_corner(prof[i - 1], prof[i], prof[(i + 1) % m]) for i in range(m)]

    idx = []
    for (a, b, z), on_axis in zip(prof, axis):
        idx.append(len(mesh.verts))
        if on_axis:
            mesh.verts.append((0.0, 0.0, z))
        else:
            mesh.verts.extend((a * c, b * s, z) for c, s in cs)

    def vid(i, j):
        if axis[i]:
            return idx[i]
        return idx[i] + (j % n if full else j)

    # Side bands (quads, or triangle fans at the axis).
    for i in range(m):
        k = (i + 1) % m
        if axis[i] and axis[k]:
            continue
        for j in range(n):
            if axis[i]:
                face = (vid(i, j), vid(k, j + 1), vid(k, j))
            elif axis[k]:
                face = (vid(i, j), vid(i, j + 1), vid(k, j))
            else:
                face = (vid(i, j), vid(i, j + 1), vid(k, j + 1), vid(k, j))
            mesh.faces.append(face)

    # Rings through profile corners are sharp.
    for i in range(m):
        if not axis[i] and corner[i]:
            for j in range(n):
                mesh.add_sharp(vid(i, j), vid(i, j + 1))

    # Cut planes of a partial sweep.
    if not full:
        mesh.faces.append(tuple(vid(i, 0) for i in range(m)))
        mesh.faces.append(tuple(vid(i, n) for i in reversed(range(m))))
        for i in range(m):
            k = (i + 1) % m
            mesh.add_sharp(vid(i, 0), vid(k, 0))
            mesh.add_sharp(vid(i, n), vid(k, n))
    return mesh


def build_part_mesh(part, segments, sweep):
    mesh = MeshData()
    for profile in part.profiles:
        revolve(profile, segments, sweep, mesh)
    return mesh


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def _positive(name, value):
    if not value > 0.0:
        raise ValueError(f"{name} must be > 0 (got {value:g})")


def _non_negative(name, value):
    if value < 0.0:
        raise ValueError(f"{name} must be >= 0 (got {value:g})")


def _fits(size):
    return size > EPS


def _drop(dropped, template, **values):
    """Record a part left out because of the gap, as ``(template, values)``
    so that the caller can translate ``template`` before formatting it."""
    if dropped is not None:
        dropped.append((template, values))


def describe_dropped(dropped):
    """English text for a ``dropped`` list."""
    return ", ".join(t.format(**v) for t, v in dropped)


def _nonempty(parts):
    if not parts:
        raise ValueError("gap is too large: nothing would be left")
    return parts


# ---------------------------------------------------------------------------
# Models (SasView definitions)
# ---------------------------------------------------------------------------

def cylinder(radius, length, axis_ratio=1.0):
    """sasmodels ``cylinder`` (``elliptical_cylinder`` with axis_ratio)."""
    _positive("radius", radius)
    _positive("length", length)
    _positive("axis_ratio", axis_ratio)
    h = 0.5 * length
    return [Part("core", "Core", [rect(radius, radius * axis_ratio, -h, h)])]


def elliptical_cylinder(radius_minor, axis_ratio, length):
    """sasmodels ``elliptical_cylinder``: semi-axes radius_minor and
    radius_minor * axis_ratio."""
    return cylinder(radius_minor, length, axis_ratio)


def hollow_cylinder(radius, thickness, length, axis_ratio=1.0):
    """sasmodels ``hollow_cylinder``: ``radius`` is the core (inner) radius,
    the wall is ``thickness`` thick, the ends are open."""
    _positive("radius", radius)
    _positive("thickness", thickness)
    _positive("length", length)
    _positive("axis_ratio", axis_ratio)
    a, b, h = radius, radius * axis_ratio, 0.5 * length
    return [Part("shell", "Shell1",
                 [annulus(a, b, a + thickness, b + thickness, -h, h)])]


def multi_core_shell_cylinder(radius, thickness, face_thickness, length,
                              axis_ratio=1.0, hollow_core=False, gap=0.0,
                              dropped=None):
    """Concentric multi-shell cylinder (cylindrical analogue of
    ``core_multi_shell``).

    Shell ``i`` adds ``thickness[i]`` to both semi-axes and ``face_thickness[i]``
    to each end.  A face thickness of 0 leaves that shell open at the ends.
    With ``hollow_core`` the core is solvent and is not created.
    """
    thickness = [float(t) for t in thickness]
    face_thickness = [float(f) for f in face_thickness]
    if len(thickness) != len(face_thickness):
        raise ValueError(
            f"{len(thickness)} shell thicknesses but "
            f"{len(face_thickness)} face thicknesses")
    _positive("radius", radius)
    _positive("length", length)
    _positive("axis_ratio", axis_ratio)
    _non_negative("gap", gap)
    for i, (t, f) in enumerate(zip(thickness, face_thickness), 1):
        _positive(f"thickness of shell {i}", t)
        _non_negative(f"face thickness of shell {i}", f)
    if hollow_core and not thickness:
        raise ValueError("a hollow core needs at least one shell")

    n = len(thickness)
    a, b, h = [radius], [radius * axis_ratio], [0.5 * length]
    for t, f in zip(thickness, face_thickness):
        a.append(a[-1] + t)
        b.append(b[-1] + t)
        h.append(h[-1] + f)
    g2 = 0.5 * gap
    # capped_after[p]: some shell outside part p covers the ends of part p.
    capped_after = [any(f > 0.0 for f in face_thickness[p:]) for p in range(n + 1)]

    parts = []
    if not hollow_core:
        ao = a[0] - g2 * (n > 0)
        bo = b[0] - g2 * (n > 0)
        ho = h[0] - g2 * capped_after[0]
        if _fits(min(ao, bo)) and _fits(ho):
            parts.append(Part("core", "Core", [rect(ao, bo, -ho, ho)]))
        else:
            _drop(dropped, "core")

    for p in range(1, n + 1):
        inner = p >= 2 or not hollow_core
        outer = p < n
        ai = a[p - 1] + g2 * inner
        bi = b[p - 1] + g2 * inner
        ao = a[p] - g2 * outer
        bo = b[p] - g2 * outer
        ho = h[p] - g2 * capped_after[p]
        if not (_fits(min(ao - ai, bo - bi)) and _fits(ho)):
            _drop(dropped, "shell{n}", n=p)
            continue
        hi = h[p - 1] + g2 * inner
        if face_thickness[p - 1] > 0.0 and _fits(ho - hi):
            profile = capped_shell(ai, bi, hi, ao, bo, ho)
        else:
            if face_thickness[p - 1] > 0.0:
                _drop(dropped, "faces of shell{n}", n=p)   # keep the side wall
            profile = annulus(ai, bi, ao, bo, -ho, ho)
        parts.append(Part(f"shell{p}", f"Shell{p}", [profile]))
    return _nonempty(parts)


def core_shell_cylinder(radius, thickness, length, axis_ratio=1.0, gap=0.0,
                        dropped=None):
    """sasmodels ``core_shell_cylinder``: the shell also covers both ends, so
    the total length is ``length + 2 * thickness``."""
    parts = multi_core_shell_cylinder(radius, [thickness], [thickness], length,
                                      axis_ratio=axis_ratio, gap=gap,
                                      dropped=dropped)
    for part in parts:
        if part.name == "shell1":
            part.name = "shell"
    if dropped is not None:
        rename = {"shell{n}": "shell", "faces of shell{n}": "faces of shell"}
        dropped[:] = [(rename[t], {}) if t in rename else (t, v) for t, v in dropped]
    return parts


def core_shell_bicelle(radius, thick_rim, thick_face, length,
                       axis_ratio=1.0, gap=0.0, dropped=None):
    """sasmodels ``core_shell_bicelle`` (``..._elliptical`` with axis_ratio).

    Core: radius x length.  Faces: two discs of the core radius and
    ``thick_face`` on each end.  Rim: tube from ``radius`` to
    ``radius + thick_rim`` spanning the full height ``length + 2*thick_face``.
    """
    _positive("radius", radius)
    _non_negative("thick_rim", thick_rim)
    _non_negative("thick_face", thick_face)
    _positive("length", length)
    _positive("axis_ratio", axis_ratio)
    _non_negative("gap", gap)
    a, b, h = radius, radius * axis_ratio, 0.5 * length
    g2 = 0.5 * gap
    has_rim = thick_rim > 0.0
    has_face = thick_face > 0.0
    ai, bi = a - g2 * has_rim, b - g2 * has_rim     # core / face radius
    hc = h - g2 * has_face                          # core half length
    radial_ok = _fits(min(ai, bi))
    parts = []
    if radial_ok and _fits(hc):
        parts.append(Part("core", "Core", [rect(ai, bi, -hc, hc)]))
    else:
        _drop(dropped, "core")
    if has_face:
        z0, z1 = h + g2, h + thick_face
        if radial_ok and _fits(z1 - z0):
            parts.append(Part("face", "Face",
                              [rect(ai, bi, z0, z1), rect(ai, bi, -z1, -z0)]))
        else:
            _drop(dropped, "face")
    if has_rim:
        if _fits(thick_rim - g2):
            ht = h + thick_face
            parts.append(Part("rim", "Rim", [annulus(
                a + g2, b + g2, a + thick_rim, b + thick_rim, -ht, ht)]))
        else:
            _drop(dropped, "rim")
    return _nonempty(parts)


def capped_cylinder(radius, radius_cap, length, segments=64):
    """sasmodels ``capped_cylinder``: spherical caps of radius ``radius_cap``
    (>= radius) whose centres lie inside the cylinder, so that they meet its
    rim.  radius_cap == radius gives a spherocylinder."""
    _positive("radius", radius)
    _non_negative("length", length)
    if radius_cap < radius - EPS:
        raise ValueError("radius_cap must be >= radius")
    radius_cap = max(radius_cap, radius)
    h = math.sqrt(max(radius_cap ** 2 - radius ** 2, 0.0))
    zc = 0.5 * length - h
    phi0 = math.asin(min(1.0, radius / radius_cap))
    k = max(2, math.ceil(segments / 4.0 * phi0 / (0.5 * math.pi)))
    top = []
    for i in range(k + 1):
        phi = phi0 * (1.0 - i / k)
        r = radius_cap * math.sin(phi)
        top.append((r, r, zc + radius_cap * math.cos(phi)))
    top[-1] = (0.0, 0.0, top[-1][2])
    bottom = [(x, y, -z) for x, y, z in reversed(top)]
    if 2.0 * (zc + radius_cap) <= EPS:
        raise ValueError("the model has zero height")
    return [Part("core", "Core", [bottom + top])]


def stacked_disks(thick_core, thick_layer, radius, n_stacking, gap=0.0,
                  dropped=None):
    """sasmodels ``stacked_disks``: ``n_stacking`` disks, each a core of
    ``thick_core`` with a layer of ``thick_layer`` on both faces, stacked
    face to face (d-spacing = thick_core + 2 * thick_layer)."""
    _positive("thick_core", thick_core)
    _non_negative("thick_layer", thick_layer)
    _positive("radius", radius)
    _non_negative("gap", gap)
    n_stacking = int(n_stacking)
    if n_stacking < 1:
        raise ValueError("n_stacking must be >= 1")
    total = n_stacking * (thick_core + 2.0 * thick_layer)
    segs = []
    z = -0.5 * total
    for _ in range(n_stacking):
        for thick, key in ((thick_layer, "Layer"), (thick_core, "Core"),
                           (thick_layer, "Layer")):
            if thick > 0.0:
                segs.append([z, z + thick, key])
                z += thick
    g2 = 0.5 * gap
    for i, seg in enumerate(segs):
        if i > 0:
            seg[0] += g2
        if i < len(segs) - 1:
            seg[1] -= g2
    kept = [seg for seg in segs if _fits(seg[1] - seg[0])]
    for key in ("Core", "Layer"):
        n_lost = sum(1 for s in segs if s[2] == key) - sum(1 for s in kept if s[2] == key)
        if n_lost:
            _drop(dropped, "{n} %s disk(s)" % key.lower(), n=n_lost)
    parts = []
    for key in ("Core", "Layer"):
        profiles = [rect(radius, radius, z0, z1) for z0, z1, k in kept if k == key]
        if profiles:
            parts.append(Part(key.lower(), key, profiles))
    return _nonempty(parts)

