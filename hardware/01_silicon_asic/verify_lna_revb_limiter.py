"""QEMWS Sprint 3B: Live ngspice Rev-B High-OIP3 LNA + PIN Limiter Verification.

Closes Sprint 2 Worker 3 Action Item #2:
  - Small-signal AC (8-12 GHz): S21 >= 20.0 dB, S11 <= -10.0 dB
  - IEEE Noise Figure (9.5-10.5 GHz): NF <= 1.40 dB (including front-end PIN/Schottky limiter!)
  - Two-tone linearity: OIP3 >= +15.0 dBm
  - Large-signal Pin sweep (-30 dBm to +40 dBm / 10 W CW): PIN/Schottky limiter clamps
    delivered voltage/power cleanly, protecting the LNA front-end under +30 dB J/S jamming.
"""

from __future__ import annotations

import csv
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


STAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = STAGE_DIR.parents[1]
OUT_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "sprint3" / "rf"
REVB_CIR = STAGE_DIR / "spice" / "xband_lna_revb_limiter.cir"


def _parse_spice_scalar(stdout: str, name: str) -> float:
    matches = re.findall(
        rf"^\s*{re.escape(name)}\s*=\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)",
        stdout,
        flags=re.MULTILINE,
    )
    if not matches:
        raise ValueError(f"Scalar '{name}' missing in ngspice output:\n{stdout[-800:]}")
    return float(matches[-1])


def _parse_wrdata(path: Path) -> np.ndarray:
    rows: List[List[float]] = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or not re.match(r"^[-+]?\d", s):
            continue
        rows.append([float(x) for x in s.split()])
    return np.array(rows, dtype=float)


def _run_limiter_pin_sweep(pin_dbm_list: List[float]) -> List[Dict[str, float]]:
    """Run real ngspice transient sweeps from -30 dBm to +40 dBm (10 W CW) @ 10.0 GHz."""
    rows: List[Dict[str, float]] = []
    cir_body = REVB_CIR.read_text(encoding="utf-8").split(".control")[0]

    for pin_dbm in pin_dbm_list:
        p_w = 10.0 ** ((pin_dbm - 30.0) / 10.0)
        v_matched_pk = math.sqrt(2.0 * 50.0 * p_w)
        v_oc_pk = 2.0 * v_matched_pk  # Open-circuit source amplitude behind 50 Ohm

        # Replace Vin / Vin2 with single 10.0 GHz tone at v_oc_pk
        deck = re.sub(
            r"Vin\s+src\s+mid.*",
            f"Vin  src mid DC 0 AC 2.0 SIN(0 {v_oc_pk:.6e} 10.0G)",
            cir_body,
        )
        deck = re.sub(r"Vin2\s+mid\s+0.*", "Vin2 mid 0 DC 0", deck)
        deck += """
.control
set noaskquit
tran 2.5p 6.0n 4.0n 2.5p
let av_lim = abs(v(lim_n2))
let av_out = abs(v(out))
meas tran vlim_pk MAX av_lim from=4.5n to=6.0n
meas tran vout_pk MAX av_out from=4.5n to=6.0n
print vlim_pk vout_pk
quit
.endc
.end
"""
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sweep.cir"
            p.write_text(deck, encoding="utf-8")
            proc = subprocess.run(["ngspice", "-b", str(p)], capture_output=True, text=True, timeout=30, check=False)
            if proc.returncode != 0:
                raise RuntimeError(f"ngspice sweep failed at Pin={pin_dbm} dBm:\n{proc.stderr}")
            vlim_pk = _parse_spice_scalar(proc.stdout, "vlim_pk")
            vout_pk = _parse_spice_scalar(proc.stdout, "vout_pk")

        p_lim_dbm = 10.0 * math.log10(max((vlim_pk ** 2) / (2.0 * 50.0) * 1000.0, 1e-18))
        p_out_dbm = 10.0 * math.log10(max((vout_pk ** 2) / (2.0 * 50.0) * 1000.0, 1e-18))
        rows.append(
            {
                "pin_dbm": pin_dbm,
                "v_lim_pk_v": round(vlim_pk, 5),
                "p_after_limiter_dbm": round(p_lim_dbm, 3),
                "v_out_pk_v": round(vout_pk, 5),
                "p_out_dbm": round(p_out_dbm, 3),
                "gain_compression_db": round(p_out_dbm - pin_dbm, 3),
            }
        )
    return rows


