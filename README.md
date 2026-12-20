# Cylinder Models — a Blender add-on for SasView-style cylinder models

[日本語版 README はこちら / Japanese](README_ja.md)

Cylinder Models adds the cylinder-family shape models used in small-angle
scattering analysis (SAXS / SANS) to Blender. Type in the parameters of a
[SasView](https://www.sasview.org/) / [sasmodels](https://github.com/SasView/sasmodels)
fit — `radius`, `thickness`, `length`, … with the same names and meanings — and
get the shape as a 3D object: for figures, for checking that a fit makes
physical sense, or for explaining a model to others.

![All eight models, cut open with Sweep = 270°](docs/listing/preview_models.png)

*All eight models, cut open with Sweep = 270°; the multi-part models use a small Gap.*

- Requires Blender 4.2 or later (tested with 5.2.2 LTS).
- Interface in English and Japanese; it follows Blender's language setting
  (*Preferences > Interface > Translation*).
- Free software under the GNU GPL v3 or later: anyone may use, study, modify and
  share it. Issues and pull requests are welcome — see
  [CONTRIBUTING.md](CONTRIBUTING.md).

## Installation

1. Download `cylinder_models-<version>.zip` (from the
   [releases page](https://github.com/IndigoCarmine/Cylinders/releases), or build
   it yourself as below).
2. In Blender: *Edit > Preferences > Get Extensions*, open the ▾ menu at the top
   right, choose *Install from Disk…* and pick the zip.

To build the zip from the source tree:

```
blender --command extension build --source-dir cylinder_models --output-dir dist
```

For development you can instead link or copy the `cylinder_models` folder into
your `extensions/user_default/` directory.

## Usage

In the 3D Viewport open **Add (Shift+A) > Mesh > Cylinder Models** and pick a
model. Change the parameters in the *Adjust Last Operation* panel (bottom left,
or F9).

| Menu entry | SasView model | Parameters | Parts created |
|---|---|---|---|
| Cylinder | [`cylinder`](https://www.sasview.org/docs/user/models/cylinder.html) | radius, length | core |
| EllipticalCylinder | [`elliptical_cylinder`](https://www.sasview.org/docs/user/models/elliptical_cylinder.html) | radius_minor, axis_ratio, length | core (semi-axes radius_minor along x and radius_minor·axis_ratio along y) |
| HollowCylinder | [`hollow_cylinder`](https://www.sasview.org/docs/user/models/hollow_cylinder.html) | radius (inner), thickness, length | shell (a tube with open ends) |
| CoreShellCylinder | [`core_shell_cylinder`](https://www.sasview.org/docs/user/models/core_shell_cylinder.html) | radius, thickness, length | core, shell (the shell also caps both ends; total length = length + 2·thickness) |
| CoreShellBicelle | [`core_shell_bicelle`](https://www.sasview.org/docs/user/models/core_shell_bicelle.html) | radius, thick_rim, thick_face, length | core, face (two discs of the core radius), rim (height = length + 2·thick_face) |
| MultiCoreShellCylinder | cylindrical analogue of [`core_multi_shell`](https://www.sasview.org/docs/user/models/core_multi_shell.html) | radius, length, thickness and face thickness of each shell, hollow_core | core, shell1 … shellN |
| CappedCylinder | [`capped_cylinder`](https://www.sasview.org/docs/user/models/capped_cylinder.html) | radius, radius_cap (≥ radius), length | core with spherical caps (radius_cap = radius gives a spherocylinder) |
| StackedDisks | [`stacked_disks`](https://www.sasview.org/docs/user/models/stacked_disks.html) | thick_core, thick_layer, radius, n_stacking | core (n discs), layer (2n discs) |

Only the geometry is modelled. Scattering length densities, polydispersity,
orientation and parameters such as `sigma_d` of `stacked_disks` have no effect on
the shape, so they are not inputs.

- Face thicknesses default to 0 in every model. MultiCoreShellCylinder therefore
  starts as open-ended tubes and CoreShellBicelle starts without faces; set
  `thick_face` to add the faces. CoreShellCylinder always caps the ends, as in
  SasView.
- **Axis Ratio** (Hollow, CoreShell, Bicelle, MultiCoreShell) makes the
  cross-section elliptical. Shells add the same thickness to both semi-axes, as in
  SasView's [`core_shell_bicelle_elliptical`](https://www.sasview.org/docs/user/models/core_shell_bicelle_elliptical.html).

### MultiCoreShellCylinder: shells

![The Adjust Last Operation panel with per-shell thicknesses](docs/listing/preview_ui_en.png)

Set the number of shells with **Number of Shells**, then choose how to give the
thicknesses with **Thickness**:

- *Uniform*: one Thickness and one Face Thickness for every shell. Face
  Thickness = 0 (the default) gives open-ended multi-wall tubes; set it above 0
  for shells that also cover the ends.
- *Per Shell*: one row (Thickness, Face) per shell. A new shell starts with the
  values of the shell inside it. Values of shells removed by lowering the number
  are kept and come back when it is raised again. Switching from Uniform starts
  from the uniform values.
- *Hollow Core*: the core is solvent, so no core object is created.

From a script (the `name` key is required by Blender for collection
properties; its value does not matter):

```python
bpy.ops.mesh.cylmod_multi_core_shell_cylinder(
    radius=0.5, length=4.0, shell_mode='PER_SHELL',
    shells=[{"name": "", "thickness": 0.2, "face_thickness": 0.1},
            {"name": "", "thickness": 0.3, "face_thickness": 0.0}])
```

### Gap

Models with more than one part (CoreShell, Bicelle, MultiCoreShell,
StackedDisks) have a **Gap** option for display. At every interface where two
parts touch, both parts are pulled back by gap/2, so the two surfaces end up
`gap` apart. The outermost surface keeps the SasView dimensions. Parts become
slightly smaller, so leave Gap at 0 when the volumes matter.

A part that the gap would squeeze to nothing is left out instead of raising an
error. If only the end faces of a shell would vanish, its side wall is kept as an
open tube. What was left out is reported in the status bar.

### Common options

- **Vertices** – segments around the circumference.
- **Sweep** – less than 360° cuts the model open to show the inner layers. The
  cut faces are closed, so every part stays a closed solid.
- **Unit Scale** – Blender units per input length unit. For example, enter SasView
  values in Å and use 0.1 to get nanometres.
- **Output** – *Separate Objects*: one object per part, parented to an Empty.
  *Single Mesh*: one mesh with one material slot per part.
- **Materials / Shell Alpha** – creates and assigns `Cyl_Core`, `Cyl_Shell1…`,
  `Cyl_Face`, `Cyl_Rim` and `Cyl_Layer`. Shell Alpha is the opacity of every part
  except the core, and it applies to every object that uses those materials.
- The model name and the input values are stored as custom properties
  (`cylinder_model`, `cylinder_params`) on the Empty, or on the object itself
  when only one object is created.

## About SasView / sasmodels

[SasView](https://www.sasview.org/) is open-source software for analysing
small-angle scattering data (SAXS and SANS). Its aim is "to provide open source,
collaboratively developed software for the analysis of any small angle
scattering data". It is developed collaboratively by scientists at scattering
facilities and universities ([about SasView](https://www.sasview.org/about/),
[source on GitHub](https://github.com/SasView/sasview)).

[sasmodels](https://github.com/SasView/sasmodels) is the library of scattering
models behind SasView. It contains the form factors (P(Q)) and structure factors
(S(Q)) of many particle shapes, and it can also be used from Python scripts. The
model pages of the [SasView documentation](https://www.sasview.org/docs/index.html)
describe each model's geometry and parameters. The model table above links to
the page of each model.

This add-on uses the parameter definitions on those pages, so the numbers from a
SasView fit can be entered as they are. It only draws the geometry and does no
scattering calculation. To fit data, use SasView or sasmodels themselves.

### Citing SasView

If SasView or sasmodels contributed to your work, cite the version you used, as
the SasView project asks on its [citation page](https://www.sasview.org/cite/).
Examples given there:

- SasView: *P. Sharp et al. SasView Version 6.2.1, 10.5281/zenodo.23341941*. Each
  release has its own DOI; in SasView 6+ the citation is also under *Help > Cite
  SasView*.
- sasmodels: *S. Shrestha et al. Sasmodels Version 1.1.0, 10.5281/zenodo.20270238*.
  For v1.0.12 and earlier: *P. Kienzle, et. al., SasModels vX.Y.Z,
  https://github.com/SasView/sasmodels*.

The project also suggests this acknowledgement:

> This work benefited from the use of the SasView project, originally developed
> under NSF award DMR-0520547 and containing code developed with funding from the
> European Union's Horizon 2020 research and innovation programme under the
> SINE2020 project, grant agreement No 654000.

Check [sasview.org/cite](https://www.sasview.org/cite/) for the entry that
matches your version.

**Disclaimer:** Cylinder Models is an independent project. It is not part of
SasView, and it is not affiliated with or endorsed by the SasView project. The
names SasView and sasmodels are used here only to say which model definitions
the add-on follows.

## Tests

```
blender --background --factory-startup --python tests/test_in_blender.py
blender --background --factory-startup --python tests/render_preview.py -- preview.png
```

`test_in_blender.py` checks the following for every model:

- every part is a closed manifold with outward normals;
- the volumes match the analytic values;
- Sweep, Gap (including dropping parts that vanish), Unit Scale, Single Mesh,
  Per Shell and error handling all work;
- every interface string has a Japanese translation.

It exits with status 1 on failure. `render_preview.py` renders a quick Workbench
preview of all models for checking by eye. The images in `docs/listing/` are made
with the scripts in `tools/` (see `docs/listing/LISTING.md`).

## Repository layout

- `cylinder_models/geometry.py` – geometry in pure Python with no bpy; every part
  is a profile revolved around z.
- `cylinder_models/operators.py` – operators, materials and the menu.
- `cylinder_models/translations.py` – Japanese translations of the interface.
- `cylinder_models/__init__.py`, `cylinder_models/blender_manifest.toml` –
  registration and extension metadata.
- `tests/` – the test suite and the preview renderer.
- `tools/`, `docs/listing/` – scripts and images for the extensions.blender.org
  listing.

## License

Copyright © 2026 Yuhei Yamada.

GNU General Public License v3.0 or later. See [LICENSE](LICENSE).
