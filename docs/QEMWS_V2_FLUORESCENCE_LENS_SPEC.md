# QEMWS v2 Specification — Mode 4: Optical Fluorescence-Lens Imaging & Aircraft CAD Matcher

**System**: Quantum Electromagnetic Metamaterial Warfare System (QEMWS v2)  
**Branch**: `feat/qemws-v2-fluorescence-lens` | **Base Release**: `main @ 51af952` (v1.0 PDR, `11/11` RVTM PASS)  
**Audience**: DRDO (LRDE Radar, IRDE Electro-Optics, DLRL EW, ADA Airborne) Architecture Review Board  
**Status**: Mode 4 Analytical, QuTiP Lindblad OBE, Monte Carlo Imaging & OpenCASCADE B-Rep CAD Complete

---

## 1. Hard Physics Law & Zero-RF-Receiver Principle

Mode 4 strictly obeys the **No-Signaling Theorem** and conservation of energy:
- **Zero "zero-returning-photon" or instantaneous collapse claims.** Every Mode 4 measurement requires physical electromagnetic quanta (Stokes-shifted UV/optical fluorescence photons in Channel 4A, or incoming RF/mmWave E-fields in Channel 4B) propagating from the target to the lens aperture.
- **Zero Electronic RF Receiver in Mode 4.** Mode 4 contains **no LNA, no RF mixer, and no RF ADC**. The `300 mm F/2.5 CaF2/PTFE` lens + `Rb-85` Rydberg vapor sheet + `Timepix3` focal plane directly convert returning UV-LIF fluorescence OR incoming RF/mmWave fields into a 2D optical fluorescence image.
- **Stealth-Defeating Mechanism (Model Output).** Radar-Absorbing Material (RAM) polymer/epoxy/ferrite binders absorb GHz microwaves and, in the simulator's assumed UV-LIF signature model (`absorptivity_355nm = 0.88`), also absorb `355 nm` UV excitation and re-emit broadband Stokes-shifted fluorescence (`390–550 nm`, modeled Band-1 effective yield `1.647 × 10^-4`). This yields a modeled **`29.33×` contrast** in Band 1 over bare Al/Ti native oxide (`5.616 × 10^-6`); both yields are analytical model parameters pending empirical coupon fluorimetry, not measured coating properties.

---

## 2. Four-Mode QEMWS Architecture Table

| Mode | Subsystem | Band / Physics | Electronic RF Rx? | Operating Envelope | Weather Tolerance | Primary Role | Honest TRL |
| :--- | :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **Mode 1** | v1.0 X-Band AESA / LPI | `10.0 GHz` GaN/GaAs + `15 mm` Rev-B Metasurface | Yes (`QPA2609` + `XCZU49DR`) | `50–150 km` (RCS-dependent) | All-weather (rain/cloud) | Long-range detection, track cueing & fire-control | **TRL 6–8** |
| **Mode 2** | v1.0 Rydberg Passive ESM | `1–40 GHz` Cs/Rb Rydberg vapor (passive RF cue) | Minimal optical readout | Passive horizon / LPI | All-weather | Passive emitter DF, HPM/EMP burnout-immune EW | **TRL 4–5** |
| **Mode 3** | v1.0 Quantum Illumination | `10.0 GHz` 300 K Diamond-NV SPDC/TMSV (`+5.99 dB` QCB) | Yes (joint correlator) | High-clutter `N_B = 624.6` | All-weather | Low-observable target confirmation in thermal noise | **TRL 3–4** |
| **Mode 4A** | **v2 Active UV-LIF Lens** | `355 nm` Nd:YAG Tx → `400–465 / 485–560 nm` LIF → `Timepix3` | **No (Zero RF Rx)** | `1–16 km` clear elevated air; `1–7 km` sfc 23 km vis | Clear air / light haze (`0 km` heavy cloud) | High-res RAM-vs-metal & exhaust silhouette ID | **TRL 4–5** |
| **Mode 4B** | **v2 Rydberg Fluorescence Lens** | `300 mm` PTFE RF lens → `Rb-85` sheet (`780/480 nm`) → `Timepix3` | **No (Zero RF Rx)** | AoA/bearing (Airy-limited) | All-weather (RF penetrates cloud) | All-weather RF-to-optical bearing & E-field imaging | **TRL 4** |

