# DRDO / IRDE Isolated Hostile CDR Audit — QEMWS v2.1 (Track B) Mode 4 Hardware-to-CDR Closure

**Audit Date:** 2026-12-19  
**Branch:** `feat/qemws-v2b-mode4-cdr-closure`  
**Audit Method:** Isolated raw-artifact inspection (zero author narrative claims). Directly audited raw SystemVerilog sources, `mode4_rtl_closure.json`, `bom_mode4_optics.csv`, `phase0_mode4_optical_bench_bom.csv`, raw CalculiX decks (`*.inp`, `*.dat`, `*.sta`), `calculix_mode4_fea_summary.json`, and `unified_rvtm_v2.json`.  
**Tooling Disclosure:** `NIM_API_KEY_*` environment variables were unset in the execution shell; no fabricated NIM log entries were written to `.qemws_swarm_state/nim_api_audit.jsonl`. This audit was executed directly against raw tool outputs produced by real `verilator 5.020`, `iverilog 12.0`, `yosys 0.33`, `gmsh 4.15.2`, and `ccx 2.21` inside Docker `qemws-eda:sprint1`.

---

## 1. Gate-by-Gate Raw Artifact Verification

| Package | Requirement / Gate | Raw Evidence Checked | Measured Value | Status |
| :--- | :--- | :--- | :--- | :---: |
| **WP 5A** | Verilator `--lint-only -Wall` | `mode4_rtl_closure.json` (4 SV files incl. v1.0 CDC FIFO) | `0` warnings | **PASS** |
| **WP 5A** | Testbench `>= 4` synthetic frames + backpressure | `tb_mode4_optical_top.sv` + `mode4_rtl_closure.json` | `6` frames, `0` mismatches (`253` acc / `138` rej) | **PASS** |
| **WP 5A** | Frame-end latency `< 0.05 ms` @ 250 MHz | `mode4_rtl_closure.json` (`max_frame_end_latency_ns`) | `34.50 ns` (`0.000034 ms`) | **PASS** |
| **WP 5A** | Zero FP cores & 0 comb loops (flattened) | Raw `*.sv` regex + `yosys synth_xilinx -flatten` | `has_fp=False`, `comb_loop_free=True` on all 3 tops | **PASS** |
| **WP 5A** | Combined XCZU49DR headroom & WNS > 0 ns | `mode4_rtl_closure.json` vs `rfsoc_xczu49dr_closure.json` | LUT `25.41%` (`<35%`), DSP `24.39%` (`<30%`), BRAM `1.48%` (`<10%`), WNS `+1.656 ns` (`426.62 MHz`) | **PASS** |
| **WP 5B** | Flight BOM ITAR-free alternate coverage | `bom_mode4_optics.csv` (`18` rows) | `18/18` (`100%`), `$177,310.00`, `125.5 W`, `30.275 kg` | **PASS** |
| **WP 5B** | Phase-0 lab kit `<= INR 8,50,000` | `phase0_mode4_optical_bench_bom.csv` (`10` rows) | `INR 7,95,000` (`$9,540`, `INR 55,000` margin) | **PASS** |
| **WP 5C** | Quadratic `C3D10` (zero `C3D4` shear locking) | Raw `mode4_shock_vib_9g_c3d10.inp` & `mode4_modal_c3d10.inp` | `TYPE=C3D10` present, `TYPE=C3D4` absent | **PASS** |
| **WP 5C** | Dual-zone thermal `+55 °C` (`DC3D10`) | `mode4_thermal_dualzone_p55c.sta` + summary JSON | TPX3 `27.4 °C` (`<=45 °C`), Rb-85 `78.69–80.77 °C` (`80±2 °C`) | **PASS** |
| **WP 5C** | Thermo-elastic defocus `<= 0.5 * DoF` | `calculix_mode4_fea_summary.json` | Invar-36 `12.15 µm` vs `137.5 µm` (`0.5 * DoF_px`) | **PASS** |
| **WP 5C** | First structural mode `f1 >= 120 Hz` | Raw `mode4_modal_c3d10.dat` line 7 | `375.8508 Hz` (`3.13×` margin) | **PASS** |
| **WP 5C** | CaF2 brittle tensile `σ₁` SF `>= 3.0` vs `36 MPa` | `mode4_shock_vib_9g_c3d10.sta` + summary JSON | Worst `σ₁ = 1.376 MPa` (`SF = 26.16×` @ `46.1g` vib; `32.93×` @ `40g` shock) | **PASS** |
| **WP 5C** | 9g maneuver boresight tilt `< 50 µrad` | `calculix_mode4_fea_summary.json` | `3.561 µrad` (`4.86%` of 1 Timepix3 `73.33 µrad` IFOV) | **PASS** |
| **WP 5D** | Unified RVTM | `unified_rvtm_v2.json` | `15 / 15` PASS (`RTM-01..15`) | **PASS** |

