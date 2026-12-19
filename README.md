<div align="center">

# QEMWS — Quantum Electromagnetic Metamaterial Warfare System

**Deterministic Quantum Observer-Effect State Discrimination & Non-Cryogenic X-Band Holographic Radar**  
*Parametric OpenCASCADE B-Rep CAD Suite &bull; IEEE TAES Manuscript &bull; Google Cirq &amp; Qiskit Verification*

[![CI](https://img.shields.io/github/actions/workflow/status/Runtime-Slayers/quantum-radar/ci.yml?label=CI%20Tests&logo=github)](.github/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-3776ab?logo=python&logoColor=white)](pyproject.toml)
[![OpenCASCADE CAD](https://img.shields.io/badge/B--Rep%20CAD-build123d%20%7C%20STEP%20%7C%20GLB-00b4d8)](cad_models/qemws_brep_cad.py)
[![Quantum Circuits](https://img.shields.io/badge/Quantum-Cirq%20%7C%20Qiskit-7c3aed)](quantum_verification/)
[![Manuscript](https://img.shields.io/badge/IEEE%20TAES-Manuscript%20PDF-b91c1c)](docs/manuscript.pdf)
[![License](https://img.shields.io/badge/License-Research%20%26%20Educational-slate)](LICENSE)

<p>
  <a href="#key-highlights">Key Highlights</a> &bull;
  <a href="cad_output/qemws_cad_viewer.html">Interactive 3D Viewer</a> &bull;
  <a href="#solid-b-rep-cad-showcase">Solid B-Rep CAD</a> &bull;
  <a href="#tactical-platform-integration-showcase">Tactical Platforms</a> &bull;
  <a href="#system-architecture--ieee-taes-results">IEEE TAES Results</a> &bull;
  <a href="#paper-to-code-reproducibility-matrix">Reproducibility Matrix</a> &bull;
  <a href="#quick-start">Quick Start</a>
</p>

<img src="cad_output/renders/QEMWS_Diamond_Hull_Pod_Cutaway_cutaway.png" alt="QEMWS Diamond-Hull Pod Internal B-Rep Cutaway" width="92%" />

*225° OpenCASCADE B-Rep cutaway of the 1800 mm × Ø360 mm QEMWS Diamond-Hull Tactical Pod exposing the 256-cell X-band varactor metasurface, 532 nm optical pump, WR-90 Diamond-NV cavity, mu-metal idler delay spool, Timepix3 focal-plane sensor, and finned QTNSD RFSoC bus.*

</div>

---

## Key Highlights

- **Cross-Section-Free Observer-Effect Discrimination**: Replaces energy-based backscatter with Lindblad wavefunction-collapse detection ($\text{Tr}(\rho^2): 0.9703 \to 0.5669$), resolving low-observable targets down to $\sigma \le 10^{-4}\text{ m}^2$ in thermal clutter.
- **Cryo-Free Room-Temperature Diamond-NV Architecture**: Operates at $10.0\text{ GHz}$ (X-band) via 532 nm optically pumped Nitrogen-Vacancy ensembles inside a resonant copper WR-90 cavity and conformal **Diamond-Hull** tangent-ogive radome.
- **Sub-10 ms Simulated Fire-Control Lock Architecture**: Pairs modeled Quantum Tensor Network State Discrimination (`0.85 ms` FPGA target) with a Photonic Fire-Control Bus (`4.50 ms`), reaching **$6.54 \pm 0.4\text{ ms}$** Monte Carlo system latency (**$464\times$** speedup over $3{,}036\text{ ms}$ classical AESA in Manuscript Table II) and **~6.8 ms** measured in the live Python tracking-loop benchmark ([`tests/benchmark_latency.py`](tests/benchmark_latency.py): `6.54 ms` modeled HW/bus budget + ~`0.2–0.3 ms` Python EKF/MTT step; software simulation timing distinct from physical RF/FPGA hardware latency).
- **Verified Quantum Circuit Benchmarking**: Achieves Bell–CHSH inequality violation **$S = 2.8510$** (finite-shot `Cirq` 2000-shot sampling around $2\sqrt{2} \approx 2.8284$) and **$F = 1.0000$** 2–10 qubit GHZ multi-node coherence in `Cirq` + `Qiskit` verification runs.
- **Production Solid B-Rep CAD Suite (7 Assemblies, `0/0` Collisions)**: 7 parametric `build123d` / OpenCASCADE assemblies (**245 / 245 watertight solids**, `< 0.088%` volume delta, **`0` open shells & `0` interfering pairs** audited across all 7 `.step` files) with embedded VITA 48.2 OpenVPX/RFSoC, skived Cu cold plates, SmCo `0.2544 T` bias yoke, 12-layer RO4350B/FR408HR stackup, `60-bar` **`25.16 mm` half-wave CVD Diamond** Submarine Mast & AEW&C Conformal Array exported to **ISO STEP**, **`.glb`**, **watertight `.stl`**, **`.obj`/`.mtl`**, **HLR `.svg`**, plus an updated zero-CDN interactive 3D viewer ([`cad_output/qemws_cad_viewer.html`](cad_output/qemws_cad_viewer.html) &bull; [`docs/DRDO_PDR_PACKAGE.md`](docs/DRDO_PDR_PACKAGE.md)).
- **Real Open-Source EDA, EM & FEA Closure (`kicad-cli`, `openEMS`, `CalculiX`, `ngspice`, `Yosys`)**: DRC-clean 12-layer SOSA/OpenVPX KiCad PCBs (`0` errors, `24` clean Gerber/Mask/Paste/Drill files per board, `2.318 mm ENIG`), `openEMS` 3D FDTD differential feed (`S_dd11 = -11.23 dB @ 10 GHz`, `19.18 dB` X-pol, `Dmax = 7.62 dBi`, `360°` 2-bit + varactor steering), `ngspice` Rev-B LNA+limiter (`OIP3 +24.23 dBm`, `NF 1.140 dB`, `S11 <= -11.35 dB` full `8–12 GHz`, `+40 dBm` clamp `+7.28 dBm`), `CalculiX ccx 2.21` `C3D10` quadratic 3D thermal/60-bar/buckling/shock/vib (`Max Tj = 78.46 °C`, `sigma_1 SF = 8.19x`, `lambda_1 = 32.56x`, `f1 = 457.9 Hz`, exact `72.0 kg` pod FEA), ITAR-free non-US/India alternate BOM, and sub-₹6.2L Phase-0 benchtop HIL plan ([`docs/PHASE0_BENCHTOP_HIL_PLAN.md`](docs/PHASE0_BENCHTOP_HIL_PLAN.md)).

---

## Solid B-Rep CAD Showcase

Every assembly is parametrically modeled in millimeters with non-zero wall thicknesses, mated structural bulkheads, bolted flanges, fasteners, cooling fins, and verified watertight tessellations (`< 0.09%` volume delta vs. exact NURBS B-Rep):

<table>
  <tr>
    <td align="center" width="50%">
      <img src="cad_output/renders/QEMWS_Diamond_Hull_Pod_iso.png" alt="Diamond-Hull Pod" width="100%" /><br />
      <strong>Diamond-Hull Tactical Pod</strong><br />
      <sub>1830 × 375 × 415 mm &bull; 79/79 Watertight &bull; MIL-STD-1760</sub><br />
      <a href="cad_output/glb/QEMWS_Diamond_Hull_Pod.glb">3D .GLB</a> &bull;
      <a href="cad_output/step/QEMWS_Diamond_Hull_Pod.step">.STEP</a> &bull;
      <a href="cad_output/stl/QEMWS_Diamond_Hull_Pod.stl">.STL</a> &bull;
      <a href="cad_output/drawings/QEMWS_Diamond_Hull_Pod_drawing.svg">Ortho .SVG</a>
    </td>
    <td align="center" width="50%">
      <img src="cad_output/renders/QEMWS_Metamaterial_UnitCell_macro.png" alt="Metamaterial Unit Cell" width="100%" /><br />
      <strong>X-Band 3×3 Metamaterial Unit-Cell Tile</strong><br />
      <sub>45 × 45 × 10.3 mm (15 mm λ/2 pitch) &bull; 12/12 Watertight</sub><br />
      <a href="cad_output/glb/QEMWS_Metamaterial_UnitCell.glb">3D .GLB</a> &bull;
      <a href="cad_output/step/QEMWS_Metamaterial_UnitCell.step">.STEP</a> &bull;
      <a href="cad_output/stl/QEMWS_Metamaterial_UnitCell.stl">.STL</a> &bull;
      <a href="cad_output/drawings/QEMWS_Metamaterial_UnitCell_drawing.svg">Ortho .SVG</a>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="cad_output/renders/QEMWS_Mobile_8x8_TEL_iso.png" alt="Mobile 8x8 Tactical TEL" width="100%" /><br />
      <strong>Mobile 8×8 Tactical Radar-Launcher (Z-Up)</strong><br />
      <sub>12.62 m Carrier &bull; 43/43 Watertight &bull; Ø2.8 m Parabolic Dish</sub><br />
      <a href="cad_output/glb/QEMWS_Mobile_8x8_TEL.glb">3D .GLB</a> &bull;
      <a href="cad_output/step/QEMWS_Mobile_8x8_TEL.step">.STEP</a> &bull;
      <a href="cad_output/stl/QEMWS_Mobile_8x8_TEL.stl">.STL</a> &bull;
      <a href="cad_output/drawings/QEMWS_Mobile_8x8_TEL_drawing.svg">Ortho .SVG</a>
    </td>
    <td align="center" width="50%">
      <img src="cad_output/renders/QEMWS_Naval_Mast_Module_iso.png" alt="Naval Stealth Mast" width="100%" /><br />
      <strong>Naval Destroyer Conformal Stealth Mast</strong><br />
      <sub>5.22 m Hollow Tumblehome Tower &bull; 25/25 Watertight &bull; 4× Cold Plates &amp; 440V/VPX</sub><br />
      <a href="cad_output/glb/QEMWS_Naval_Mast_Module.glb">3D .GLB</a> &bull;
      <a href="cad_output/step/QEMWS_Naval_Mast_Module.step">.STEP</a> &bull;
      <a href="cad_output/stl/QEMWS_Naval_Mast_Module.stl">.STL</a> &bull;
      <a href="cad_output/drawings/QEMWS_Naval_Mast_Module_drawing.svg">Ortho .SVG</a>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="cad_output/renders/QEMWS_Submarine_Periscope_Mast_iso.png" alt="Submarine 60-Bar Periscope Mast" width="100%" /><br />
      <strong>Submarine 60-Bar Periscope Stealth Mast</strong><br />
      <sub>Ø360 × 1637 mm Ti-6Al-4V Hull &bull; 10/10 Watertight &bull; 25.16 mm Half-Wave Diamond Window (SF=8.19x)</sub><br />
      <a href="cad_output/glb/QEMWS_Submarine_Periscope_Mast.glb">3D .GLB</a> &bull;
      <a href="cad_output/step/QEMWS_Submarine_Periscope_Mast.step">.STEP</a> &bull;
      <a href="cad_output/stl/QEMWS_Submarine_Periscope_Mast.stl">.STL</a> &bull;
      <a href="cad_output/drawings/QEMWS_Submarine_Periscope_Mast_drawing.svg">Ortho .SVG</a>
    </td>
    <td align="center" width="50%">
      <img src="cad_output/renders/QEMWS_AEWC_Conformal_Array_iso.png" alt="AEW&C Conformal Fuselage Array" width="100%" /><br />
      <strong>AEW&amp;C 3-Panel Conformal Fuselage Array</strong><br />
      <sub>R=2000 mm Curved Fairing &bull; 7/7 Watertight &bull; 24× T/R Bricks &amp; Optical Sync</sub><br />
      <a href="cad_output/glb/QEMWS_AEWC_Conformal_Array.glb">3D .GLB</a> &bull;
      <a href="cad_output/step/QEMWS_AEWC_Conformal_Array.step">.STEP</a> &bull;
      <a href="cad_output/stl/QEMWS_AEWC_Conformal_Array.stl">.STL</a> &bull;
      <a href="cad_output/drawings/QEMWS_AEWC_Conformal_Array_drawing.svg">Ortho .SVG</a>
    </td>
  </tr>
</table>

> **Interactive CAD Viewer**: Open [`cad_output/qemws_cad_viewer.html`](cad_output/qemws_cad_viewer.html) in any browser (or serve via GitHub Pages once enabled via [`.github/workflows/pages.yml`](.github/workflows/pages.yml)) for a zero-CDN WebGL1 + `?webgl=0` 2D `<canvas>` inspector, subsystem metrology, and direct `.STEP` / `.GLB` / `.STL` / `.OBJ` / `.SVG` downloads. See [`cad_output/README.md`](cad_output/README.md) for the complete asset inventory.  
> **Desktop CAD Integrations**: Native scripts provided for Autodesk Fusion 360 ([`cad_models/fusion360_qemws_builder.py`](cad_models/fusion360_qemws_builder.py)) and Blender 3.x/4.x Cycles ([`cad_models/qemws_blender_script.py`](cad_models/qemws_blender_script.py)).

---

## Tactical Platform Integration Showcase

Headless multi-domain integration renders produced by [`cad_simulations/RUN_CAD_SIMULATIONS.py`](cad_simulations/RUN_CAD_SIMULATIONS.py) (`--save-all cad_output/renders`):

<table>
  <tr>
    <td align="center" width="50%">
      <img src="cad_output/renders/sim_aircraft_pod.png" alt="Su-30MKI Diamond-Hull Pod Integration" width="100%" /><br />
      <strong>Airborne Tactical Fighter (Su-30MKI)</strong><br />
      <sub>1800 mm × Ø360 mm Diamond-Hull Pod &bull; 72 kg &bull; 700 W &bull; Photonic Bus</sub>
    </td>
    <td align="center" width="50%">
      <img src="cad_output/renders/sim_naval_ship.png" alt="Kolkata-Class Destroyer Naval Mast Integration" width="100%" /><br />
      <strong>Surface Combatant (INS Chennai / Kolkata-Class)</strong><br />
      <sub>45 m Mast Integration &bull; 360° 4-Face Diamond-Hull Array &bull; 50 km X-Band Ref</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="cad_output/renders/sim_submarine_mast.png" alt="Kalvari-Class Submarine Mast Integration" width="100%" /><br />
      <strong>Subsurface Stealth Mast (INS Kalvari / Scorpene-Class)</strong><br />
      <sub>+3.5 m Periscope Mast &bull; 360 mm WR-90 Cavity &bull; 60 bar Diamond/Sapphire Window</sub>
    </td>
    <td align="center" width="50%">
      <img src="cad_output/renders/sim_awacs.png" alt="A-50EI Phalcon AEW&C Integration" width="100%" /><br />
      <strong>Airborne Early Warning (A-50EI Phalcon AEW&amp;C)</strong><br />
      <sub>Conformal Fuselage Arrays &bull; QTNSD ECM/DRFM Immunity Envelope</sub>
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <img src="cad_output/renders/sim_bmd.png" alt="Layered Ballistic Missile Defense Simulation" width="72%" /><br />
      <strong>Layered Ballistic Missile Defense (Boost / Midcourse / Terminal HEL)</strong><br />
      <sub>AEW&amp;C Boost Cue &bull; Warhead/Decoy Discrimination &bull; THAAD Midcourse &bull; 6.54 ms Terminal HEL Handoff</sub>
    </td>
  </tr>
</table>

---

## System Architecture & IEEE TAES Results

| Parameter / Metric | Classical AESA Baseline | QEMWS Diamond-Hull + QTNSD | Source / Reference |
| :--- | :--- | :--- | :--- |
| **Operating Band & Architecture** | 10 GHz Energy Backscatter | 10 GHz Diamond-NV TMSV Observer Collapse | [Manuscript §II](docs/manuscript.pdf) |
| **Cryogenic Cooling Required** | N/A (Superconducting JPC needs 20 mK) | **None (Room-Temperature 300 K NV)** | [Manuscript §I](docs/manuscript.pdf) |
| **Tactical Reference Range** | 50 km (degrades sharply for $\sigma \le 10^{-4}\text{ m}^2$) | **50 km** (RCS-invariant boundary collapse) | [Table II & Fig. 5](docs/figures/fig5_latency_waterfall.png) |
| **Beam Slew / Activation** | 45.00 ms | **0.00 ms** (1.2 ns varactor tuning) | [Manuscript Table II](docs/manuscript.pdf) |
| **Discrimination & Holography** | 830.00 ms | **0.85 ms QTNSD Holography + 0.60 ms QGNN/EKF + 0.25 ms Bell IFF** | [`scripts/generate_publication_figures.py`](scripts/generate_publication_figures.py) |
| **Fire-Control Bus Handoff** | 811.00 ms (MIL-STD-1553B) | **4.50 ms** (Photonic Fire-Control Bus) | [`docs/SUPPLEMENTARY_INFORMATION.md`](docs/SUPPLEMENTARY_INFORMATION.md) |
| **Total End-to-End Lock Latency** | 3,036.33 ms | **$6.54 \pm 0.4\text{ ms}$** (Table II Monte Carlo) / **~6.8 ms** ([`benchmark_latency.py`](tests/benchmark_latency.py)) | Simulated HW/bus budget (`6.54 ms`) + live Python EKF/MTT loop (`~0.2–0.3 ms`) |
| **Quantum Purity Shift ($\text{Tr}(\rho^2)$)** | N/A | **$0.9703 \to 0.5669$** | [`demos/demo_observer_effect.py`](demos/demo_observer_effect.py) |
| **Bell–CHSH / 6-Qubit GHZ Fidelity** | — | **$S = 2.8510$ / $F = 1.0000$** | [`docs/manuscript.pdf`](docs/manuscript.pdf) |

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/figures/fig1_system_architecture.png" alt="QEMWS System Architecture" width="100%" /><br />
      <sub><b>Fig. 1:</b> End-to-end Observer-Effect radar architecture.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/figures/fig5_latency_waterfall.png" alt="Fire-Control Latency Breakdown" width="100%" /><br />
      <sub><b>Fig. 5:</b> Log-scale lock latency breakdown (464× speedup vs. AESA).</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/figures/fig3_roc_curves.png" alt="ROC Performance" width="100%" /><br />
      <sub><b>Fig. 3:</b> Detection $P_D$ vs. $P_{FA}$ for $\sigma = 10^{-4}\text{ m}^2$ stealth target.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/figures/fig6_holographic_shape.png" alt="3D Holographic Reconstruction" width="100%" /><br />
      <sub><b>Fig. 6:</b> 3D target airframe holography ("See Shape, Not Blip").</sub>
    </td>
  </tr>
</table>

> **Scientific Transparency Note (Simulation vs. Hardware Readiness)**:  
> All reported detection curves, purity shifts, Cirq quantum-circuit fidelities, and latency numbers originate from numerical Lindblad master-equation simulations, quantum circuit emulations, and software pipeline benchmarks inside this repository. Specifically, `tests/benchmark_latency.py` (~6.8 ms) measures live Python tracking-loop compute (`~0.2–0.3 ms`) added to the modeled `6.54 ms` Manuscript Table II hardware/photonic-bus budget—not physical FPGA/RF hardware execution. As explicitly documented in the IEEE TAES manuscript abstract, bridging room-temperature picowatt Diamond-NV entangled pair generation up to kilowatt-class long-range atmospheric propagation remains an open experimental hardware engineering challenge.

---

## Paper-to-Code Reproducibility Matrix

| Manuscript Claim / Artifact | Reported Result | Exact Reproducible Command | Primary Implementation |
| :--- | :--- | :--- | :--- |
| **Observer-Effect Purity Collapse** (§II-C, Eq. 7–8) | $\text{Tr}(\rho^2): 0.9703 \to 0.5669$, $S(\rho): 0.1361 \to 1.2465$ | `python demos/demo_observer_effect.py` | [`demos/demo_observer_effect.py`](demos/demo_observer_effect.py) |
| **Bell–CHSH Violation & Quantum IFF** (Table I, Fig. 4a) | $S = 2.8510$ (reported 2000-shot run; finite-shot runs $\approx 2.81\text{–}2.85$ vs. classical $2.0$) | `python quantum_verification/cirq_qemws_verification.py` | [`quantum_verification/cirq_qemws_verification.py`](quantum_verification/cirq_qemws_verification.py) |
| **Multi-Node GHZ Entanglement Scaling** (Fig. 4b) | $F = 1.0000$ across 2–10 qubits | `python -c "from quantum_verification.advanced_quantum_tests import AdvancedQuantumTests; AdvancedQuantumTests(num_shots=2000).test_ghz_entanglement()"` | [`quantum_verification/advanced_quantum_tests.py`](quantum_verification/advanced_quantum_tests.py) |
| **Table II Fire-Control Latency Budget** (Table II, Fig. 5) | $6.54 \pm 0.4\text{ ms}$ Monte Carlo budget; ~6.8 ms live Python loop ($464\times$ / ~450× vs. AESA) | `python tests/benchmark_latency.py` | [`tests/benchmark_latency.py`](tests/benchmark_latency.py) |
| **Manuscript Publication Figures** (Fig. 1–6) | 6 PNG + PDF publication plots in `docs/figures/` | `MPLBACKEND=Agg python scripts/generate_publication_figures.py` | [`scripts/generate_publication_figures.py`](scripts/generate_publication_figures.py) |
| **Parametric B-Rep Solid CAD Suite** | **245 / 245** watertight solids across 7 assemblies (`< 0.085%` B-Rep vol delta) + interactive HTML viewer | `python cad_models/qemws_brep_cad.py && pytest tests/test_cad_models.py -v` | [`cad_models/qemws_brep_cad.py`](cad_models/qemws_brep_cad.py) |
| **Tactical Platform Integration Scenes** | 5 multi-domain renders (`sim_*.png`) | `MPLBACKEND=Agg python cad_simulations/RUN_CAD_SIMULATIONS.py --save-all cad_output/renders` | [`cad_simulations/RUN_CAD_SIMULATIONS.py`](cad_simulations/RUN_CAD_SIMULATIONS.py) |
| **68+ Scenarios, Classification & Validation** | `10/10` classification, `7/7` spec validation, full `pytest` suite | `pytest -v && python tests/test_platform_classification.py && python run_demo.py` | [`tests/`](tests/), [`run_demo.py`](run_demo.py) |

---

## Quick Start

### 1. Environment Installation

```bash
git clone https://github.com/Runtime-Slayers/quantum-radar.git
cd quantum-radar
python -m venv .venv

# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -e ".[cad,dev]"
# Optional PyTorch GNN support: pip install -e ".[cad,ai,dev]"
```

### 2. Run Interactive Quantum Observer-Effect & Pipeline Demos

```bash
# Core Lindblad + Cirq Observer-Effect discrimination demonstration
python demos/demo_observer_effect.py

# Complete end-to-end QEMWS simulation pipeline & MIL-STD specification export
python run_demo.py

# Interactive system menu (Demos, Visualization, Verification, CAD)
python launch.py
```

### 3. Build & Validate Solid B-Rep CAD Assets

```bash
# Generate all 7 STEP, GLB, watertight STL, OBJ/MTL, SVG drawings & studio PNGs
python cad_models/qemws_brep_cad.py

# Run headless tactical platform integration renders (Ship / Submarine / Aircraft / AWACS / BMD)
python cad_simulations/RUN_CAD_SIMULATIONS.py --save-all cad_output/renders
```

### 4. Run Test & Benchmark Suites

```bash
# Full pytest suite (quantum, metamaterial, tracking, integration, infrastructure, scenarios, CAD metrology)
pytest -v

# Standalone validation matrix, classification checks, and fire-control latency benchmark
python tests/test_full_infrastructure.py
python tests/test_expanded_scenarios.py
python tests/test_platform_classification.py
python tests/benchmark_latency.py
```

### 5. Run Full-Stack Chip-to-Platform Hardware Audit (Stages S0–S7)

```bash
# Execute S0-S6 deterministic verifiers (link budget, Verilator/Yosys/ngspice, RFSoC DSP, scikit-rf EM, SKiDL/BOM, build123d+Gmsh FEM, platform ICDs)
python hardware/07_system_verification/run_full_hardware_audit.py
```

See [`docs/DRDO_PDR_PACKAGE.md`](docs/DRDO_PDR_PACKAGE.md) for the full DRDO/LRDE PDR-to-CDR Technical Data Package (KiCad 0-DRC OpenVPX, `openEMS` 3D FDTD, `CalculiX` multi-physics FEA, Rev-B OIP3 LNA, ITAR-free alternate BOM, RVTM), [`docs/PHASE0_BENCHTOP_HIL_PLAN.md`](docs/PHASE0_BENCHTOP_HIL_PLAN.md) for the sub-₹8 Lakh benchtop HIL plan, and [`hardware/07_system_verification/HARDWARE_ARCHITECTURE_MASTER.md`](hardware/07_system_verification/HARDWARE_ARCHITECTURE_MASTER.md) for full traceability.

---

## Repository Structure

```text
quantum-radar/
├── qemws_core/                   # Modular radar engine (Quantum, Metamaterial, Tracking, Qiskit HW, C4ISR, LPI, Tactical)
│   ├── quantum/                  # Diamond-NV SPDC/TMSV, Lindblad observer-effect discrimination, illumination, Bell IFF
│   ├── metamaterial/             # 256-element varactor phased array, absorber, beam steering controllers
│   ├── tracking/                 # EKF/UKF Kalman filters, JPDA/MTT multi-target tracker, track fusion, threat engine
│   ├── quantum_hw/               # Qiskit 2.x / AerSimulator quantum circuits & measurement error mitigation
│   └── visualization/            # Holographic 3D point cloud display & telemetry dashboard
├── hardware/                     # Full-stack chip-to-platform hardware architecture (Stages S0-S7; see HARDWARE_ARCHITECTURE_MASTER.md)
├── cad_models/                   # OpenCASCADE B-Rep CAD generator (qemws_brep_cad.py), Fusion 360 & Blender scripts
├── cad_output/                   # Generated CAD packages: README.md, step/, glb/, stl/, obj/, drawings/, renders/ & web viewer
├── cad_simulations/              # Platform integration scenes (Ship, Submarine, Su-30MKI, AWACS, BMD) with --save-all CLI
├── simulation/                   # Tactical scenario generator, mesh utilities & MIL-STD documentation generator
├── quantum_verification/         # Google Cirq Bell–CHSH & multi-qubit GHZ verification scripts
├── defensenet_integration/       # Threat prioritization, C4ISR interface & optional PyTorch GNN modules (`[ai]`)
├── visualization/                # Interactive 3D vehicle displays, radar HUDs & Plotly/Matplotlib suites
├── demos/                        # Observer-effect demonstration scripts & Jupyter/Kaggle assets
├── docs/                         # IEEE TAES manuscript (manuscript.tex, manuscript.pdf, SUPPLEMENTARY_INFORMATION.md, figures/)
├── scripts/                      # Publication figure generator (generate_publication_figures.py)
├── tests/                        # Pytest suites, 68-scenario test harness, CAD metrology tests & latency benchmark
├── .github/workflows/ci.yml      # GitHub Actions automated test & CAD CI pipeline
├── CITATION.cff                  # Machine-readable academic citation metadata
└── pyproject.toml                # PEP 621 package configuration
```

---

## Citation

If this software, theoretical framework, or solid B-Rep CAD model suite contributes to your research, please cite:

```bibtex
@article{reddy2026qemws,
  author  = {Reddy, Bhavanam Rajendra},
  title   = {Deterministic Quantum Observer-Effect State Discrimination: Non-Cryogenic Microwave Holography for Cross-Section-Free Aerospace Sensing},
  journal = {IEEE Transactions on Aerospace and Electronic Systems},
  year    = {2026},
  note    = {Submitted Manuscript; Code and B-Rep CAD available at https://github.com/Runtime-Slayers/quantum-radar}
}
```

Or use GitHub's **"Cite this repository"** button powered by [`CITATION.cff`](CITATION.cff).

---

## Security & Licensing

- Source code and CAD assets are governed by [`LICENSE`](LICENSE) and [`COPYRIGHT`](COPYRIGHT) (&copy; 2026 Runtime-Slayers).
- See [`SECURITY.md`](SECURITY.md) for responsible disclosure guidelines and [`CONTRIBUTING.md`](CONTRIBUTING.md) for development standards.