> **Honest TRL Assessment (Mode 4):** **TRL 4–5** (component/subsystem physics verified in simulation — `QuTiP 5.4.0`, `SciPy`, `build123d 0.14.0` OpenCASCADE — with commercial Nd:YAG 355 nm, CaF2 optics, Rb-85 cells, and Timepix3 detectors available COTS; end-to-end outdoor atmospheric range demonstration remains a Phase-1/CDR field gate).

---

## 3. All-Weather Handoff Logic (Modes 1–3 ↔ Mode 4)

```text
Long-Range Search (50–150 km, All-Weather)
   └─► Modes 1 / 2 / 3 establish track cue (Az, El, Range R ± 1 m)
          ├─► Atmospheric visibility check (cloud deck / Beer-Lambert beta_355)
          │     ├─► Clear Air (Elevated slant <= 16 km; Surface 23 km vis <= 7 km)
          │     │     └─► Handoff Az/El/R to Mode 4A (355 nm UV-LIF, 6.24 ns matched TDC gate)
          │     │           ├─► Target SNR >= 5 & |pitch| <= 60° from planform
          │     │           │     └─► Mode 4C CAD Matcher: 5-class ID (85.5% @ 5–15 km, 96.0% @ 5–10 km)
          │     │           └─► Low SNR / R > 16 km / |pitch| > 60°
          │     │                 └─► Flag low-confidence; maintain Modes 1–3 primary track
          │     └─► Haze (> 4 km) / Heavy Cloud (0.1 km vis -> 0.0 km UV range)
          │           └─► Automatic fallback: Modes 1–3 primary; Mode 4B provides RF-to-optical bearing cue
```

---

## 4. Verified Mode 4 Quantitative Results

### 4.1 Channel 4A — Active 355 nm UV-LIF Transceiver (`uv_lif_link_budget.json`)

- **Optics:** `300 mm` clear aperture, `F/2.5` (`f = 0.750 m`, `A_lens = 0.070686 m²`), `CaF2`/fused-silica doublet + dichroic + dual narrowband filters (`η_opt = 0.56`), `Timepix3` `256 × 256` (`55 µm` pitch, `IFOV = 73.333 µrad/px`, `FOV = 1.0756°`, `QE = 0.25`, `1.56 ns` TDC bin = `0.2338 m` range slice).
- **Laser:** `355 nm` pulsed `Nd:YAG` (`0.50 J/pulse`, `100 Hz` PRF, `8.936 × 10¹⁷` photons/pulse, `1.5 mrad` cued floodlight cone, `100`-pulse / `1.0 s` dwell).
- **Scaling & Gating Checks:**
  - Vacuum `1 km → 10 km` photon ratio: **`100.0`** (exact `1/R²` resolved-pixel solid angle).
  - Vacuum `10 km → 20 km` photon ratio: **`4.0`** (exact `1/R²`).
  - RAM-to-metal Band-1 contrast ratio: **`29.333×`**.
  - RAM Band-1 spectral fraction: **`0.7660`** vs. Plume LIF Band-1 fraction: **`0.1556`**.
  - Daytime solar rejection (`1.56 ns` TDC bin vs. `1 ms` ungated): **`+58.07 dB`** (`6.24 ns` matched pixel gate: **`+52.05 dB`**; `100 ns` volume gate: **`+40.00 dB`**).
- **Effective Range Matrix (`100`-pulse dwell, RAM Band 1, daytime clear-sky radiance `0.04 W/(m²·sr·nm)`):**

| Weather Regime | `β_355` (km⁻¹) | `β_B1` (km⁻¹) | `β_B2` (km⁻¹) | Max Range `SNR_tot ≥ 5` | Max Range `SNR_px ≥ 1.5` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Clear Air (5 km alt slant)** | `0.0650` | `0.0420` | `0.0290` | **`16.0 km`** | **`16.0 km`** |
| **Clear Air (23 km vis, surface)** | `0.3005` | `0.2325` | `0.1818` | **`7.0 km`** | **`6.0 km`** |
| **Light Haze (8 km vis)** | `0.8639` | `0.6683` | `0.5227` | **`4.0 km`** | **`3.0 km`** |
| **Heavy Cloud (0.1 km vis)** | `39.120` | `39.120` | `39.120` | **`0.0 km`** | **`0.0 km`** |

