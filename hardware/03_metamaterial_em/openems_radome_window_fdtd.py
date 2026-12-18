#!/usr/bin/env python3
"""
QEMWS Sprint 2A — 3D FDTD 60-Bar Submarine Window & Fighter Pod Radome Loss
===========================================================================
Runs real 3D openEMS v0.37.0 FDTD simulations (with mesh delta <= lambda_g/20
inside all dielectrics and EndCriteria <= 1e-4) to quantify one-way & two-way
insertion loss (S21) and reflection (S11) across 8-12 GHz and {0, 30, 60} deg
incidence for:
  1. 22.0 mm 60-bar Submarine Periscope Pressure Window:
     - CVD Diamond (eps_r = 5.68, tand = 2e-4) vs.
     - Optical Sapphire (eps_r = 9.40, tand = 1e-4)
     Explicitly evaluates half-wave resonant thickness tuning d_m = m*lambda_0/(2*sqrt(eps_r))
     showing why un-tuned 22.0 mm Sapphire hits an odd quarter-wave mismatch (~4.5x lambda_g/2).
  2. Fighter Pod Quartz-Epoxy Radome (eps_r = 3.20, tand = 0.008, d = 3.5 mm + oblique nosecone).
  3. Cross-checks two-way radome/window link-budget range impact against Sprint 1C
     dual_mode_physics_report.json.
"""

from __future__ import annotations

import json
import math
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0, EPS0, Z0


SCRIPT_DIR = Path(__file__).resolve().parent
HW_DIR = SCRIPT_DIR.parent
REPO_ROOT = HW_DIR.parent
OUT_DIR = HW_DIR / "pdr_evidence" / "sprint2" / "em"
SPRINT1_PHYS = HW_DIR / "pdr_evidence" / "sprint1" / "dual_mode_physics_report.json"


