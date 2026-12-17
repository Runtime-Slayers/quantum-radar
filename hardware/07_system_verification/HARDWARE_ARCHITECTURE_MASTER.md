# QEMWS Chip-to-Platform Hardware Architecture Master Specification

This document provides full end-to-end engineering traceability across **Stages S0–S7** inside `hardware/`, transforming `Runtime-Slayers/quantum-radar` from an outer-shell B-Rep CAD & algorithm simulator into a physically grounded, tool-verified chip-to-platform architecture covering **Air**, **Sea (Surface & 60-Bar Subsurface)**, and **Land (8×8 Mobile TEL)**.

---

## 1. Non-Negotiable Physics & TRL Boundaries

- **No-Signaling Theorem Compliance `[VERIFIED]`**: `hardware/00_physics_budget/link_budget.py` verifies numerically ($\|\Delta \rho_I\|_F = 2.58\times 10^{-26}$) that local target boundary channels acting on the outgoing signal mode $S$ cannot alter the reduced state $\rho_I = \text{Tr}_S(\rho_{SI})$ of the retained idler. All quantum detection requires joint measurement (OPA / Phase-Conjugate / QTNSD correlator) on returning signal photons subject to two-way $R^4$ path loss.
- **Hybrid Cued Architecture `[CALCULATED]`**: At $10.0\text{ GHz}$ and $300\text{ K}$, Bose–Einstein thermal noise is $N_B = 624.60\text{ photons/mode}$. Gaussian TMSV Quantum Illumination yields $+5.99\text{ dB}$ ($3.98\times$) exact Chernoff exponent advantage at $N_S = 10^{-5}$ (converging to $+6.02\text{ dB}$), while a **TRL 6–8 100 W avg / 400 W peak X-band GaN AESA** (256 elements, $27.51\text{ dBi}$) closes the 25 km single-CPI ($+14.60\text{ dB}$ SNR) and 50 km coherent-dwell radar links.
- **Path A (300 K Diamond-NV) vs. Path B (Cryo JPA/TWPA) `[CALCULATED]`**:
  - **Path A (Selected for Pod/Mobile)**: $D = 2.87\text{ GHz}$, $B_0 = 0.2544\text{ T}$ SmCo + Helmholtz trim, $532\text{ nm}$ pump ($50\text{ W}$ opt / $140\text{ W}$ elec), $+4.2\text{ kg}$ front-end penalty, TRL 3–4 quantum microwave transduction paired with TRL 6–8 RF/FPGA hardware.
  - **Path B (Cryogenic Alternative)**: $4\text{ K}$ pulse-tube + $50\text{ mK}$ ADR ($N_B < 10^{-3}$), $450\text{ W}$ cryo power, $+27.0\text{ kg}$, $30\text{ min}$ cooldown — unsuitable for the $72\text{ kg}$ tactical fighter pod.

---

## 2. Stage-by-Stage Traceability & Deterministic Verification

