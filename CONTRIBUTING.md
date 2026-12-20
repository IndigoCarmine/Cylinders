# Contributing to Cylinder Models

Thank you for your interest! Bug reports, feature requests, new models,
documentation fixes and translations are all welcome. Cylinder Models is free
software under the GNU GPL v3 or later, and everything you contribute is
distributed under the same license.

## Reporting a problem

Please open an issue with:

- your Blender version and operating system;
- the model and the parameter values (the `cylinder_params` custom property of
  the created object has all of them);
- what you expected and what happened, with a screenshot if it helps.

For a wrong shape, please quote the definition on the model's page in the
[SasView documentation](https://www.sasview.org/docs/index.html) that the shape
does not follow.

## Development setup

1. Clone the repository.
2. Link or copy `cylinder_models/` into Blender's `extensions/user_default/`
   folder, or build and install the zip:
   ```
   blender --command extension build --source-dir cylinder_models --output-dir dist
   ```
3. After editing, restart Blender or disable and re-enable the extension.

## Running the tests

```
blender --background --factory-startup --python tests/test_in_blender.py
```

The script registers the add-on from the source tree and runs every operator.
For each part it checks that the mesh is a closed manifold with outward normals
and that its volume matches the analytic value. It also covers Sweep, Gap, Unit
Scale, Single Mesh, Per Shell and the error paths. It prints
`N checks, 0 failures` and exits with status 0 when everything passes. Please
run it before opening a pull request.

`tests/render_preview.py` renders all models to an image and is handy for
checking by eye.

## Adding a model

1. **Geometry** (`cylinder_models/geometry.py`). Write a function that returns a
   list of `Part(name, material_key, profiles)`.
   - A profile is a closed polygon of `(a, b, z)` points in the meridian
     half-plane; `a`/`b` are the x/y semi-axes and `(0, 0, z)` lies on the axis.
   - Reuse `rect`, `annulus` and `capped_shell` where you can; `revolve` turns
     profiles into a mesh.
   - Follow the SasView definition of the model, and use the sasmodels parameter
     names.
   - Reject invalid input with `ValueError`; the operator shows it as an error.
   - If the model has several parts, support `gap` and `dropped` like the
     existing models: pull every internal interface back by gap/2, and record any
     part that vanishes with `_drop(dropped, "template", **values)` instead of
     raising.
   - Keep this module free of `bpy`.
2. **Operator** (`cylinder_models/operators.py`). Subclass `CylinderAddBase` (and
   `GapMixin` for multi-part models).
   - Set `bl_idname = "mesh.cylmod_<sasview_name>"`, `bl_label`, `model_id`
     (the SasView model name), `params` (property names in display order) and
     `multi_part`.
   - Declare the parameters as properties and implement `model_parts()`.
3. **Register** the operator in the `OPERATORS` tuple. The menu is built from it.
4. **Translate.** Add the Japanese for every new label, property name,
   description and message to `JA` in `cylinder_models/translations.py`.
   `test_japanese_ui` fails if a string has no translation.
5. **Test.** Add a `test_<model>` function to `tests/test_in_blender.py` that
   compares each part's volume with the analytic value, plus a sweep and a gap
   case when they apply.
6. **Document.** Add a row to the model tables in `README.md` and `README_ja.md`,
   linking to the SasView documentation page, and note the change in
   `CHANGELOG.md`.

## Style

- Python 3, PEP 8, line length about 90.
- Interface text in English, with Japanese translations in
  `cylinder_models/translations.py`; the Japanese README follows the English one.
- One change per pull request where possible, with a short description of what
  changed and how you tested it.