*TDC Gate Note:* `6.24 ns` (`0.94 m`) represents Timepix3's **post-capture per-pixel event-driven range-tracked gate** around each pixel's detected echo arrival time; for single-shot unknown-depth pre-gating across a `15–21 m` oblique aircraft (`33–67 ns` round-trip depth), the coarse `100 ns` volume gate applies (`+40.00 dB` solar rejection).

*Spectral Note:* Under `355 nm` excitation, plume emission (`485–560 nm`) is physically modeled from PAH / unburned hydrocarbon aerosols and `NO₂`; resonant `OH A²Σ⁺–X²Π` LIF (`308–315 nm`) requires a tunable `283/308 nm` UV pump and is flagged for future multi-line upgrades.

### 4.2 Channel 4B — Rydberg Atomic-Vapor Fluorescence Lens (`rydberg_lens_fluorescence.json`)

- **Physics Basis:** `4`-level ladder `Rb-85` vapor sheet (`5S₁/₂ → 5P₃/₂ → nD₅/₂ → (n+1)P₃/₂`, `780 nm` probe + `480 nm` coupling) at focal plane of `300 mm` PTFE dielectric RF lens (Pati et al., *Optics Express* **34**, 9723, 2026; Ko et al., *Optics Express* **34**(14), 25823, 2026).
- **Exact Transitions (quantum-defect computed):**
  - X-band: `59D₅/₂ → 60P₃/₂` at **`10.2588 GHz`** (`μ_eff = 1800 e·a₀`)
  - W-band: `29D₅/₂ → 30P₃/₂` at **`95.1069 GHz`** (`μ_eff = 430 e·a₀`)
- **QuTiP `steadystate` Lindblad OBE (`max |Tr(ρ) - 1| = 4.441 × 10⁻¹⁶`):**
  - Zero-RF EIT dark state `ρ₂₂(0) = 0.005800` → `10 mV/cm` RF `ρ₂₂ = 0.086959` (**`Δρ₂₂ = +0.081159`, `14.99×` optical fluorescence contrast!**)
  - Autler-Townes local-minimum dip splitting matches theory closely across the `0.5 MHz` detuning grid: `0.0→0.0`, `2.30→2.0`, `6.91→7.0`, `13.82→13.0`, `23.03→22.0 MHz`.
  - Off-resonant W-band AC Stark check (`94.0 GHz`, `Δ_RF = -1106.85 MHz`, `500 mV/cm`): `Δf_AC = +Ω_RF²/(4Δ_RF) = -17.0938 MHz` (verified in QuTiP EIT dip shift `dc: 0.0 → -17.0 MHz`), `Δρ₂₂ = +0.080316`. At tactical `8 mV/cm`, off-resonant `94.0 GHz` yields `Δρ₂₂ = +1.301 × 10⁻⁷` (versus `+4.973 × 10⁻²` on the resonant `95.1069 GHz` `29D₅/₂→30P₃/₂` line used for the 2D focal-plane map with exact `430 e·a₀` dipole and incoherent RMS E-field addition).
- **Honest Airy PSF Diffraction-Limit Audit (`θ = 1.22 λ / D`, `D = 300 mm`):**

| Band | `θ_Airy` (deg) | Spot at `10 km` | Aperture `D` for `1 m` Res @ `10 km` | Resolves 15 m Fighter @ `10 km`? |
| :--- | ---: | ---: | ---: | :---: |
| `10.0 GHz` X-Band | `6.985°` | `1,219.16 m` | `365.75 m` | No (bearing cue only) |
| `10.26 GHz` Rb-85 `59D→60P` | `6.809°` | `1,188.40 m` | `356.52 m` | No (bearing cue only) |
| `94.0 GHz` W-Band mmWave | `0.743°` | `129.70 m` | `38.91 m` | No (coarse cluster / bearing) |
| `95.11 GHz` Rb-85 `29D→30P` | `0.734°` | `128.19 m` | `38.46 m` | No (coarse cluster / bearing) |
| **`355 nm` UV-LIF (Channel 4A)** | **`0.000083°`** | **`0.0144 m` (`1.44 cm`)** | **`0.0043 m` (`4.3 mm`)** | **Yes** (`IFOV`-limited `0.73 m/px`) |

