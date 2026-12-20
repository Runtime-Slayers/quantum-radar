# DRDO / IRDE Isolated Hostile Audit — QEMWS v2.2 (Track A) Closed-Loop Engagement Simulator & Tactical Console

**Audit Date:** 2026-12-20  
**Branch:** `feat/qemws-v2a-closed-loop-console` (branched from `main` @ `33b7b1e`)  
**Audit Method:** Direct raw-artifact inspection (zero author narrative claims). Directly audited `closed_loop_engagement_sim.py`, `build_tactical_console.py`, `closed_loop_summary.json`, `engagement_telemetry.json`, `unified_rvtm_v2a.json`, `docs/qemws_tactical_console.html`, `node --check` JS validation, multi-scenario headless `msedge.exe` DOM probes + screenshots (`s1_mode2_esm`, `s1` landing lock, `s2_range_abstain`, `s2_rafale_lock`, `s3_cloud_abstain`, `cadToggleBtn`), `ruff check`, full `pytest -v hardware/` (`59 passed`), and root `pytest -q tests/` (`97 passed`).  
**Tooling Disclosure:** `NIM_API_KEY_*`, `gh` CLI, and `coderabbit` CLI were unavailable in the execution shell; no fabricated NIM entries were written to `.qemws_swarm_state/nim_api_audit.jsonl`.

---

## 1. Gate-by-Gate Raw Artifact Verification

| Package | Requirement / Gate | Raw Evidence Checked | Measured Value | Status |
| :--- | :--- | :--- | :--- | :---: |
| **WP 6A** | Live imports of v1.0/v2.0/v2.1 modules (zero mocked labels) | `closed_loop_engagement_sim.py` AST/regex + `test_no_hardcoded_classification_outputs_in_sim` | 6 live physics/matcher modules imported; 0 hardcoded class literals | **PASS** |
| **WP 6A** | 3 tactical scenarios, each `>= 40` discrete steps | `engagement_telemetry.json` | S1: `60`, S2: `48`, S3: `48` steps | **PASS** |
| **WP 6A** | S1 Mode handoff order (`M2 -> M1/3 -> M4`) | `closed_loop_summary.json` | Steps `0 -> 24 -> 55` | **PASS** |
| **WP 6A** | S1 IMM-EKF range RMSE `< 10 m` & DRFM reject `>= 95%` | `closed_loop_summary.json` (`+20 dB J/S` live 32×256 IQ) | `7.123 m` RMSE, `36/36` (`100.0%`) rejected | **PASS** |
| **WP 6A** | S1 cloud abstention `>= 15 km` & stealth ID `< 15 km` | `engagement_telemetry.json` + `closed_loop_summary.json` | `55/55` (`100.0%`) `CLOUD_ABSTAIN`, `0` false IDs; `5/5` (`100.0%`) `F-35A` `< 15 km`, mean lat `4.823 ms` | **PASS** |
| **WP 6A** | S2 RAM-vs-metallic spectral separation | `closed_loop_summary.json` (B1/(B1+B2) ratio) | S1 F-35A (RAM `88%`): `0.5629` vs S2 Rafale (RAM `18%`): `0.3139` | **PASS** |
| **WP 6A** | S3 all-weather cloud abstention `>= 95%` & M1–3 continuity | `closed_loop_summary.json` | `48/48` (`100.0%`) `CLOUD_ABSTAIN`, `0` false IDs, RMSE `6.575 m`, DRFM `39/39` (`100.0%`) | **PASS** |
| **WP 6A** | Real dark cloud frames (no noise stretching) | `engagement_telemetry.json` + `test_live_matcher_wrapper_parity_and_edge_cases` | S3 cloud frame pixel mean `< 40/255` (`~24.8/255` verified) | **PASS** |
| **WP 6A** | Mode 4 RTL latency sourced from verified v2.1 closure | `mode4_rtl_closure.json` -> `closed_loop_summary.json` | `197.5 ns` max (`55.25 ns` mean, `0` lint warns, `0` mismatches) | **PASS** |
| **WP 6B** | Self-contained HTML5/Canvas console, zero CDN | `docs/qemws_tactical_console.html` + tightened regex check | `1678.3 KB`, `0` external `http/https`, `//`, `@import`, `fetch`, `XHR`, `WebSocket` | **PASS** |
| **WP 6B** | JS syntax validity & real multi-scenario browser render | `node --check` + headless `msedge.exe` probes & screenshots | `node_returncode=0`; S1/S2/S3 DOM states & screenshots visually verified | **PASS** |
| **WP 6C** | Regression + WP6 pytest suite & Ruff lint | `pytest -v hardware/` + `pytest -q tests/` + `ruff check` | **`59 passed` (`hardware/`) + `97 passed` (`tests/`)**, `ruff: All checks passed!` | **PASS** |
| **WP 6C** | Unified 18/18 RVTM (`RTM-01..18`) | `unified_rvtm_v2a.json` | **`18 / 18 PASS`** | **PASS** |

---

## 2. Findings & Severity Classification

