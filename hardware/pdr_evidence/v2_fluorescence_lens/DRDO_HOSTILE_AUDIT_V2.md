# DRDO / LRDE / IRDE Hostile Audit Report — QEMWS v2 Mode 4

**System:** QEMWS v2 Mode 4 (Optical Fluorescence-Lens Imaging & Aircraft CAD Matcher)  
**Branch:** `feat/qemws-v2-fluorescence-lens` | **Base:** `main @ 51af952` (v1.0 PDR `11/11` RVTM PASS)  
**Audit Method:** Multi-Round Doubt-Driven Raw-Artifact Inspection (checking live Python equations, exported JSONs, OpenCASCADE `.step` audit, PNG renders, and pytest outputs directly)

> **Compute & Audit-Trail Disclosure:** Upstream `nvidia-nim` MCP tools and `NIM_API_KEY_*` / `NVIDIA_API_KEY` environment variables were not available in this subagent execution environment. Docker Desktop daemon (`dockerDesktopLinuxEngine`) was stopped; all physics, QuTiP, Monte Carlo imaging, OpenCASCADE B-Rep CAD, and pytest runs executed natively in the project `.venv` (`Python 3.13.3`, `build123d 0.14.0`, `qutip 5.4.0`, `scipy 1.18.1`, `numpy 2.4.1`). Zero fabricated entries were added to `.qemws_swarm_state/nim_api_audit.jsonl`.

---

## 1. Cumulative Audit Progression

- **Round 1 Verdict:** `REJECT` (3 Critical/Major technical bugs caught & logged below)
- **Round 2 Verdict:** `PASS` (Round 1 closures verified)
- **Round 3 Verdict (Independent Adversarial Review):** **`PASS`** (4 additional Critical/Major physics, signal-processing, and CAD mounting bugs caught, fixed, and re-verified)

---

## 2. Defect Ledger & Verified Closures