### 4.3 Channel 4C — 3D Aircraft Fluorescence CAD Matcher (`aircraft_matcher_metrics.json`)

- **Classifier:** Deterministic pure-NumPy 35-dim vector (`7` Hu moments + `12` Fourier radial descriptors + `10` intensity-weighted geometry/size features + `6` 2-band spectral/plume ratios), Fisher-whitened against `570` noiseless coarse CAD prototypes (`R ∈ {6, 10, 14} km`, `pitch ∈ {0, 20, 40, 60}°`, `yaw` step `30°`, `roll = 0°`), `k=3` inverse-distance vote. Zero hardcoded labels, zero train/test leakage.
- **Total Monte Carlo Frames Evaluated:** **`1,850`** randomized frames.

| Split | Range (km) | `|pitch|` from Planform | Trials | Top-1 Accuracy | Abstain % | Mean / p95 / p99 Latency (ms) | Gate |
| :--- | :---: | :---: | ---: | ---: | ---: | :---: | :---: |
| **Clear Air Elevated (PRIMARY GATE)** | `5–15` | `0°–60°` | `600` | **`85.17%`** | `0.67%` | **`7.04 / 9.76 / 14.21 ms`** | **PASS** |
| Clear Air Elevated (Near) | `5–10` | `0°–60°` | `250` | **`96.0%`** | `0.00%` | `6.8–7.1 ms` | — |
| Clear Air Elevated (Mid) | `10–15` | `0°–60°` | `250` | `75.6%` | `0.40%` | `~7.0 / 12.65 p99` | — |
| Clear Air Elevated (Far Stress) | `20–25` | `0°–60°` | `200` | `1.5%` | **`96.0%`** | `7.39 p99` | Cutoff |
| Nose/Tail Edge-On Stress | `5–15` | `60°–90°` | `150` | `45.33%` | `1.33%` | `15.43 p99` | Degraded |
| Surface Horizontal (`23 km` vis) | `5–12` | `0°–60°` | `150` | `20.67%` | **`64.67%`** | `12.46 p99` | Degraded |
| Light Haze (`8 km` vis) | `5–15` | `0°–60°` | `150` | `0.67%` | **`96.0%`** | `6.85 p99` | Cutoff |
| Heavy Cloud (`0.1 km` vis) | `5–15` | `0°–60°` | `100` | `1.0%` | **`99.0%`** | `4.60 p99` | Cutoff |

- **Primary Per-Class Accuracy (`N = 600`, `5–15 km`):** `F-35A: 95.00%`, `J-20: 85.00%`, `Su-57: 94.17%`, `Rafale: 62.50%`, `Tejas Mk2: 89.17%` (`511/600 = 85.17%` overall; `511/596 = 85.74%` conditional on classified frames; `4/600` low-SNR metal frames cleanly abstained). Stealth-vs-non-stealth binary separation on classified frames: **`596 / 596` (`100.0%`)**.
- **Unrectified MAD Noise Gate:** Noise floor `σ_c` is estimated from unrectified `b1_s + b2_s` border pixels (`peak_raw >= 4.5 σ_c`, `mask >= 6 px`), cleanly abstaining (`pred = -1`, `conf = 0.0`) on `99%` of heavy-cloud frames and `96%` of haze/`20–25 km` frames rather than forcing false labels.

### 4.4 Channel 4D — OpenCASCADE B-Rep Optical Lens CAD (`v2_cad_collision_audit.json`)