---

## 2. Findings & Severity Classification

### Critical Findings
- **None (0 open).**

### Major Findings
- **None (0 open).**

### Minor Findings & Honest CDR-2 Action Items
1. **MIN-01 (Modal Axis / Miles Random Vib Conservatism):** In raw `mode4_modal_c3d10.dat`, Mode 1 (`375.85 Hz`) is primarily X-bending (`part_x = -4.639`), whereas the dominant Y-bending mode is Mode 3 (`704.47 Hz`, `part_y = -1.787`). Re-evaluating Y-axis Miles 3-sigma RMS at `704.47 Hz` (`63.1g` instead of `46.1g`) scales CaF2 `σ₁` linearly to `~1.88 MPa` (`SF ≈ 19.1× >> 3.0×`). Full multi-axis random-response PSD (`*STEADY STATE DYNAMICS`) should be executed at CDR-2.
2. **MIN-02 (Decoupled Thermal vs. Structural Meshes):** `mode4_thermal_dualzone_p55c` (`0.36 × 0.24 m` cold-plate/PEEK/oven slice) and `mode4_shock_vib_9g_c3d10` (`0.75 m` Ti-6Al-4V barrel + CaF2 lens) are separate conformal `DC3D10`/`C3D10` meshes; axial defocus (`12.15 µm` Invar-36) uses the CalculiX mean chassis temperature (`33.5 °C`, `ΔT = +13.5 K`). Wave-optics Rayleigh DoF (`5.41 µm` @ `432.5 nm, F/2.5`) still requires a `±50 µm` active piezo fine-focus stage if diffraction-limited imaging is desired.
3. **MIN-03 (Secondary Optical Loads Outside Cold-Plate Slice):** The `95.0 W` thermal FEA loads cover `L_UV355` (`45 W`), `CAM_TPX3`+`TEC_TPX3` (`35 W`), and `OVEN_RB` (`15 W` rated; `3.08 W` steady-state PID duty at `+55 °C`). The remaining `30.5 W` in `bom_mode4_optics.csv` (`L_ECDL780` `8.5 W`, `L_ECDL480` `18 W`, `OPT_EXP` `2.5 W`, `HARN_OPT` `1.5 W`) are mounted on the secondary avionics/pump bay cold plate and must be integrated into the full pod thermal deck at CDR-2.
4. **MIN-04 (Yosys Static Timing vs. Vivado Post-PnR):** `mode4_optical_top` timing (`WNS = +1.656 ns`, `Fmax = 426.62 MHz`) is derived from flattened Yosys `synth_xilinx` netlist DAG analysis with calibrated UltraScale+ `-2` delays. Actual routed net delay closure in AMD Vivado remains mandatory before XCZU49DR bitstream generation.
5. **MIN-05 (Barrel-vs-BOM Mass Delta):** Unpocketed `5 mm` Ti-6Al-4V cylinder + CaF2 + rear payload sums to `31.12 kg` vs. `30.275 kg` in `bom_mode4_optics.csv` (`+2.8%`). Pocketed rib-stiffening should bring the barrel below `7 kg` matching `BARREL_TI`.
6. **MIN-06 (Empirical Coupon Fluorimetry & Outdoor Demo Pending):** As disclosed in `QEMWS_V2_FLUORESCENCE_LENS_SPEC.md`, Mode 4 remains **TRL 4–5** until the `INR 7,95,000` Phase-0 benchtop kit empirically validates RAM vs. bare-Al Stokes fluorescence yields.

---

## 3. Final Audit Verdict

**`VERDICT: PASS`** (`0` Critical, `0` Major, `6` Minor CDR-2 tracking items; `15/15` RVTM requirements verified against raw tool outputs).