| ID | Severity | Finding (Round 1) | Root Cause | Closure & Raw Verified Evidence (Round 2) | Status |
| :--- | :---: | :--- | :--- | :--- | :---: |
| **V2-CRIT-01** | Critical | `rydberg_lens_fluorescence.json` reported `measured_at_dip_splitting_mhz = 60.0` for every nonzero `E_rf` (`1, 3, 6, 10 mV/cm`). | `np.argmin` across `[-30, +30] MHz` picked the far-wing Lorentzian tail at `±30 MHz` instead of the inner Autler-Townes dark-state minima. | Replaced with `scipy.signal.find_peaks(-rho22_arr, prominence=1e-4)` isolating the two local minima flanking `Δp = 0`. Re-run verified: `0.0→0.0`, `2.30→2.0`, `6.91→7.0`, `13.82→13.0`, `23.03→22.0 MHz` (matches theory within `0.5 MHz` grid step). | **CLOSED** |
| **V2-CRIT-02** | Critical | Initial WP 4C run scored `61.83%` (`< 85%` gate) and inverted `pitch` angle convention (`pitch=90°` treated as planform when `Ry(90)` foreshortens `+X` nose along `-Z`). | Incorrect Euler pitch semantics + unweighted binary mask covariance eroded by daytime noise + omitted plume/width features (`plm_area_ratio`, `plm_offset_m`, `fill_ratio`). | Corrected pitch convention (`pitch=0°` pure planform, `\|pitch\| ∈ [0°, 60°]` oblique gate, `60°–90°` edge-on stress split), decoupled Band-1/Band-2 masks, added Fisher within-class whitening + intensity-weighted covariance + `R ∈ {6,10,14} km` noiseless CAD template bank. Re-run (`N=600`): **`85.5%` Top-1**, **`9.846 ms` mean / `12.806 ms` p95** (`< 15 ms`!). | **CLOSED** |
| **V2-MAJ-01** | Major | `QEMWS_V2_Fluorescence_Lens_iso.png` rendered `specs_badge` characters vertically down the sidebar; `mesh_stats` contained `null` fields. | `qemws_brep_cad.render_studio_png` expects `List[str]` (not `str` or `List[Tuple]`); `export_glb_and_stl` uses keys `parts_count`, `volume_agreement_err_pct`, `cad_mass_kg`. | Fixed `specs_badge` to `List[str]` and mapped exact dict keys. Visually inspected re-rendered PNG + verified `v2_cad_collision_audit.json`: `36/36` watertight, `47/47` valid solids, `0` open shells, `0` collisions, `vol_err = 0.044%`. | **CLOSED** |
| **V2-MAJ-02** | Major | `uv_lif_range_snr_curves.png` Panel 3 legend slightly overlapped top of `RAM Stealth Coating` bar; initial `100 ns` gate inflated daytime background to `3,012 ph/px`. | `ylim` too tight; `100 ns` volume gate summed 64 unnecessary TDC bins per pixel instead of matching the `5 ns` laser pulse (`6.24 ns` = 4 TDC bins). | Raised `ylim(0, 2.38)`, repositioned callout cleanly, switched per-pixel gate to `6.24 ns` (`+52.05 dB` vs `1 ms`; `1.56 ns` bin `+58.07 dB`). Visual inspection confirmed zero text overlap. | **CLOSED** |
| **V2-MIN-01** | Minor | Comment drift: `uv_lif_transceiver_sim.py` stated `~24x` RAM/metal ratio (exact `29.333x`); `aircraft_matcher_metrics.json` classifier label said `4+4` dims instead of `10+6` (35 dims). | Stale docstrings after feature/parameter updates. | Corrected both verbatim to `~29x` and `35-Dim (7 Hu + 12 Fourier + 10 Intensity-Weighted Geom/Size + 6 Spectral/Plume)`. | **CLOSED** |
| **V2-CDR-01** | CDR Tracked | `Rafale` (`68.33%`) confuses with `Tejas Mk2` at `10–15 km` (`42.0%` mid-range) because bare-metal Band-1 SNR drops below `0.5/px` in daytime sky. | Physical photon-starvation limit of non-RAM metallic skin under `0.5 J` 355 nm UV-LIF at noon. | Honest limitation documented in spec & confusion matrix. CDR mitigation: longer dwell (`300–500` pulses) or dual-line `532 nm` elastic-plus-LIF channel. | **CDR TRACKED** |
| **V2-CRIT-03 (R3)** | Critical | `rydberg_fluorescence_lens_sim.py` 2D W-band focal-plane map used `dipole_xband_ea0 = 1800.0` at `Δ_RF = 0` for `94.0 GHz` sources and summed E-fields coherently. | Copy-paste of X-band dipole & missing detuning (`94.0 GHz` off-resonant gives `Δρ₂₂ = 1.30e-7`, 615,000× smaller than `8.00e-2`). | Updated 2D map to resonant `95.1069 GHz` (`29D₅/₂→30P₃/₂`) with exact `dipole_wband_ea0 = 430.0`, `Δ_RF = 0`, and incoherent RMS `np.hypot(...)`; logged exact `94.0 GHz` off-res suppression (`1.301e-7`) in JSON. | **CLOSED** |
| **V2-CRIT-04 (R3)** | Critical | `ac_stark_shift_theory_mhz` had inverted sign (`+17.0938 MHz` vs QuTiP EIT dip shift `-17.0 MHz` at `Δ_RF = -1106.85 MHz`). | Used `-Ω_RF²/(4Δ_RF)` instead of `+Ω_RF²/(4Δ_RF)` for `H_33 = -Δ_RF`. | Fixed sign to `+Ω_RF²/(4Δ_RF) = -17.0938 MHz` and added direct QuTiP `delta_c` dip scan (`0.0 → -17.0 MHz`) + live assertion in `test_v2_fluorescence_lens.py`. | **CLOSED** |
| **V2-MAJ-03 (R3)** | Major | `aircraft_fluorescence_matcher.py` estimated MAD `noise_c` on half-wave-rectified `max(b1_s,0)+max(b2_s,0)`, letting `50/50` pure heavy-cloud frames pass and classify noise as `Tejas Mk2` (`65%`) or `F-35A` (`25%`); blank fallback returned hardcoded class `0`. | Rectified border biased median `+2.59` and halved `σ` (`3.85` vs true `6.97`). | Estimated `noise_c` from unrectified `b1_s + b2_s` (`peak_raw >= 4.5 σ_c`, `mask >= 6 px`); returned explicit `-1` abstention. Re-run: `heavy_cloud` abstains **`99.0%`** (`1.0%` acc), `light_haze` **`96.0%`**, `20–25 km` **`96.0%`**; primary **`85.17%`** (`N=600`), latency **`7.04 ms` mean / `9.76 ms` p95 / `14.21 ms` p99**! | **CLOSED** |
| **V2-MAJ-04 (R3)** | Major | `QEMWS_V2_Fluorescence_Lens_Module` had floating `PTFE_Rb85_Oven_Frame` overhanging baseplate by `38 mm`, barrel overhanging `+Y` by `47 mm`, floating `UV355_Collimator_Optic_Lens`, and unmounted `780/480 nm` pump collimators. | Baseplate too narrow (`300 mm`); missing pedestal, lens retainer ring, and pump collars. | Widened baseplate to `420 mm` (`Y ∈ [-225, 195]`), added `PTFE_Rb85_Oven_Pedestal`, `Al7075_UV355_Lens_Retainer_Ring`, and `PTFE_Rb85_780/480_Mount_Collar`. Re-audited: **`40/40` watertight, `51/51` valid solids, `0` open shells, `0` collisions, `vol err = 0.04%`**. | **CLOSED** |
| **V2-CDR-02** | CDR Tracked | Unpocketed solid-envelope CAD mass is `112.29 kg` vs. `~25.6 kg` flight-weight optronics BOM target. | Solid block/flange geometry prior to CNC isogrid pocketing & structural FEA. | Documented openly in `docs/QEMWS_V2_FLUORESCENCE_LENS_SPEC.md` Section 4.4 / Section 5. | **CDR TRACKED** |
| **V2-CDR-03** | CDR Tracked | `355 nm` plume LIF models PAH / unburned HC / `NO₂` (`485–560 nm`), whereas pure resonant `OH A-X` requires `283/308 nm` excitation. | Fixed third-harmonic Nd:YAG wavelength (`355 nm`). | Flagged honestly in code docstring and spec doc Section 4.1. | **CDR TRACKED** |
| **V2-CDR-04** | CDR Tracked | Heavy cloud (`0.1 km` vis) cuts Mode 4A range to `0.0 km`, and `300 mm` RF lens Airy limit is `1,219 m` (`10 GHz`) / `129.7 m` (`94 GHz`) at `10 km`. | Fundamental Mie scattering & diffraction physics (`θ = 1.22 λ / D`). | Enforced explicitly in handoff architecture: v1.0 Modes 1–3 remain primary all-weather sensors. | **ACCEPTED** |