- **Assembly:** `QEMWS_V2_Fluorescence_Lens_Module` (`900.0 × 420.0 × 493.0 mm`, `40` PartSpecs / `51` leaf solids; widened baseplate, PTFE Rb-85 oven pedestal, UV-355 lens retainer ring, and 780/480 nm pump collars).
- **Exports:** [`.step`](../cad_output/step/QEMWS_V2_Fluorescence_Lens_Module.step) (`1,218.3 KB`), [`.glb`](../cad_output/glb/QEMWS_V2_Fluorescence_Lens_Module.glb) (`801.8 KB`), [`.stl`](../cad_output/stl/QEMWS_V2_Fluorescence_Lens_Module.stl) (`2,220.4 KB`), [studio render](../cad_output/renders/QEMWS_V2_Fluorescence_Lens_iso.png).
- **Audit (`BRepAlgoAPI_Common` + `BRepCheck_Analyzer`):** **`0` open shells**, **`0` invalid solids**, **`0` colliding pairs** (`> 0.001 mm³`), `40/40` watertight sub-meshes (`combined_watertight: true`, volume error `0.04%`), `45,472` triangles.
- **Mass Note:** Unpocketed solid-envelope CAD mass is `112.02 kg` (corrected Ti-6Al-4V bolt `4.43e-6` & CaF2 lens `3.18e-6 kg/mm³` densities while preserving display colors; thick monolithic widened baseplate & solid optical heads/pedestals). Flight-weight CNC-pocketed optronics mass target is `24–28 kg` (tracked as a CDR structural-lightweighting item).

---

## 5. Mode 4 Track-B Hardware-to-CDR Closure (v2.1, `15/15` RVTM PASS)

### 5.1 WP 5A — Timepix3 Optical Readout & Spatial Moments RTL (`mode4_rtl_closure.json`)
- **Modules:** `timepix3_rx_unpacker.sv` (48-bit Timepix3 decoder + `1.56 ns` ToF range gate with 14-bit wrap-around, deadlock-free EOF sentinel, & frame-start `cfg_use_tot` latch carried on `tuser[1]`), reused v1.0 `axi_stream_cdc_fifo.sv` (dual-clock `200 MHz` → `250 MHz`, `TUSER_WIDTH=2` carrying per-frame `use_tot` across CDC), `fluorescence_centroid_moments.sv` (3-stage fixed-point `M00/M10/M01/M20/M02/M11` + Band-1/Band-2 sums, zero FP cores), and `mode4_optical_top.sv` (wires queued frame mode `cdc_tuser[1]` directly to moments).
- **Verilator `--lint-only -Wall`:** **`0` warnings** across all 4 SV files.
- **Icarus Verilog `12.0` (`tb_mode4_optical_top.sv`):** **`0` mismatches** (including `tlast == 1` on every descriptor) across `8` synthetic UV-LIF frames (`293` accepted / `141` rejected solar photons) including circular ToF wrap-around (`F6`, `use_tot=1`) and sustained CDC FIFO full/backpressure stall (`F7`, `use_tot=0`); max frame-end latency = **`197.50 ns` (`0.000198 ms` vs `0.05 ms` gate)**. Evidence triplet staged atomically and SHA-256-bound via `evidence_run_id`.
- **Flattened Yosys `synth_xilinx -flatten -family xcup`:** `mode4_optical_top` = `757 LUT`, `1,576 FF`, `8 DSP48E2`, `0 BRAM36`, `comb_loop_free = true`, **`WNS = +1.656 ns` (`Fmax = 426.62 MHz`)**.
- **Combined XCZU49DR-2 Utilization (v1.0 `256`-ch RFSoC + v2.1 Mode 4):** **`25.42%` LUT** (`<35%`), **`4.51%` FF**, **`24.39%` DSP48E2** (`<30%`), **`1.48%` BRAM36** (`<10%`).

### 5.2 WP 5B — ITAR-Free Flight Optical BOM & Phase-0 Lab Bench Kit
- **Flight BOM (`hardware/08_v2_fluorescence_lens/bom_mode4_optics.csv`):** `18` line items, **`$177,310.00`**, **`125.5 W`**, **`30.275 kg`**, **`18/18` (`100%`)** DRDO-IRDE / BEL / LASTEC / EU / non-ITAR alternates.
- **Phase-0 Lab Benchtop Kit (`phase0_mode4_optical_bench_bom.csv` & `docs/PHASE0_MODE4_OPTICAL_BENCH_PLAN.md`):** `10` line items, **`INR 7,95,000`** (`$9,540`, `INR 55,000` under the `INR 8,50,000` cap) for a `20 m` corridor RAM-coating & Rb-85 validation bench with IEC 60825-1 Class 3B/4 safety protocol.

