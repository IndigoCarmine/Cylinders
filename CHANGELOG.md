# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-21

First public release.

### Added
- Add > Mesh > Cylinder Models menu with eight models that follow the SasView /
  sasmodels definitions:
  - Cylinder, EllipticalCylinder, HollowCylinder, CoreShellCylinder
  - CoreShellBicelle, MultiCoreShellCylinder, CappedCylinder, StackedDisks
- Axis Ratio (elliptical cross-section) for the hollow, core-shell, bicelle and
  multi-shell models.
- MultiCoreShellCylinder:
  - any number of shells, with per-shell radial and face thicknesses
    (Uniform or Per Shell input);
  - open-ended shells (face thickness 0, the default);
  - a hollow (solvent) core.
- Face thicknesses default to 0 in every model.
- Gap option that separates neighbouring parts for display while the outer
  dimensions stay the same. Parts that the gap would squeeze to nothing are
  left out.
- Sweep option to cut models open; the cut faces are closed.
- Unit Scale (e.g. enter Å and get nm).
- Output as separate objects parented to an Empty, or as a single mesh with one
  material slot per part.
- Per-part materials with an adjustable shell opacity.
- The model name and parameters are stored as custom properties.
- English and Japanese interface (follows Blender's language setting).
- Test suite (`tests/test_in_blender.py`) and preview renderer
  (`tests/render_preview.py`).
- Listing images for extensions.blender.org and the scripts that make them
  (`tools/`, `docs/listing/`).