| Stage | Directory | Primary Tools Executed | Verified Key Metrics |
|---|---|---|---|
| **S0** Physics & Link Budget | [`hardware/00_physics_budget/`](../00_physics_budget/) | `pytest`, `scipy` | $N_B=624.60$, $T_{\text{sys}}=395.70\text{ K}$ ($\text{NF}_{\text{rx}}=2.67\text{ dB}$), QCB $+5.99\text{ dB}$, $700.0\text{ W}$ budget |
| **S1** Silicon ASIC & MMIC | [`hardware/01_silicon_asic/`](../01_silicon_asic/) | `verilator`, `yosys`, `iverilog`, `ngspice-47` | `qtnsd_correlator`: 0 lint warnings, 14,536 Yosys cells, OpenLane2 Sky130/GF180; LNA $S_{21}=25.77\text{ dB}$, $S_{11}=-10.67\text{ dB}$, $\text{NF}=1.19\text{ dB}$ (290 K IEEE), $\text{IIP3}=-22.19\text{ dBm}$, $\text{OIP3}=+3.29\text{ dBm}$; Mixer $+24.02\text{ dB}$ conv gain; Varactor driver $1.0\text{–}20.0\text{ V}$ ($134.7\text{ dB}$ RF choke iso) |
| **S2** RFSoC / FPGA DSP | [`hardware/02_fpga_rfsoc/`](../02_fpga_rfsoc/) | `verilator`, `iverilog`, Python Golden | Bit-exact match on 256-ch beamformer, 4-ch polyphase channelizer, CA/OS-CFAR (with multi-target masking test), EKF IF; PL fabric latency **$16.50\ \mu\text{s}$** vs. modeled $6.54\text{ ms}$ total lock |
| **S3** Metamaterial EM | [`hardware/03_metamaterial_em/`](../03_metamaterial_em/) | `scikit-rf`, `scipy` | $15\text{ mm}$ cell $S_{11}(10\text{ GHz}) = -33.45\text{ dB}$ (with $R_s=1.2\,\Omega, L_p=0.18\text{ nH}$), $292.0^\circ$ phase span; WR-90 $S_{11} \le -28.5\text{ dB}$; 16×16 Taylor SLL $-30.2\text{ dB}$ broadside / $-18.3\text{ dB}$ at $\pm 60^\circ$, zero grating lobes |
| **S4** PCB, Power & BOM | [`hardware/04_pcb_electronics/`](../04_pcb_electronics/) | `skidl`, `scikit-rf` (`MLine`) | 4 ERC-clean KiCad `.net` netlists; 12L Rogers RO4350B ($2.318\text{ mm}$) microstrip **$50.075\,\Omega$** at $10\text{ GHz}$; $700.0\text{ W}$ tree (28 VDC / 440 VAC / 24 VDC); real-MPN BOM (`QPA1111`, `HMC521ALC4`, `DCM3623T50`, `LTM4644IY`) |
| **S5** Internal CAD & Thermal | [`hardware/05_internal_cad_thermal/`](../05_internal_cad_thermal/) | `build123d`, `trimesh`, `gmsh`, `scipy.sparse` | 100% watertight B-Rep internals for Pod, Naval Mast, Sub Mast, 8×8 TEL (`<0.1%` mesh delta, zero wall piercing, zero Boolean B-Rep collisions); localized-footprint 3D Gmsh FEM (4,367 tets, Cu cold plate) under $700\text{ W}$ at $+55^\circ\text{C}$ -> **$\max T_J = 81.17^\circ\text{C} < 85^\circ\text{C}$** |
| **S6** Multi-Domain ICDs | [`hardware/06_platform_integration/`](../06_platform_integration/) | `validate_platform_icds.py` | Air Pod $72.0\text{ kg}$ & 9g lug $\text{SF}=21.43$; AEW&C 3-face White-Rabbit sync; Naval 440V/IP67/901E; Sub **60-bar** Ti hull $\text{SF}=21.04$ & Diamond/Sapphire window $\text{SF}=5.36$ clamped ($3.24$ SS); Land 8×8 IP66/810H |
| **S7** System Audit | [`hardware/07_system_verification/`](../07_system_verification/) | `run_full_hardware_audit.py` | End-to-end execution + cross-stage consistency lock |

---

## 3. Cross-Stage Single Source of Truth

- **Prime Power**: $700.0\text{ W}$ (`260 W` RF AESA + `140 W` 532 nm Pump + `25 W` Helmholtz Trim + `115 W` XCZU49DR RFSoC + `35 W` Photonic Bus/Timepix3 + `55 W` Coolant Pump + `70 W` DC-DC Conversion Loss).
- **Center Frequency & Lattice**: $10.000\text{ GHz}$ X-band, $15.0\text{ mm}$ ($\approx 0.5003\,\lambda_0$) element pitch, 16×16 = 256 elements.
- **Thermal Limit**: $\max T_J = 81.17^\circ\text{C} < 85.0^\circ\text{C}$ at $+55^\circ\text{C}$ MIL-STD ambient.
