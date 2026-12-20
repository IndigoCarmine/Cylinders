# extensions.blender.org listing

What to enter on the extension page after uploading `cylinder_models-<version>.zip`.
The images in this folder are rendered by `tools/render_listing_media.py`
(+ `tools/make_icon.py`) and captured by `tools/capture_ui.py` (+ `tools/crop_ui.py`).

| Field | Value |
|---|---|
| Icon | `icon.png` (256 × 256 PNG) |
| Featured image | `featured.png` (1920 × 1080) |
| Previews (in this order) | see the captions below |
| Support URL | https://github.com/IndigoCarmine/Cylinders/issues |
| Description | the Markdown below |

## Preview captions

1. `preview_models.png` — All eight models, cut open with Sweep = 270°.
2. `preview_ui_en.png` — The Adjust Last Operation panel: MultiCoreShellCylinder with per-shell thicknesses.
3. `preview_gap.png` — Gap pulls the layers apart; face thickness 0 gives open-ended tubes.
4. `preview_ui_ja.png` — The interface is also available in Japanese.

## Description

```markdown
Add the cylinder-family shape models of **SasView / sasmodels** as meshes, with the
same parameter names and definitions, so that the dimensions from a SAXS/SANS fit
can be entered as they are and looked at in 3D.

**Add > Mesh > Cylinder Models**

| Model | SasView model |
|---|---|
| Cylinder | cylinder |
| EllipticalCylinder | elliptical_cylinder |
| HollowCylinder | hollow_cylinder |
| CoreShellCylinder | core_shell_cylinder |
| CoreShellBicelle | core_shell_bicelle |
| MultiCoreShellCylinder | concentric multi-shell cylinder |
| CappedCylinder | capped_cylinder |
| StackedDisks | stacked_disks |

### Features
- **Per-shell thicknesses**: MultiCoreShellCylinder shows one row per shell
  (radial and end-face thickness) in the Adjust Last Operation panel.
- **Sweep**: cut the model open (e.g. 270°) to show the inner layers; the cut
  faces are closed, so every part stays a closed solid.
- **Gap**: pull neighbouring layers apart for display while the outer surface
  keeps its SasView dimensions; layers thinner than the gap are left out.
- **Elliptical cross-sections** (axis ratio) for the hollow, core-shell, bicelle
  and multi-shell models.
- **Unit Scale**: type SasView values in Å and get, for example, nm.
- One object per layer under an empty, or a single mesh with one material slot
  per layer. Each layer gets its own material, with optional transparency.
- The model name and parameters are stored as custom properties.
- English and Japanese interface.

This add-on only builds geometry; it does no scattering calculation.
It is an independent project and is not affiliated with or endorsed by the
SasView project. See https://www.sasview.org/ for SasView and how to cite it.

Source, documentation and issues: https://github.com/IndigoCarmine/Cylinders
```