### Closed Defects Found During Verification (Fixed & Re-Verified)
1. **FIXED-MAJ-01 (IMM-EKF Premature Prediction on Track Initiation & Missing Blom–Bar-Shalom Mixing):** Initial run produced `1925.695 m` RMSE in S1 because `imm.step()` predicted `F @ x` immediately upon initiation; second-pass review also found missing conditional mixing (`mu_ij`, `x0_j`, `P0_j`) and missing spread-of-the-means innovation term in `S_mix`. Fixed to full Blom–Bar-Shalom IMM mixing (verified on a 4G pull-up maneuver test where `mu[1] > 0.5`). Post-fix RMSE: `7.123 m` (S1), `4.379 m` (S2), `6.575 m` (S3).
2. **FIXED-MAJ-02 (Console False Full-Plume Bar on Cloud Abstention, Mode 2 Bearing Honesty & PPI Label Collisions):** Multi-scenario headless Edge inspection caught: (a) `CLOUD_ABSTAIN` zero-photon frames displaying a `100%` orange plume bar (`b2Pct = 100 - 0`), (b) stale CSS width transition lag on scenario switch, (c) `ppiCtx.textBaseline = "middle"` leaking across frames, (d) `DRFM REJ` overlapping `30 km`/target labels, (e) ground-truth range trail drawn during Mode 2-only passive bearing steps, (f) `IQ Auth` displaying `0.00 / 0.000` when Mode 1/3 inactive, and (g) `pQcb` sign formatting (`+` prefix). All fixed and re-verified across 5 headless Edge DOM/screenshot probes.
3. **FIXED-MIN-01 (Timeline Plot Legend & Zero-CDN Validator Hardening):** Added Mode 4 status patch legend to `closed_loop_mission_timeline.png` col 2, tightened `validate_html_self_contained` to reject protocol-relative `//`, `@import`, `raw http`, and `fetch`/`XHR`/`WebSocket` calls (with negative unit tests), and loaded expected RTL latency dynamically from `mode4_rtl_closure.json` in pytest.

### Critical Findings (Open)
- **None (0 open).**

### Major Findings (Open)
- **None (0 open).**

### Minor Findings & Honest CDR Tracking Items
1. **MIN-01 (Small S1 Clear-Air Sample Count):** Linear 60-step spacing across `120 -> 6 km` yields `5` clear-air frames below `15 km` (all `5/5` correctly classified as `F-35A`). Generalization accuracy remains anchored by the 600-trial Channel 4C Monte Carlo benchmark (`85.17%`), not this single trajectory (`n=5`).
2. **MIN-02 (Honest Bare-Metal S2 Confusion at 12–15 km):** Scenario 2 (`Rafale`, `ram_fraction=0.18`) scores `55.56%` (`15/27`) at `<= 15 km` because Band-1 bare-metal fluorescence is `29.3×` weaker than RAM; plume Band-2 dominates at `12–15 km`, confusing Rafale with Tejas Mk2 until airframe SNR clears below `9 km`.
3. **MIN-03 (Mode 3 Cryo Memory Assumption):** Mode 3 idler-delay QCB crossover (`1560.28 km`) comes verbatim from `dual_mode_physics_lock.py` assuming cryo Er:YSO / 3D Nb cavity (`T2 = 10 ms`, `1.5 dB` coupling loss, dark shielding), honestly disclosed as `TRL 3-4`.
4. **MIN-04 (Simplified Cloud X-Band Loss Constant):** `xband_cloud_extra = 0.04 dB/km` is a conservative scalar alongside live ITU-R P.676 clear-air attenuation rather than a full ITU-R P.840 liquid-water-content vertical profile.
5. **MIN-05 (Uncompressed Inline JSON Payload):** `docs/qemws_tactical_console.html` embeds raw 64×64 uint8 2-band arrays directly (`1.68 MB` uncompressed) for maximum readability and zero-decoder offline reliability; base64 or typed-array packing could shrink it if needed.
6. **MIN-06 (Mode 4 Hardware TRL Pending Fluorimetry):** Mode 4 remains `TRL 4-5` pending empirical coupon fluorimetry under the `INR 7,95,000` Phase-0 optical bench plan.
7. **MIN-07 (Normalized Post-CFAR IQ Amplitude):** `_run_iq_drfm_step` uses a fixed post-CFAR per-chip amplitude (`sig_amp = 4.0`, `+12 dB` before `32×256` CPI integration) rather than range/RCS-coupled thermal noise inside the IQ waveform correlator; absolute RF link budget and cloud loss are tracked in `xband_two_way_loss_db` and `dual_mode_physics_lock.py`.

---

## 3. Final Audit Verdict

**`VERDICT: PASS`** (`0` Critical, `0` Major, `7` Minor CDR tracking items; `18/18` Unified RVTM PASS; `59/59` `hardware/` + `97/97` `tests/` pytest PASS; zero-CDN HTML5 console verified via `node --check` and 5 headless `msedge.exe` scenario probes/screenshots).