### 5.3 WP 5C — Real CalculiX `ccx 2.21` Multi-Physics FEA (`calculix_mode4_fea_summary.json`)
- **Dual-Zone Coupled Thermal (`DC3D10`, `15,924` nodes, `8,712` elements, `+55 °C` hot-day bay):**
  - Loads: `355 nm` UV laser head (`45 W`), Timepix3 + TEC hot-side (`35 W`), both on shared `32 °C` liquid cold plate (`h = 3000 W/m²K`), plus Rb-85 oven (`15 W` rated; **`7.13 W` exterior vertical-wall PID steady-state**, `0` interior interface leaks) on PEEK standoffs.
  - Timepix3 + TEC hot-side spreader **`T_max = 38.96 °C`** (gate `<= 45.0 °C`).
  - Rb-85 vapor cell **`78.70–80.78 °C`** (mean `80.00 °C`, `±1.04 °C`, gate `80 ± 2 °C`).
  - Thermo-elastic axial defocus (`0.75 m` span): **`17.02 µm`** operating (`ΔT = +18.9 K`) / **`31.50 µm`** `+55 °C` soak (`<= 137.5 µm` `0.5 × DoF_px`) using Invar-36 rods vs `121.98 / 225.75 µm` uncompensated Ti-6Al-4V (`±50 µm` piezo + `dn/dT` balancing noted for wave-optics `5.41 µm` Rayleigh DoF).
- **MIL-STD-810H Multi-Axis Structural (`C3D10` quadratic tets, `16,112` nodes, `8,204` elements, `31.12 kg` `5 mm` Ti-6Al-4V barrel + `CaF2` lens + `0.97 kg` `Rb-85` mount):**
  - First natural frequency **`f1 = 375.75 Hz`** (`X`-dom; `M3` `Y`-dom `704.51 Hz`; gate `>= 120 Hz`).
  - Brittle CaF2 objective lens max tensile principal stress (7 independent `*DLOAD, OP=NEW` multi-axis steps): worst **`σ₁ = 4.888 MPa`** (`VIB3SIG_X`, **`SF = 7.36×` vs `36 MPa`**; gate `>= 3.0×`).
  - `9g` aircraft maneuver boresight tip/tilt = **`3.602 µrad`** (`9g-Y`; `3.548 µrad` `9g-X`; `4.91%` of 1 Timepix3 `73.33 µrad` IFOV pixel, gate `< 50.0 µrad`).

### 5.4 WP 5D — Unified RVTM & Hostile CDR Audit
- **Unified RVTM (`hardware/pdr_evidence/v2b_mode4_cdr/unified_rvtm_v2.json`):** **`15 / 15` PASS** (`RTM-01..11` v1.0 + `RTM-12..15` v2.0/v2.1).
- **Hostile CDR Audit (`hardware/pdr_evidence/v2b_mode4_cdr/DRDO_HOSTILE_AUDIT_V2B_CDR.md`):** **`VERDICT: PASS`** (`0` Critical, `0` Major, `6` Minor CDR-2 tracking items).

---

## 6. Environment & Audit Disclosure

- **Execution Environment:** Docker `qemws-eda:sprint1` (`verilator 5.020`, `yosys 0.33`, `iverilog 12.0`, `gmsh 4.15.2`, `ccx 2.21`, `Python 3.12.3`) + Windows host `.venv` (`Python 3.13.3`, `qutip 5.4.0`, `build123d 0.14.0`, `pytest 9.0.2`).
- **NVIDIA NIM Swarm Disclosure:** `NIM_API_KEY_*` / `NVIDIA_API_KEY` environment variables were unset in the execution shell. Zero synthetic entries were written to `.qemws_swarm_state/nim_api_audit.jsonl`.
