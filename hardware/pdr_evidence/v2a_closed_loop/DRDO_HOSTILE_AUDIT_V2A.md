# DRDO / IRDE Isolated Hostile Audit — QEMWS v2.2 (Track A) Closed-Loop Engagement Simulator & Tactical Console

**Audit Date:** 2026-12-20  
**Branch:** `feat/qemws-v2a-closed-loop-console` (branched from `main` @ `33b7b1e`)  
**Audit Method:** Direct raw-artifact inspection (zero author narrative claims). Directly audited `closed_loop_engagement_sim.py`, `build_tactical_console.py`, `closed_loop_summary.json`, `engagement_telemetry.json`, `unified_rvtm_v2a.json`, `docs/qemws_tactical_console.html`, `node --check` JS validation, headless `msedge.exe` screenshot (`tactical_console_preview.png`), `ruff check`, and full `pytest -v hardware/` output (`59 passed`).  
**Tooling Disclosure:** `NIM_API_KEY_*`, `gh` CLI, and `coderabbit` CLI were unavailable in the execution shell; no fabricated NIM entries were written to `.qemws_swarm_state/nim_api_audit.jsonl`.

---

## 1. Gate-by-Gate Raw Artifact Verification

| Package | Requirement / Gate | Raw Evidence Checked | Measured Value | Status |
| :--- | :--- | :--- | :--- | :---: |
| **WP 6A** | Live imports of v1.0/v2.0/v2.1 modules (zero mocked labels) | `closed_loop_engagement_sim.py` AST/regex + `test_no_hardcoded_classification_outputs_in_sim` | 6 live physics/matcher modules imported; 0 hardcoded class literals | **PASS** |
| **WP 6A** | 3 tactical scenarios, each `>= 40` discrete steps | `engagement_telemetry.json` | S1: `60`, S2: `48`, S3: `48` steps | **PASS** |
| **WP 6A** | S1 Mode handoff order (`M2 -> M1/3 -> M4`) | `closed_loop_summary.json` | Steps `0 -> 24 -> 55` | **PASS** |
| **WP 6A** | S1 IMM-EKF range RMSE `< 10 m` & DRFM reject `>= 95%` | `closed_loop_summary.json` (`+20 dB J/S` live 32×256 IQ) | `7.108 m` RMSE, `36/36` (`100.0%`) rejected | **PASS** |
| **WP 6A** | S1 cloud abstention `>= 15 km` & stealth ID `< 15 km` | `engagement_telemetry.json` + `closed_loop_summary.json` | `55/55` (`100.0%`) `CLOUD_ABSTAIN`, `0` false IDs; `5/5` (`100.0%`) `F-35A` `< 15 km`, mean lat `4.884 ms` | **PASS** |
| **WP 6A** | S2 RAM-vs-metallic spectral separation | `closed_loop_summary.json` (B1/(B1+B2) ratio) | S1 F-35A (RAM `88%`): `0.5629` vs S2 Rafale (RAM `18%`): `0.3139` | **PASS** |
| **WP 6A** | S3 all-weather cloud abstention `>= 95%` & M1–3 continuity | `closed_loop_summary.json` | `48/48` (`100.0%`) `CLOUD_ABSTAIN`, `0` false IDs, RMSE `6.541 m`, DRFM `39/39` (`100.0%`) | **PASS** |
| **WP 6A** | Real dark cloud frames (no noise stretching) | `engagement_telemetry.json` + `test_live_matcher_wrapper_parity_and_edge_cases` | S3 cloud frame pixel mean `< 40/255` (`~24.8/255` verified) | **PASS** |
| **WP 6A** | Mode 4 RTL latency sourced from verified v2.1 closure | `mode4_rtl_closure.json` -> `closed_loop_summary.json` | `197.5 ns` max (`55.25 ns` mean, `0` lint warns, `0` mismatches) | **PASS** |
| **WP 6B** | Self-contained HTML5/Canvas console, zero CDN | `docs/qemws_tactical_console.html` + regex check | `1676.0 KB`, `0` external `http/https` refs or CSS `url()` | **PASS** |
| **WP 6B** | JS syntax validity & real browser render | `node --check` + headless `msedge.exe` screenshot | `node_returncode=0`; `tactical_console_preview.png` visually inspected | **PASS** |
| **WP 6C** | Regression + WP6 pytest suite & Ruff lint | `pytest -v hardware/` + `ruff check` | **`59 passed, 0 failed`**, `ruff: All checks passed!` | **PASS** |
| **WP 6C** | Unified 18/18 RVTM (`RTM-01..18`) | `unified_rvtm_v2a.json` | **`18 / 18 PASS`** | **PASS** |

---

## 2. Findings & Severity Classification

### Closed Defects Found During Verification (Fixed & Re-Verified)
1. **FIXED-MAJ-01 (IMM-EKF Premature Prediction on Track Initiation):** Initial run produced `1925.695 m` RMSE in S1 and `1751.051 m` RMSE in S3 because `imm.step()` predicted `F @ x` immediately after initializing `x` at the current step `k`, placing `z_true` outside the `4.5σ` gate on every subsequent frame. Fixed by initiating the track directly on the first authenticated measurement and calling `imm.step()` on subsequent steps (`dt_s = 3.5 s` S1, `3.0 s` S3 matching fighter Mach `~1.6` closure). Post-fix RMSE: `7.108 m` (S1), `3.869 m` (S2), `6.541 m` (S3).
2. **FIXED-MIN-01 (Timeline Plot `_child1` Legend Entries & Console Label Overlap):** Fixed Matplotlib `axhline` legend labels in `closed_loop_mission_timeline.png`, separated `DRFM REJ` and target range labels on the PPI canvas, aligned CAD wireframe vertices to pixel centers (`+0.5`), and tightened `0 DRC/Lint` -> `0 Lint / 0 Mismatch` for strict accuracy against `mode4_rtl_closure.json`.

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

---

## 3. Final Audit Verdict

**`VERDICT: PASS`** (`0` Critical, `0` Major, `6` Minor CDR tracking items; `18/18` Unified RVTM PASS; `59/59` `hardware/` pytest PASS; zero-CDN HTML5 console verified via `node --check` and headless `msedge.exe` render).