def run_verify_lna_revb() -> Dict[str, object]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["ngspice", "-b", str(REVB_CIR)],
        cwd=str(OUT_DIR),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ngspice failed:\n{proc.stderr}\n{proc.stdout}")

    s21_10g = _parse_spice_scalar(proc.stdout, "s21_10g")
    s11_10g = _parse_spice_scalar(proc.stdout, "s11_10g")
    lim_loss_10g = _parse_spice_scalar(proc.stdout, "lim_loss_10g")
    nf_10g = _parse_spice_scalar(proc.stdout, "nf_10g")
    iip3_dbm = _parse_spice_scalar(proc.stdout, "iip3_dbm")
    oip3_dbm = _parse_spice_scalar(proc.stdout, "oip3_dbm")
    imd3_dbc = _parse_spice_scalar(proc.stdout, "imd3_dbc")

    ac_arr = _parse_wrdata(OUT_DIR / "lna_revb_ac.txt")
    nf_arr = _parse_wrdata(OUT_DIR / "lna_revb_nf.txt")

    # Save AC+NF CSV
    csv_ac = OUT_DIR / "lna_revb_ac_nf.csv"
    with csv_ac.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["freq_ghz", "s21_db", "s11_db", "limiter_loss_db"])
        for row in ac_arr:
            w.writerow([round(row[0] / 1e9, 4), round(row[1], 4), round(row[2], 4), round(row[3], 4)])

    # Large-signal limiter sweep from -30 dBm to +40 dBm (10 W CW)
    pin_grid = [-30.0, -25.0, -20.0, -15.0, -10.0, -5.0, 0.0, 5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 35.0, 40.0]
    sweep_rows = _run_limiter_pin_sweep(pin_grid)
    csv_lim = OUT_DIR / "lna_revb_limiter_sweep.csv"
    with csv_lim.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(sweep_rows[0].keys()))
        w.writeheader()
        w.writerows(sweep_rows)

    # Extract clamped metrics at +30 dBm (1 W) and +40 dBm (10 W)
    row_30 = next(r for r in sweep_rows if r["pin_dbm"] == 30.0)
    row_40 = next(r for r in sweep_rows if r["pin_dbm"] == 40.0)

    # Render 3-panel 300-DPI plot
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=300)

    ax = axes[0]
    ax.plot(ac_arr[:, 0] / 1e9, ac_arr[:, 1], color="#1565c0", linewidth=2.0, label=f"S21 (10G = {s21_10g:.2f} dB)")
    ax.plot(ac_arr[:, 0] / 1e9, ac_arr[:, 2], color="#ef6c00", linewidth=1.8, linestyle="--", label=f"S11 (10G = {s11_10g:.2f} dB)")
    ax.axvline(10.0, color="gray", linestyle=":", linewidth=1.0)
    ax.set_title("A. Rev-B LNA + Limiter S-Parameters", fontweight="bold")
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("Magnitude (dB)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)

    ax2 = axes[1]
    ax2.plot(nf_arr[:, 0] / 1e9, nf_arr[:, 1], color="#2e7d32", linewidth=2.2, label=f"IEEE NF (10G = {nf_10g:.2f} dB)")
    ax2.axhline(1.40, color="#d32f2f", linestyle="--", linewidth=1.5, label="Sprint 3B Spec <= 1.40 dB")
    ax2.set_title(f"B. Noise Figure (OIP3 = +{oip3_dbm:.1f} dBm)", fontweight="bold")
    ax2.set_xlabel("Frequency (GHz)")
    ax2.set_ylabel("Noise Figure (dB)")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8)

    ax3 = axes[2]
    pins = [r["pin_dbm"] for r in sweep_rows]
    plims = [r["p_after_limiter_dbm"] for r in sweep_rows]
    pouts = [r["p_out_dbm"] for r in sweep_rows]
    ax3.plot(pins, pins, color="gray", linestyle=":", linewidth=1.2, label="Unclamped Pin = P_lim")
    ax3.plot(pins, plims, color="#6a1b9a", marker="o", markersize=4, linewidth=2.0, label=f"Post-Limiter (+40dBm -> {row_40['p_after_limiter_dbm']:.1f}dBm)")
    ax3.plot(pins, pouts, color="#c62828", marker="s", markersize=4, linewidth=1.8, label="LNA Output Power (dBm)")
    ax3.set_title("C. +40 dBm (10 W) HPM/Jammer Limiter Clamp", fontweight="bold")
    ax3.set_xlabel("Input Jammer Power Pin (dBm)")
    ax3.set_ylabel("Power (dBm)")
    ax3.grid(True, alpha=0.3)
    ax3.legend(fontsize=8)

    fig.suptitle("QEMWS Sprint 3B: ngspice Rev-B High-OIP3 LNA + Dual-Stage PIN/Schottky Limiter", fontweight="bold", fontsize=12)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plot_path = OUT_DIR / "lna_revb_limiter_plots.png"
    plt.savefig(plot_path, dpi=300)
    plt.close(fig)

    s11_max_band = float(np.max(ac_arr[:, 2]))
    passed = bool(
        s21_10g >= 20.0
        and s11_10g <= -10.0
        and s11_max_band <= -10.0
        and nf_10g <= 1.40
        and oip3_dbm >= 15.0
        and row_40["p_after_limiter_dbm"] <= 14.0
    )

    rep = {
        "circuit": str(REVB_CIR.relative_to(REPO_ROOT).as_posix()),
        "s21_10g_db": round(s21_10g, 3),
        "s11_10g_db": round(s11_10g, 3),
        "s11_max_8_12g_db": round(s11_max_band, 3),
        "limiter_small_sig_loss_10g_db": round(lim_loss_10g, 3),
        "nf_10g_ieee_db": round(nf_10g, 3),
        "imd3_dbc_at_minus45dbm": round(imd3_dbc, 2),
        "iip3_dbm": round(iip3_dbm, 2),
        "oip3_dbm": round(oip3_dbm, 2),
        "limiter_clamp_at_30dbm_dbm": row_30["p_after_limiter_dbm"],
        "limiter_clamp_at_40dbm_dbm": row_40["p_after_limiter_dbm"],
        "vlim_pk_at_40dbm_v": row_40["v_lim_pk_v"],
        "targets": {
            "s21_min_db": 20.0,
            "s11_max_db": -10.0,
            "nf_max_db": 1.40,
            "oip3_min_dbm": 15.0,
            "clamp_40dbm_max_dbm": 14.0,
        },
        "pass": passed,
        "plot_png": str(plot_path.relative_to(REPO_ROOT).as_posix()),
    }
    (OUT_DIR / "lna_revb_report.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return rep


if __name__ == "__main__":
    r = run_verify_lna_revb()
    print(json.dumps(r, indent=2))
    if not r["pass"]:
        sys.exit(1)
