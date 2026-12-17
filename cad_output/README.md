# QEMWS OpenCASCADE B-Rep CAD Assets & Interactive Showcase

This directory contains all parametric **OpenCASCADE / `build123d` solid B-Rep CAD** exports, studio renders, orthographic HLR technical drawings, tactical platform integration visualizations, and the self-contained offline 3D web inspector for the **Quantum Electromagnetic Metamaterial Warfare System (QEMWS)**.

---

## Interactive 3D CAD Viewer

- **Viewer File**: [`qemws_cad_viewer.html`](qemws_cad_viewer.html) (zero-CDN, self-contained WebGL1 renderer with automatic and `?webgl=0`-selectable HTML5 2D `<canvas>` painter fallback)
- **GitHub Pages**: Once GitHub Pages is enabled (*Settings → Pages → Source: GitHub Actions*), [`.github/workflows/pages.yml`](../.github/workflows/pages.yml) publishes `cad_output/` directly so `qemws_cad_viewer.html` (and `/`) can be browsed in one click.
- **Local Viewing**:
  ```bash
  # Serve cad_output/ over local HTTP so PNG/SVG/STEP/GLB links load cleanly
  python -m http.server 8000 --directory cad_output
  # Open http://127.0.0.1:8000/qemws_cad_viewer.html
  # Force software 2D canvas fallback: http://127.0.0.1:8000/qemws_cad_viewer.html?webgl=0
  ```

---

## B-Rep CAD Assembly Inventory (189 / 189 Watertight Solids)

All metrology values below are verified against [`cad_manifest.json`](cad_manifest.json) and automated mesh checks in [`tests/test_cad_models.py`](../tests/test_cad_models.py):

| Assembly | Solids (Watertight) | Envelope (mm, L × W × H) | Triangles | B-Rep Vol Delta | Exports |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Diamond-Hull Tactical Pod** | 68 / 68 | 1830.0 × 375.0 × 415.0 | 29,566 | 0.085% | [STEP](step/QEMWS_Diamond_Hull_Pod.step) · [GLB](glb/QEMWS_Diamond_Hull_Pod.glb) · [STL](stl/QEMWS_Diamond_Hull_Pod.stl) · [OBJ](obj/QEMWS_Diamond_Hull_Pod.obj) · [SVG](drawings/QEMWS_Diamond_Hull_Pod_drawing.svg) · [PNG](renders/QEMWS_Diamond_Hull_Pod_iso.png) |
| **Pod Internal Cutaway (225°)** | 58 / 58 | 1830.0 × 367.5 × 365.2 | 23,340 | 0.060% | [STEP](step/QEMWS_Diamond_Hull_Pod_Cutaway.step) · [GLB](glb/QEMWS_Diamond_Hull_Pod_Cutaway.glb) · [STL](stl/QEMWS_Diamond_Hull_Pod_Cutaway.stl) · [OBJ](obj/QEMWS_Diamond_Hull_Pod_Cutaway.obj) · [SVG](drawings/QEMWS_Diamond_Hull_Pod_Cutaway_drawing.svg) · [PNG](renders/QEMWS_Diamond_Hull_Pod_Cutaway_cutaway.png) |
| **X-Band 3×3 Unit-Cell Tile** | 8 / 8 | 45.0 × 45.0 × 10.3 | 6,688 | 0.002% | [STEP](step/QEMWS_Metamaterial_UnitCell.step) · [GLB](glb/QEMWS_Metamaterial_UnitCell.glb) · [STL](stl/QEMWS_Metamaterial_UnitCell.stl) · [OBJ](obj/QEMWS_Metamaterial_UnitCell.obj) · [SVG](drawings/QEMWS_Metamaterial_UnitCell_drawing.svg) · [PNG](renders/QEMWS_Metamaterial_UnitCell_macro.png) |
| **Mobile 8×8 Tactical TEL (Z-Up)** | 36 / 36 | 12615.0 × 4300.0 × 4754.7 | 35,754 | 0.018% | [STEP](step/QEMWS_Mobile_8x8_TEL.step) · [GLB](glb/QEMWS_Mobile_8x8_TEL.glb) · [STL](stl/QEMWS_Mobile_8x8_TEL.stl) · [OBJ](obj/QEMWS_Mobile_8x8_TEL.obj) · [SVG](drawings/QEMWS_Mobile_8x8_TEL_drawing.svg) · [PNG](renders/QEMWS_Mobile_8x8_TEL_iso.png) |
| **Naval Stealth Mast Module** | 19 / 19 | 2420.6 × 2420.6 × 5222.0 | 54,756 | 0.005% | [STEP](step/QEMWS_Naval_Mast_Module.step) · [GLB](glb/QEMWS_Naval_Mast_Module.glb) · [STL](stl/QEMWS_Naval_Mast_Module.stl) · [OBJ](obj/QEMWS_Naval_Mast_Module.obj) · [SVG](drawings/QEMWS_Naval_Mast_Module_drawing.svg) · [PNG](renders/QEMWS_Naval_Mast_Module_iso.png) |

Root-level convenience mirrors of the flagship TEL assembly are also kept synchronized at [`QEMWS_complete_system.stl`](QEMWS_complete_system.stl) and [`QEMWS_complete_system.obj`](QEMWS_complete_system.obj) (+ [`.mtl`](QEMWS_complete_system.mtl)).

---

## Tactical Platform Integration Renders & Architecture SVGs

- **Platform Integration Scenes** (generated via `python cad_simulations/RUN_CAD_SIMULATIONS.py --save-all cad_output/renders`):
  - [`renders/sim_aircraft_pod.png`](renders/sim_aircraft_pod.png) — Su-30MKI Diamond-Hull Pod integration & internal schematic
  - [`renders/sim_naval_ship.png`](renders/sim_naval_ship.png) — *Kolkata*-class Destroyer (*INS Chennai*) 45 m mast integration
  - [`renders/sim_submarine_mast.png`](renders/sim_submarine_mast.png) — *Kalvari*-class Submarine periscope-depth WR-90 mast
  - [`renders/sim_awacs.png`](renders/sim_awacs.png) — A-50EI Phalcon AEW&C conformal array & ECM immunity envelope
  - [`renders/sim_bmd.png`](renders/sim_bmd.png) — Layered Ballistic Missile Defense (Boost / Midcourse / Terminal HEL)
- **System Diagrams** (`cad_output/visualizations/`):
  - [`QEMWS_system_architecture.svg`](visualizations/QEMWS_system_architecture.svg)
  - [`QEMWS_vs_traditional_radar.svg`](visualizations/QEMWS_vs_traditional_radar.svg)
  - [`QEMWS_data_flow.svg`](visualizations/QEMWS_data_flow.svg)

---

## Regeneration Commands

```bash
# Rebuild all 5 B-Rep STEP/GLB/STL/OBJ/SVG/PNG assets + HTML viewer
python cad_models/qemws_brep_cad.py

# Fast viewer-only HTML rebuild from existing cad_manifest.json + GLBs
python cad_models/qemws_brep_cad.py --viewer-only

# Render all 5 tactical platform integration scenes headlessly
MPLBACKEND=Agg python cad_simulations/RUN_CAD_SIMULATIONS.py --save-all cad_output/renders

# Verify watertightness, grounding, and pod wall clearances
pytest tests/test_cad_models.py -v
```