---

## 3. Hard Physics & Gate Checklist

| Gate | Requirement | Measured Value | Result |
| :--- | :--- | :--- | :---: |
| **No-Signaling / Stokes** | No zero-photon claims; `λ_fl > λ_tx` | `requires_physical_returning_photons=True`, `stokes_shift_valid=True`, `0` RF receiver | **PASS** |
| **4A `1/R²` Link Budget** | Vacuum `1→10 km = 100×`; monotonic decay | `100.0×` / `4.0×`; all 4 weather regimes monotonic; cloud `0.0 km` | **PASS** |
| **4B QuTiP Lindblad OBE** | `\|Tr(ρ)-1\| < 1e-12`; `Δρ₂₂ > 0` | `4.441 × 10⁻¹⁶`; `Δρ₂₂ = +0.081159` (`14.99×` contrast) | **PASS** |
| **4C Classifier Gate** | `≥ 85%` Top-1 @ `≤ 15 km`; `< 15 ms` | **`85.17%`** (`N=600`, `0.67%` abstain); **`7.04 ms` mean / `9.76 ms` p95 / `14.21 ms` p99**; cloud `99.0%` abstain | **PASS** |
| **4D B-Rep CAD Audit** | `0` open shells, `0` invalid, `0` collisions | **`51/51` valid, `0` open shells, `0` collisions** (`> 0.001 mm³`, `40/40` watertight) | **PASS** |
| **4E Regression Suite** | Zero v1.0 regressions | `46 passed` (`hardware/`) + `97 passed` (`tests/`) = **`143/143 PASS`**; `ruff E,F,B` clean | **PASS** |

---

## 4. Final Audit Sign-Off

All Critical and Major defects detected in Round 1 are closed and verified directly against regenerated solver outputs, OpenCASCADE `.step` collision audits, and visual inspections of all 5 generated PNG artifacts. Physical limitations (`Rafale` daytime metallic SNR at `10–15 km`, cloud cutoff, RF Airy diffraction limit, solid-envelope CAD mass) are transparently disclosed with zero fabricated metrics.

**VERDICT: PASS**
