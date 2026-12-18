"""Stage U5 Visual PCB Evidence Generator (12-Layer RO4350B Stackup & 700 W Power Tree Diagrams)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt


PDR_DIR = Path(__file__).resolve().parent
PCB_DIR = PDR_DIR / "pcb"
HW_DIR = PDR_DIR.parent


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


s4_pt = _load("u5_s4_pt", HW_DIR / "04_pcb_electronics/power_tree.py")
s4_fm = _load("u5_s4_fm", HW_DIR / "04_pcb_electronics/reliability_fmeca.py")


def generate_stackup_diagram() -> Dict[str, Any]:
    """Render 12-layer Rogers RO4350B + Isola FR408HR controlled-impedance stackup diagram."""
    PCB_DIR.mkdir(parents=True, exist_ok=True)
    stack = json.loads((HW_DIR / "04_pcb_electronics/stackup_12layer.json").read_text(encoding="utf-8"))
    imp = s4_pt.verify_microstrip_impedance_skrf()

    fig, ax = plt.subplots(figsize=(11.5, 7.2), dpi=300)
    y = 0.0
    layer_colors = {
        "signal": "#f59e0b",
        "plane": "#d97706",
    }
    for lyr in reversed(stack["layers"]):
        th_diel = float(lyr["dielectric_mm"])
        if th_diel > 0.0:
            dcol = "#e2d9c5" if "RO4350B" in lyr["dielectric_below"] else "#bbf7d0"
            h_vis = max(0.35, th_diel * 2.2)
            ax.add_patch(patches.Rectangle((1.2, y), 5.6, h_vis, facecolor=dcol, edgecolor="#475569", lw=0.8))
            ax.text(4.0, y + h_vis * 0.5, f"{lyr['dielectric_below']} ({th_diel:.3f} mm, er={lyr['er']:.2f})", ha="center", va="center", fontsize=7.8, color="#1e293b")
            y += h_vis

        th_cu = float(lyr["thickness_mm"])
        h_cu = max(0.24, th_cu * 4.5)
        ax.add_patch(patches.Rectangle((1.0, y), 6.0, h_cu, facecolor=layer_colors[lyr["type"]], edgecolor="#0f172a", lw=0.9))
        ax.text(0.85, y + h_cu * 0.5, f"L{lyr['idx']} {lyr['name']}", ha="right", va="center", fontsize=8.2, fontweight="bold")
        ax.text(7.15, y + h_cu * 0.5, f"{lyr['copper_oz']} oz Cu ({th_cu:.3f} mm, {lyr['type'].upper()})", ha="left", va="center", fontsize=7.8)
        y += h_cu

    ax.set_xlim(-1.8, 10.6)
    ax.set_ylim(-0.3, y + 0.6)
    ax.axis("off")
    ax.set_title(
        f"QEMWS 12-Layer RO4350B / FR408HR Hybrid PCB Stackup ({stack['board_thickness_mm']} mm ENIG)\n"
        f"L1/L12 X-Band Microstrip Z0 = {imp['z0_10ghz_ohm']:.3f} Ohm @ 10 GHz (w=0.523 mm, loss={imp['loss_db_per_cm']:.3f} dB/cm)",
        fontsize=11, fontweight="bold",
    )
    fig.tight_layout()
    fig.savefig(PCB_DIR / "stackup_diagram.png", dpi=300)
    plt.close(fig)
    return imp


def generate_power_tree_diagram() -> Dict[str, Any]:
    """Render 700.0 W multi-domain power architecture (Air 28V / Sea 440VAC / Land 24V)."""
    PCB_DIR.mkdir(parents=True, exist_ok=True)
    tree = s4_pt.compute_power_tree()

    fig, ax = plt.subplots(figsize=(13.0, 6.8), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 72)
    ax.axis("off")

    def box(x, y, w, h, title, sub, fc="#f1f5f9", ec="#0284c7"):
        ax.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6", facecolor=fc, edgecolor=ec, lw=1.6))
        ax.text(x + w * 0.5, y + h * 0.63, title, ha="center", va="center", fontsize=8.8, fontweight="bold", color="#0f172a")
        ax.text(x + w * 0.5, y + h * 0.28, sub, ha="center", va="center", fontsize=7.6, color="#334155")

    # Domain Input Buses
    box(2, 54, 22, 11, "AIR: 28 VDC Bus", "MIL-STD-704F (25.0 A nom)", "#e0f2fe", "#0284c7")
    box(2, 34, 22, 11, "SEA: 440 VAC 3-Ph", "MIL-STD-1399-300B (Vienna PFC)", "#e0f2fe", "#0284c7")
    box(2, 14, 22, 11, "LAND: 24/28 VDC", "MIL-STD-1275E (29.2 A @ 24V)", "#e0f2fe", "#0284c7")

    # Protection & Primary ChiP Bricks
    box(31, 34, 22, 30, "Protection + Vicor ChiP\n700.0 W Prime Input", "2x LTC4364 Surge Stoppers\n2x DCM3623T50M53 (48V)\n2x DCM3623T50M26 (24V)\nConv Loss = 70.0 W (90% eff)", "#fef3c7", "#d97706")

    # Subsystem Load Branches (Sum = 630 W + 70 W loss = 700 W)
    loads = [
        ("RF Front-End (16x QPA1111 + LNA)", "28V_PA / 5V_LNA | 260.0 W", "#dcfce7", "#16a34a"),
        ("532 nm OBIS Optical Pump + TEC", "12V_TEC / 5V_LD | 140.0 W", "#dcfce7", "#16a34a"),
        ("XCZU49DR RFSoC + 4x LTM4644", "0.85V / 1.8V / 1.2V | 115.0 W", "#e0e7ff", "#4f46e5"),
        ("Micropump GA-T23 Coolant Loop", "24V_COOL | 55.0 W", "#f3e8ff", "#7e22ce"),
        ("Timepix3 + 2x QSFP28 Optics", "3.3V / 1.8V | 35.0 W", "#e0e7ff", "#4f46e5"),
        ("0.2544 T Helmholtz Bias Driver", "12V_COIL | 25.0 W", "#f3e8ff", "#7e22ce"),
    ]
    y_top = 60
    for idx, (t, s, fc, ec) in enumerate(loads):
        yc = y_top - idx * 10.5
        box(64, yc, 33, 8.2, t, s, fc, ec)
        ax.annotate("", xy=(63.2, yc + 4.1), xytext=(53.8, 49.0), arrowprops=dict(arrowstyle="->", color="#475569", lw=1.3))

    for y_bus in (59.5, 39.5, 19.5):
        ax.annotate("", xy=(30.2, 49.0), xytext=(24.8, y_bus), arrowprops=dict(arrowstyle="->", color="#0284c7", lw=1.6))

    ax.set_title("QEMWS Multi-Domain 700.0 W Power Distribution Architecture (630.0 W Useful DC + 70.0 W Conversion Loss)", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(PCB_DIR / "power_tree_diagram.png", dpi=300)
    plt.close(fig)
    return tree


def main() -> int:
    imp = generate_stackup_diagram()
    tree = generate_power_tree_diagram()
    fmeca = s4_fm.compute_mtbf_and_fmeca(
        HW_DIR / "04_pcb_electronics/reliability_fmeca_report.json",
        HW_DIR / "04_pcb_electronics/reliability_fmeca_table.md",
    )
    print(json.dumps({
        "microstrip_z0_ohm": imp["z0_10ghz_ohm"],
        "prime_input_w": tree["total_prime_input_w"],
        "mtbf_airborne_fighter_hr": fmeca["environments"]["Airborne_Uninhabited_Fighter_AUF"]["mtbf_hours"],
        "mtbf_subsea_hr": fmeca["environments"]["Subsea_Pressure_Hull_NU"]["mtbf_hours"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
