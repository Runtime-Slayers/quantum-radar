<div align="center">

# QEMWS — Quantum Electromagnetic Metamaterial Warfare System

**Deterministic Quantum Observer-Effect State Discrimination & Non-Cryogenic X-Band Holographic Radar**  
*Parametric OpenCASCADE B-Rep CAD Suite &bull; IEEE TAES Manuscript &bull; Google Cirq &amp; Qiskit Verification*

[![CI](https://img.shields.io/github/actions/workflow/status/Runtime-Slayers/quantum-radar/ci.yml?label=CI%20Tests&logo=github)](.github/workflows/ci.yml)
[![Security](https://img.shields.io/github/actions/workflow/status/Runtime-Slayers/quantum-radar/security.yml?label=Security%20CI&logo=github)](.github/workflows/security.yml)
[![DRDO PDR Audit](https://img.shields.io/badge/DRDO%20PDR%20Audit-VERDICT%3A%20PASS-16a34a)](hardware/pdr_evidence/sprint4/DRDO_HOSTILE_PDR_AUDIT_FINAL.md)
[![RVTM](https://img.shields.io/badge/RVTM-11%2F11%20PASS-0ea5e9)](hardware/pdr_evidence/sprint4/final_rvtm.json)
[![CAD](https://img.shields.io/badge/CAD-7%2F7%20Assemblies%20%7C%200%2F0%20Collisions-00b4d8)](hardware/pdr_evidence/sprint1/cad_zero_collision_audit.json)
[![KiCad DRC](https://img.shields.io/badge/KiCad%207.0.11-0%20DRC%20Errors-2563eb)](hardware/pdr_evidence/sprint3/fab/kicad_drc_fab_summary.json)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-3776ab?logo=python&logoColor=white)](pyproject.toml)
[![Manuscript](https://img.shields.io/badge/IEEE%20TAES-Manuscript-b91c1c)](docs/MANUSCRIPT_QUANTUM_RADAR_Q1.md)
[![License](https://img.shields.io/badge/License-Research%20%26%20Educational-slate)](LICENSE)

<p>
  <a href="#chip-to-platform-architecture">Architecture</a> &bull;
  <a href="#key-highlights">Key Highlights</a> &bull;
  <a href="cad_output/qemws_cad_viewer.html">Interactive 3D Viewer</a> &bull;
  <a href="#solid-b-rep-cad-showcase">Solid B-Rep CAD</a> &bull;
  <a href="#hardware-pcb-rf-em--fea-evidence">Hardware Evidence</a> &bull;
  <a href="#tactical-platform-integration-showcase">Tactical Platforms</a> &bull;
  <a href="#system-architecture--ieee-taes-results">IEEE TAES Results</a> &bull;
  <a href="#quick-start">Quick Start</a>
</p>

<img src="cad_output/renders/QEMWS_Diamond_Hull_Pod_Cutaway_cutaway.png" alt="QEMWS Diamond-Hull Pod Internal B-Rep Cutaway" width="92%" />

*225° OpenCASCADE B-Rep cutaway of the 1800 mm × Ø360 mm QEMWS Diamond-Hull Tactical Pod exposing the 256-cell X-band varactor metasurface, 532 nm optical pump, WR-90 Diamond-NV cavity, mu-metal idler delay spool, Timepix3 focal-plane sensor, and VITA 48.2 OpenVPX RFSoC carrier.*

</div>

---

## Chip-to-Platform Architecture

```mermaid
flowchart LR
    subgraph Quantum["Quantum & EW Front-End"]
        NV["300 K Diamond-NV Source\n532 nm Pump • 0.2544 T Bias"]
        RYD["Rydberg Passive ESM\n1–40 GHz Cueing"]
        MS["15 mm Rev-B Metasurface\n2-Bit + Varactor 360° • 19.18 dB X-Pol"]
    end

    subgraph RF["X-Band RF & PCB (RO4350B / FR408HR)"]
        LNA["PIN Limiter + Cascode LNA\nS21 30.55 dB • NF 1.14 dB • OIP3 +24.23 dBm"]
        PCB["12-Layer SOSA / OpenVPX 3U\nKiCad 0-DRC • 24 Gerbers/Board • PDN 0.97 mΩ"]
    end

    subgraph DSP["XCZU49DR RFSoC Digital Core (250 MHz PL)"]
        CDC["RFDC + AXI4-Stream CDC\nIBIT Loopback Mux"]
        BF["Polyphase + 256-Ch Beamformer\n25.24% LUT • 24.20% DSP48E2"]
        CFAR["2D OS-CFAR + IMM-EKF\nQTNSD Correlator • 16.50 µs PL"]
    end

    subgraph Platforms["Multi-Domain Platforms (7/7 CAD • 0/0 Collisions)"]
        AIR["Air: Su-30MKI Pod (72 kg)\n& AEW&C Conformal Array"]
        SEA["Sea: Naval 4-Face Mast\n& 60-Bar Sub Mast (25.16 mm Diamond)"]
        LND["Land: 8×8 Mobile TEL\nMIL-STD-810H / 461G / 704F"]
    end

    NV --> MS --> LNA --> PCB --> CDC --> BF --> CFAR
    RYD --> CDC
    CFAR --> AIR & SEA & LND
```

| Metric | Verified Value | Gate / Spec | Evidence Artifact |
| :--- | :--- | :--- | :--- |
| **DRDO PDR-to-CDR Final Audit** | **`VERDICT: PASS`** (Rounds 1–3) | `0` Critical, `0` Major open | [DRDO_HOSTILE_PDR_AUDIT_FINAL.md](hardware/pdr_evidence/sprint4/DRDO_HOSTILE_PDR_AUDIT_FINAL.md) |
| **B-Rep Solid CAD Suite** | **`7/7` assemblies • `245/245` watertight** | `0` open shells, `0` collisions | [cad_zero_collision_audit.json](hardware/pdr_evidence/sprint1/cad_zero_collision_audit.json) |
| **SOSA / OpenVPX 12L KiCad PCBs** | **`0` DRC • `0` unconn • `24` Gerbers/board** | `2.318 mm ENIG` RO4350B+FR408HR | [kicad_drc_fab_summary.json](hardware/pdr_evidence/sprint3/fab/kicad_drc_fab_summary.json) |
| **Rev-B X-Band LNA + Limiter** | **`OIP3 +24.23 dBm` • `NF 1.1404 dB`** | `S11 <= -11.348 dB` (8–12 GHz) | [lna_revb_report.json](hardware/pdr_evidence/sprint3/rf/lna_revb_report.json) |
| **Rev-B `openEMS` 3D FDTD** | **`S_dd11 -11.23 dB` • `19.18 dB` X-pol** | `360°` (`8.23°` max gap), `0` viol. | [fdtd_revb_cell_report.json](hardware/pdr_evidence/sprint3/rf/fdtd_revb_cell_report.json) |
| **CalculiX `ccx 2.21` 3D FEA** | **`Tj 78.46 °C` • `sigma_1 SF 8.19x` • `λ1 32.56x`** | `f1 457.94 Hz`, `40g` lug `SF 7.51x` | [calculix_fea_summary.json](hardware/pdr_evidence/sprint4/calculix/calculix_fea_summary.json) |
| **Master BOM & Phase-0 HIL** | **`$39,945.70` (`700.0 W` / `72.000 kg`)** | Phase-0 HIL **`₹6,11,000` (`$7,331`)** | [bom_complete.csv](hardware/04_pcb_electronics/bom_complete.csv) &bull; [PHASE0_BENCHTOP_HIL_PLAN.md](docs/PHASE0_BENCHTOP_HIL_PLAN.md) |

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

## Hardware, PCB, RF, EM & FEA Evidence

Real open-source solver outputs generated inside Docker `qemws-eda:sprint1` (`kicad-cli 7.0.11`, `openEMS 0.37.0`, `CalculiX ccx 2.21`, `ngspice-42`, `yosys 0.33`, `verilator 5.020`, `gmsh`). Full traceability in [`docs/DRDO_PDR_PACKAGE.md`](docs/DRDO_PDR_PACKAGE.md) and [`hardware/pdr_evidence/sprint4/final_rvtm.json`](hardware/pdr_evidence/sprint4/final_rvtm.json) (**`11/11 PASS`**).

<table>
  <tr>
    <td align="center" width="50%">
      <img src="hardware/pdr_evidence/sprint3/fab/openvpx_pcb_layouts.png" alt="12-Layer SOSA OpenVPX KiCad PCB Layouts" width="100%" /><br />
      <strong>12-Layer SOSA / OpenVPX 3U Routed PCBs</strong><br />
      <sub>KiCad 7.0.11 &bull; 0 DRC / 0 Unconn &bull; 24 Gerbers+Drill/Board &bull; 2.318 mm ENIG</sub>
    </td>
    <td align="center" width="50%">
      <img src="hardware/pdr_evidence/sprint3/fab/pdn_emi_verification.png" alt="PDN Impedance and MIL-STD-461G EMI Verification" width="100%" /><br />
      <strong>0.85 V PDN &amp; MIL-STD-461G EMI / CE102</strong><br />
      <sub>Z<sub>max</sub> = 0.9715 m&Omega; &bull; 5 ns Droop 11.112 mV &bull; SE &ge; 112.33 dB</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="hardware/pdr_evidence/sprint3/rf/lna_revb_limiter_plots.png" alt="Rev-B X-Band LNA and +40 dBm PIN Limiter Plots" width="100%" /><br />
      <strong>Rev-B X-Band LNA + +40 dBm PIN Limiter</strong><br />
      <sub>ngspice-42 &bull; S21 30.55 dB &bull; S11 &le; &minus;11.35 dB (8–12 GHz) &bull; OIP3 +24.23 dBm</sub>
    </td>
    <td align="center" width="50%">
      <img src="hardware/pdr_evidence/sprint3/rf/fdtd_revb_unit_cell_plots.png" alt="Rev-B openEMS 3D FDTD Differential Unit Cell" width="100%" /><br />
      <strong>Rev-B <code>openEMS</code> 3D FDTD Differential Unit Cell</strong><br />
      <sub>S<sub>dd11</sub> &minus;11.23 dB &bull; D<sub>max</sub> 7.62 dBi &bull; 19.18 dB X-Pol &bull; 360° (8.23° gap)</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="hardware/pdr_evidence/sprint4/calculix/calculix_thermal_700w_contours.png" alt="CalculiX 700W 3D Thermal Contours" width="100%" /><br />
      <strong>CalculiX <code>ccx 2.21</code> Discrete 700 W Thermal FEA</strong><br />
      <sub>Max T<sub>j</sub> = 78.46 °C (+55 °C amb &amp; 600 s transient, &lt; 85 °C limit)</sub>
    </td>
    <td align="center" width="50%">
      <img src="hardware/pdr_evidence/sprint4/calculix/calculix_subsea_structural_contours.png" alt="CalculiX C3D10 60-Bar Subsea Structural and Buckling Contours" width="100%" /><br />
      <strong>CalculiX <code>C3D10</code> 60-Bar Subsea &amp; Pod Dynamics</strong><br />
      <sub>25.16 mm Diamond &sigma;<sub>1</sub> SF = 8.19&times; &bull; Ti Hull &lambda;<sub>1</sub> = 32.56&times; &bull; Pod f<sub>1</sub> = 457.94 Hz</sub>
    </td>
  </tr>
</table>

<details>
<summary><b>Expand Additional Sprint 1 &amp; Sprint 2 Evidence (EW / STAP / CFAR, 3×3 Subarray FDTD, RFSoC Waveforms)</b></summary>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="hardware/pdr_evidence/sprint1/roc_curves_ew.png" alt="EW ROC Curves under Jamming and DRFM" width="100%" /><br />
      <sub><b>Sprint 1C:</b> Monte Carlo ROC under +10/+20/+30 dB J/S jamming &amp; DRFM</sub>
    </td>
    <td align="center" width="50%">
      <img src="hardware/pdr_evidence/sprint1/stap_cfar_imm_diagnostics.png" alt="STAP, 2D OS-CFAR and IMM-EKF Diagnostics" width="100%" /><br />
      <sub><b>Sprint 1C:</b> STAP clutter suppression, 2D OS-CFAR &amp; IMM-EKF tracking</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="hardware/pdr_evidence/sprint2/em/fdtd_subarray_coupling_arc.png" alt="openEMS 3x3 Coupled Subarray Active Reflection" width="100%" /><br />
      <sub><b>Sprint 2A:</b> 3×3 coupled subarray mutual coupling &amp; active S<sub>11</sub> to ±60°</sub>
    </td>
    <td align="center" width="50%">
      <img src="hardware/pdr_evidence/sprint2/rtl/rfsoc_top_waveforms.png" alt="XCZU49DR RFSoC Integrated RTL Waveforms" width="100%" /><br />
      <sub><b>Sprint 2B:</b> <code>rfsoc_top_wrapper</code> AXI4-Stream backpressure &amp; IBIT waveforms</sub>
    </td>
  </tr>
</table>

</details>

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
| **Operating Band & Architecture** | 10 GHz Energy Backscatter | 10 GHz Diamond-NV TMSV Observer Collapse | [Manuscript §II](docs/MANUSCRIPT_QUANTUM_RADAR_Q1.md) |
| **Cryogenic Cooling Required** | N/A (Superconducting JPC needs 20 mK) | **None (Room-Temperature 300 K NV)** | [Manuscript §I](docs/MANUSCRIPT_QUANTUM_RADAR_Q1.md) |
| **Tactical Reference Range** | 50 km (degrades sharply for $\sigma \le 10^{-4}\text{ m}^2$) | **50 km** (RCS-invariant boundary collapse) | [Table II & Fig. 5](docs/figures/fig5_latency_waterfall.png) |
| **Beam Slew / Activation** | 45.00 ms | **0.00 ms** (1.2 ns varactor tuning) | [Manuscript Table II](docs/MANUSCRIPT_QUANTUM_RADAR_Q1.md) |
| **Discrimination & Holography** | 830.00 ms | **0.85 ms QTNSD Holography + 0.60 ms QGNN/EKF + 0.25 ms Bell IFF** | [`scripts/generate_publication_figures.py`](scripts/generate_publication_figures.py) |
| **Fire-Control Bus Handoff** | 811.00 ms (MIL-STD-1553B) | **4.50 ms** (Photonic Fire-Control Bus) | [`docs/SUPPLEMENTARY_INFORMATION.md`](docs/SUPPLEMENTARY_INFORMATION.md) |
| **Total End-to-End Lock Latency** | 3,036.33 ms | **$6.54 \pm 0.4\text{ ms}$** (Table II Monte Carlo) / **~6.8 ms** ([`benchmark_latency.py`](tests/benchmark_latency.py)) | Simulated HW/bus budget (`6.54 ms`) + live Python EKF/MTT loop (`~0.2–0.3 ms`) |
| **Quantum Purity Shift ($\text{Tr}(\rho^2)$)** | N/A | **$0.9703 \to 0.5669$** | [`demos/demo_observer_effect.py`](demos/demo_observer_effect.py) |
| **Bell–CHSH / 6-Qubit GHZ Fidelity** | — | **$S = 2.8510$ / $F = 1.0000$** | [`docs/MANUSCRIPT_QUANTUM_RADAR_Q1.md`](docs/MANUSCRIPT_QUANTUM_RADAR_Q1.md) |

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

### 5. Run Full-Stack Chip-to-Platform Hardware Audit &amp; Real-Solver Docker Suite

```bash
# Run full S0-S7 + Sprint 1-4 audit inside the real-solver Docker image
docker run --rm -e OMP_NUM_THREADS=2 -v "${PWD}:/workspace" -w /workspace qemws-eda:sprint1 \
  python3 hardware/07_system_verification/run_full_hardware_audit.py

# Hardware pytest suite (40 tests: link budget, silicon, RFSoC, EM, PCB/PDN/BOM, CalculiX FEA)
docker run --rm -e OMP_NUM_THREADS=2 -v "${PWD}:/workspace" -w /workspace qemws-eda:sprint1 \
  pytest -q hardware/
```

See [`docs/DRDO_PDR_PACKAGE.md`](docs/DRDO_PDR_PACKAGE.md) for the full DRDO/LRDE PDR-to-CDR Technical Data Package, [`hardware/pdr_evidence/sprint4/DRDO_HOSTILE_PDR_AUDIT_FINAL.md`](hardware/pdr_evidence/sprint4/DRDO_HOSTILE_PDR_AUDIT_FINAL.md) for the 3-round isolated audit (`VERDICT: PASS`), [`docs/PHASE0_BENCHTOP_HIL_PLAN.md`](docs/PHASE0_BENCHTOP_HIL_PLAN.md) for the sub-₹8 Lakh benchtop HIL plan, and [`hardware/07_system_verification/HARDWARE_ARCHITECTURE_MASTER.md`](hardware/07_system_verification/HARDWARE_ARCHITECTURE_MASTER.md) for full traceability.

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
├── hardware/                     # Full-stack chip-to-platform hardware architecture (S0–S7 & Sprints 1–4)
│   ├── 00_physics_budget/        # Dual-mode physics lock, link budget & raw IQ EW/STAP/CFAR simulator
│   ├── 01_silicon_asic/          # QTNSD correlator RTL, ngspice X-band LNA/mixer/varactor & Rev-B limiter
│   ├── 02_fpga_rfsoc/            # XCZU49DR RFSoC wrapper, AXI4-Stream CDC FIFO, beamformer, OS-CFAR, EKF
│   ├── 03_metamaterial_em/       # openEMS 3D FDTD unit cell, 3×3 array, subsea window & Rev-B diff. feed
│   ├── 04_pcb_electronics/       # Routed 12L KiCad OpenVPX PCBs, PDN/EMI, ITAR-free BOM & Phase-0 HIL BOM
│   ├── 05_internal_cad_thermal/  # CalculiX ccx 2.21 thermal, 60-bar C3D10 subsea & 810H shock/vib FEA
│   ├── 06_platform_integration/  # Air/Sea/Land ICDs and qualification matrices
│   ├── 07_system_verification/   # Master audit runner, RVTM builder & hardware architecture doc
│   └── pdr_evidence/             # Generated Gerbers, .dat/.frd, Touchstone, plots, SBOM & audit verdicts
├── docker/                       # Dockerfile.qemws-eda (openEMS, CalculiX, KiCad, ngspice, Yosys, Verilator)
├── cad_models/                   # OpenCASCADE B-Rep CAD generator (qemws_brep_cad.py), Fusion 360 & Blender scripts
├── cad_output/                   # Generated CAD packages: README.md, step/, glb/, stl/, obj/, drawings/, renders/ & viewer
├── cad_simulations/              # Platform integration scenes (Ship, Submarine, Su-30MKI, AWACS, BMD) with --save-all CLI
├── simulation/                   # Tactical scenario generator, mesh utilities & MIL-STD documentation generator
├── quantum_verification/         # Google Cirq Bell–CHSH & multi-qubit GHZ verification scripts
├── defensenet_integration/       # Threat prioritization, C4ISR interface & optional PyTorch GNN modules (`[ai]`)
├── visualization/                # Interactive 3D vehicle displays, radar HUDs & Plotly/Matplotlib suites
├── demos/                        # Observer-effect demonstration scripts & Jupyter/Kaggle assets
├── docs/                         # IEEE TAES manuscript, DRDO_PDR_PACKAGE.md, PHASE0_BENCHTOP_HIL_PLAN.md & figures/
├── scripts/                      # Zero-collision CAD audit, GitHub protection, real-solver checks & plot scripts
├── tests/                        # Pytest suites, 68-scenario test harness, CAD metrology tests & latency benchmark
├── .github/workflows/            # ci.yml, security.yml (CodeQL/Gitleaks/Bandit/pip-audit) & pages.yml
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