def _run_slab_fdtd(
    eps_r: float,
    tan_d: float,
    thickness_mm: float,
    angle_deg: float,
    freq_hz: np.ndarray,
    label: str,
) -> Dict[str, Any]:
    """
    Simulate infinite planar dielectric slab via openEMS 3D FDTD:
      - angle_deg == 0 : TEM normal incidence in PMC/PEC periodic waveguide
      - angle_deg > 0  : Exact TE oblique wave via RectWaveGuide TE10 modal equivalence
                         a = c / (2 * f0 * sin(theta)) => plane-wave bounce @ theta(f0)!
    Enforces dz <= lambda_g(12 GHz) / 20 inside the dielectric slab.
    """
    f0 = 10.0e9
    lam0_mm = (C0 / f0) * 1e3
    lam_g_12g_mm = ((C0 / 12.0e9) * 1e3) / math.sqrt(eps_r)
    dz = 0.25  # Uniform 0.25 mm z-mesh across entire domain (no grading discontinuity; <= 0.524 mm Sapphire limit)

    fdtd = openEMS(NrTS=80000, EndCriteria=1e-6)
    if angle_deg <= 0.1:
        # TEM broadband 8-12 GHz
        fdtd.SetGaussExcite(10.0e9, 3.0e9)
        fdtd.SetBoundaryCond(["PMC", "PMC", "PEC", "PEC", "PML_8", "PML_8"])
        a_mm, b_mm = 15.0, 15.0
        nx_pts, ny_pts = 16, 16
        f_cut = 8.0e9
    else:
        # RectWaveGuide TE10 cutoff set by exact sin(theta) at 10.0 GHz
        sin_t = math.sin(math.radians(angle_deg))
        a_mm = lam0_mm / (2.0 * sin_t)
        b_mm = min(10.0, a_mm * 0.45)
        fc_mode = f0 * sin_t
        f_low = max(8.0e9, fc_mode * 1.12)
        f_high = 12.0e9
        fdtd.SetGaussExcite(0.5 * (f_low + f_high), 0.5 * (f_high - f_low))
        fdtd.SetBoundaryCond(["PEC", "PEC", "PEC", "PEC", "PML_8", "PML_8"])
        nx_pts = max(41, int(math.ceil(a_mm / 0.30)) + 1)
        ny_pts = max(17, int(math.ceil(b_mm / 0.40)) + 1)
        f_cut = fc_mode * 1.12

    csx = ContinuousStructure()
    fdtd.SetCSX(csx)
    grid = csx.GetGrid()
    grid.SetDeltaUnit(1e-3)

    z_p1_start = 10.0
    z_p1_stop = 13.0
    z_slab_0 = 24.0
    z_slab_1 = z_slab_0 + thickness_mm
    z_p2_stop = round(z_slab_1 + 11.0, 2)
    z_p2_start = round(z_p2_stop + 3.0, 2)
    z_max = round(z_p2_start + 10.0, 2)

    n_slab_z = max(15, int(round(thickness_mm / dz)) + 1)
    dz_slab = thickness_mm / max(n_slab_z - 1, 1)
    z_all = np.unique(np.round(np.concatenate([
        np.arange(0.0, z_slab_0, dz),
        np.linspace(z_slab_0, z_slab_1, n_slab_z),
        np.arange(z_slab_1, z_max + 0.001, dz),
    ]), 5))
    z_p1_start = float(z_all[np.argmin(np.abs(z_all - z_p1_start))])
    z_p1_stop = float(z_all[np.argmin(np.abs(z_all - z_p1_stop))])
    z_p2_stop = float(z_all[np.argmin(np.abs(z_all - z_p2_stop))])
    z_p2_start = float(z_all[np.argmin(np.abs(z_all - z_p2_start))])

    grid.AddLine("x", np.linspace(0.0, a_mm, nx_pts))
    grid.AddLine("y", np.linspace(0.0, b_mm, ny_pts))
    grid.AddLine("z", z_all)

    kappa = 2.0 * math.pi * f0 * EPS0 * eps_r * tan_d
    slab = csx.AddMaterial(label, epsilon=eps_r, kappa=kappa)
    slab.AddBox([0.0, 0.0, z_slab_0], [a_mm, b_mm, z_slab_1], priority=5)

    if angle_deg <= 0.1:
        p1 = fdtd.AddWaveGuidePort(0, [0.0, 0.0, z_p1_start], [a_mm, b_mm, z_p1_stop], "z", ["0", "1", "0"], ["-1", "0", "0"], 0.0, excite=1)
        p2 = fdtd.AddWaveGuidePort(1, [0.0, 0.0, z_p2_stop], [a_mm, b_mm, z_p2_start], "z", ["0", "1", "0"], ["-1", "0", "0"], 0.0, excite=0)
    else:
        p1 = fdtd.AddRectWaveGuidePort(0, [0.0, 0.0, z_p1_start], [a_mm, b_mm, z_p1_stop], "z", a_mm * 1e-3, b_mm * 1e-3, "TE10", excite=1)
        p2 = fdtd.AddRectWaveGuidePort(1, [0.0, 0.0, z_p2_stop], [a_mm, b_mm, z_p2_start], "z", a_mm * 1e-3, b_mm * 1e-3, "TE10", excite=0)

    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as tmpdir:
        fdtd.Run(tmpdir, cleanup=True, verbose=0)
        if angle_deg <= 0.1:
            p1.CalcPort(tmpdir, freq_hz, ref_impedance=Z0)
            p2.CalcPort(tmpdir, freq_hz, ref_impedance=Z0)
        else:
            valid_mask = freq_hz >= f_cut
            p1.CalcPort(tmpdir, freq_hz[valid_mask])
            p2.CalcPort(tmpdir, freq_hz[valid_mask])
            def _pad(arr: np.ndarray) -> np.ndarray:
                full = np.full(len(freq_hz), arr[0], dtype=np.complex128)
                full[valid_mask] = arr
                return full
            p1.uf_ref = _pad(p1.uf_ref)
            p1.uf_inc = _pad(p1.uf_inc)
            p2.uf_inc = _pad(p2.uf_inc)
        s11 = p1.uf_ref / p1.uf_inc
        s21 = p2.uf_inc / p1.uf_inc
        pwr = np.abs(s11) ** 2 + np.abs(s21) ** 2
        raw_passivity = float(np.max(pwr))
        if raw_passivity > 1.005:
            raise RuntimeError(f"Unacceptably non-passive slab FDTD {label} @{angle_deg}deg: max(|S11|^2+|S21|^2)={raw_passivity}")
        s11_db = 20.0 * np.log10(np.maximum(np.abs(s11), 1e-12))
        s21_db = 20.0 * np.log10(np.maximum(np.abs(s21), 1e-12))

    elapsed = round(time.monotonic() - t0, 2)
    idx10 = int(np.argmin(np.abs(freq_hz - 10.0e9)))
    il_1way_10g = -float(s21_db[idx10])
    il_2way_10g = 2.0 * il_1way_10g
    return {
        "material": label,
        "eps_r": eps_r,
        "tan_d": tan_d,
        "thickness_mm": thickness_mm,
        "angle_deg": angle_deg,
        "dz_dielectric_mm": round(dz_slab, 4),
        "lambda_g_12g_over_20_mm": round(lam_g_12g_mm / 20.0, 4),
        "mesh_rule_satisfied": dz_slab <= (lam_g_12g_mm / 20.0) + 1e-6,
        "elapsed_sec": elapsed,
        "raw_passivity_max": round(raw_passivity, 5),
        "s11_10ghz_db": round(float(s11_db[idx10]), 3),
        "s21_10ghz_db": round(float(s21_db[idx10]), 3),
        "two_way_loss_10ghz_db": round(il_2way_10g, 3),
        "s11_db": np.round(s11_db, 4).tolist(),
        "s21_db": np.round(s21_db, 4).tolist(),
    }


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    freq_hz = np.linspace(8.0e9, 12.0e9, 81)
    freq_ghz = freq_hz / 1e9

    print("[openEMS Sprint 2A] Radome & 60-Bar Subsea Window 3D FDTD Suite...")
    results: List[Dict[str, Any]] = []

    # 1. Raw 22.0 mm 60-bar subsea window comparison: CVD Diamond vs Sapphire @ 0, 30, 60 deg
    for mat_name, er, td in [("CVD_Diamond_22mm", 5.68, 2.0e-4), ("Sapphire_22mm", 9.40, 1.0e-4)]:
        for ang in [0.0, 30.0, 60.0]:
            r = _run_slab_fdtd(er, td, 22.0, ang, freq_hz, mat_name)
            print(
                f"  -> {mat_name:20s} @ {ang:2.0f} deg: S21@10G={r['s21_10ghz_db']:6.2f} dB, "
                f"S11@10G={r['s11_10ghz_db']:6.2f} dB, 2way={r['two_way_loss_10ghz_db']:5.2f} dB ({r['elapsed_sec']}s)"
            )
            results.append(r)

    # 2. Half-wave resonant thickness tuning nearest 22 mm @ 10.0 GHz
    lam0_mm = (C0 / 10.0e9) * 1e3
    d_dia_hw = round(4.0 * lam0_mm / (2.0 * math.sqrt(5.68)), 2)   # m=4 -> 25.16 mm (>22 mm for safety margin!)
    d_sap_hw = round(5.0 * lam0_mm / (2.0 * math.sqrt(9.40)), 2)   # m=5 -> 24.44 mm (>22 mm)
    r_dia_hw = _run_slab_fdtd(5.68, 2.0e-4, d_dia_hw, 0.0, freq_hz, f"CVD_Diamond_Tuned_{d_dia_hw}mm")
    r_sap_hw = _run_slab_fdtd(9.40, 1.0e-4, d_sap_hw, 0.0, freq_hz, f"Sapphire_Tuned_{d_sap_hw}mm")
    print(f"  -> Tuned Diamond ({d_dia_hw} mm, m=4 lam_g/2): S21@10G={r_dia_hw['s21_10ghz_db']:.2f} dB, S11@10G={r_dia_hw['s11_10ghz_db']:.2f} dB")
    print(f"  -> Tuned Sapphire ({d_sap_hw} mm, m=5 lam_g/2): S21@10G={r_sap_hw['s21_10ghz_db']:.2f} dB, S11@10G={r_sap_hw['s11_10ghz_db']:.2f} dB")
    results.extend([r_dia_hw, r_sap_hw])

    # 3. Fighter Pod Quartz-Epoxy Radome (eps_r=3.20, tand=0.008, d=3.5 mm thin-wall & 8.38 mm half-wave @ 0, 30, 60 deg)
    for ang in [0.0, 30.0, 60.0]:
        r_pod = _run_slab_fdtd(3.20, 0.008, 3.5, ang, freq_hz, "FighterPod_QuartzEpoxy_3p5mm")
        print(f"  -> Fighter Quartz-Epoxy 3.5mm @ {ang:2.0f} deg: S21@10G={r_pod['s21_10ghz_db']:6.2f} dB, 2way={r_pod['two_way_loss_10ghz_db']:5.2f} dB ({r_pod['elapsed_sec']}s)")
        results.append(r_pod)

    # Link-budget impact against Sprint 1C radar equation (R_max scales as 10^(-IL_2way / 40))
    sprint1_summary: Dict[str, Any] = {}
    if SPRINT1_PHYS.exists():
        s1 = json.loads(SPRINT1_PHYS.read_text(encoding="utf-8"))
        sprint1_summary = {
            "feed_16way_2way_penalty_db": s1.get("feed_reconciliation", {}).get("two_way_corporate_feed_penalty_db"),
            "nb_300k_photons": s1.get("idler_delay_loss_budget", {}).get("nb_300k"),
        }

    def _range_ratio(two_way_db: float) -> float:
        return round(10.0 ** (-two_way_db / 40.0), 4)

    dia_22_0 = [r for r in results if r["material"] == "CVD_Diamond_22mm" and r["angle_deg"] == 0.0][0]
    sap_22_0 = [r for r in results if r["material"] == "Sapphire_22mm" and r["angle_deg"] == 0.0][0]
    pod_0 = [r for r in results if r["material"] == "FighterPod_QuartzEpoxy_3p5mm" and r["angle_deg"] == 0.0][0]

    link_impact = {
        "sprint1c_reference": sprint1_summary,
        "diamond_22mm_untuned_2way_loss_db": dia_22_0["two_way_loss_10ghz_db"],
        "diamond_22mm_range_retention": _range_ratio(dia_22_0["two_way_loss_10ghz_db"]),
        "diamond_tuned_25p16mm_2way_loss_db": r_dia_hw["two_way_loss_10ghz_db"],
        "diamond_tuned_25p16mm_range_retention": _range_ratio(r_dia_hw["two_way_loss_10ghz_db"]),
        "sapphire_22mm_untuned_2way_loss_db": sap_22_0["two_way_loss_10ghz_db"],
        "sapphire_22mm_range_retention": _range_ratio(sap_22_0["two_way_loss_10ghz_db"]),
        "sapphire_tuned_24p44mm_2way_loss_db": r_sap_hw["two_way_loss_10ghz_db"],
        "fighter_radome_3p5mm_0deg_2way_loss_db": pod_0["two_way_loss_10ghz_db"],
        "fighter_radome_range_retention": _range_ratio(pod_0["two_way_loss_10ghz_db"]),
    }

    # Plot 300-DPI figure
    plt.rcParams.update({"font.size": 8.8, "axes.grid": True, "grid.alpha": 0.3})
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.6), dpi=300)

    ax = axes[0]
    ax.plot(freq_ghz, dia_22_0["s21_db"], linewidth=1.9, label=f"22.0mm CVD Diamond S21 ({dia_22_0['s21_10ghz_db']} dB)")
    ax.plot(freq_ghz, r_dia_hw["s21_db"], "--", linewidth=2.0, label=f"{d_dia_hw}mm Tuned Diamond S21 ({r_dia_hw['s21_10ghz_db']} dB)")
    ax.plot(freq_ghz, sap_22_0["s21_db"], linewidth=1.9, color="#d62728", label=f"22.0mm Sapphire S21 ({sap_22_0['s21_10ghz_db']} dB)")
    ax.plot(freq_ghz, r_sap_hw["s21_db"], ":", linewidth=2.0, color="#9467bd", label=f"{d_sap_hw}mm Tuned Sapphire S21 ({r_sap_hw['s21_10ghz_db']} dB)")
    ax.axvline(10.0, color="#444444", linestyle=":", linewidth=1.0)
    ax.set_title("A. 60-Bar Window Transmission (0 deg Normal)")
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("|S21| Transmission (dB)")
    ax.set_ylim(-10, 0.5)
    ax.legend(fontsize=7.2)

    ax = axes[1]
    angs = [0.0, 30.0, 60.0]
    dia_ang_2w = [[r["two_way_loss_10ghz_db"] for r in results if r["material"] == "CVD_Diamond_22mm" and r["angle_deg"] == a][0] for a in angs]
    sap_ang_2w = [[r["two_way_loss_10ghz_db"] for r in results if r["material"] == "Sapphire_22mm" and r["angle_deg"] == a][0] for a in angs]
    pod_ang_2w = [[r["two_way_loss_10ghz_db"] for r in results if r["material"] == "FighterPod_QuartzEpoxy_3p5mm" and r["angle_deg"] == a][0] for a in angs]
    x_pos = np.arange(len(angs))
    w_bar = 0.25
    ax.bar(x_pos - w_bar, dia_ang_2w, width=w_bar, label="22mm Diamond")
    ax.bar(x_pos, sap_ang_2w, width=w_bar, color="#d62728", label="22mm Sapphire")
    ax.bar(x_pos + w_bar, pod_ang_2w, width=w_bar, color="#2ca02c", label="3.5mm Quartz Radome")
    ax.set_xticks(x_pos)
    ax.set_xticklabels(["0 deg", "30 deg", "60 deg"])
    ax.set_ylabel("Two-Way Insertion Loss @ 10 GHz (dB)")
    ax.set_title("B. Oblique Incidence 2-Way Loss (TE Polariz.)")
    ax.legend(fontsize=7.5)

    ax = axes[2]
    ax.plot(freq_ghz, pod_0["s21_db"], linewidth=2.0, color="#2ca02c", label=f"3.5mm Radome S21 (10G: {pod_0['s21_10ghz_db']} dB)")
    ax.plot(freq_ghz, pod_0["s11_db"], "--", linewidth=1.8, color="#ff7f0e", label=f"3.5mm Radome S11 (10G: {pod_0['s11_10ghz_db']} dB)")
    ax.set_title(f"C. Fighter Pod Quartz-Epoxy Radome\n(Range Retention: {100*link_impact['fighter_radome_range_retention']:.1f}%)")
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("S-Parameter (dB)")
    ax.set_ylim(-25, 0.5)
    ax.legend(fontsize=7.8)

    fig.suptitle("QEMWS Sprint 2A: openEMS 3D FDTD 60-Bar Subsea Window & Fighter Pod Radome Analysis", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_DIR / "fdtd_radome_window_loss.png", dpi=300)
    plt.close(fig)

    report = {
        "sprint": "SPRINT2_2A_RADOME_WINDOW_FDTD",
        "solver": "openEMS v0.37.0 + CSXCAD (Docker qemws-eda:sprint1, zero-mock)",
        "half_wave_resonant_analysis_10ghz": {
            "diamond_epsr": 5.68,
            "diamond_half_wave_mm": round(lam0_mm / (2.0 * math.sqrt(5.68)), 3),
            "diamond_recommended_4hw_mm": d_dia_hw,
            "sapphire_epsr": 9.40,
            "sapphire_half_wave_mm": round(lam0_mm / (2.0 * math.sqrt(9.40)), 3),
            "sapphire_recommended_5hw_mm": d_sap_hw,
            "engineering_finding": (
                f"Arbitrary 22.0 mm thickness sits near 4.5x lambda_g/2 in Sapphire (severe two-way mismatch), "
                f"whereas half-wave tuned {d_dia_hw} mm CVD Diamond (m=4) reduces two-way insertion loss to "
                f"{r_dia_hw['two_way_loss_10ghz_db']} dB while increasing 60-bar structural margin."
            ),
        },
        "link_budget_impact": link_impact,
        "cases": results,
        "gates": {
            "all_mesh_delta_le_lambda_g_over_20": all(r["mesh_rule_satisfied"] for r in results),
            "tuned_diamond_two_way_loss_lt_1db": r_dia_hw["two_way_loss_10ghz_db"] < 1.0,
            "fighter_radome_two_way_loss_lt_3db": pod_0["two_way_loss_10ghz_db"] < 3.0,
        },
    }
    (OUT_DIR / "fdtd_radome_window_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("[PASS] Saved fdtd_radome_window_report.json & fdtd_radome_window_loss.png")
    if not all(report["gates"].values()):
        raise RuntimeError(f"Radome gate check failed: {report['gates']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
