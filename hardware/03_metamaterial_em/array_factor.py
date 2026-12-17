"""Stage S3: 16x16 X-Band Conformal Array Factor, Beam Steering & Sidelobe Solver."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
from scipy.signal.windows import taylor

from .unit_cell_sim import (
    C_LIGHT,
    PITCH_MM,
    bias_sweep_phase_agility,
    simulate_unit_cell_skrf,
    simulate_wr90_transition_skrf,
)


def compute_16x16_array_pattern(
    scan_theta_deg: float = 0.0,
    scan_phi_deg: float = 0.0,
    freq_hz: float = 10.0e9,
    n_x: int = 16,
    n_y: int = 16,
    pitch_m: float = PITCH_MM * 1e-3,
    taper_sll_db: float = 30.0,
) -> Dict[str, object]:
    """Compute exact 2D planar phased-array factor & active element pattern across +/-90 deg."""
    lam = C_LIGHT / freq_hz
    k = 2.0 * math.pi / lam
    d_over_lam = pitch_m / lam

    # Grating-lobe-free maximum scan angle limit: sin(theta_max) < lambda/d - 1
    max_sin_gl_free = lam / pitch_m - 1.0
    max_gl_free_deg = 90.0 if max_sin_gl_free >= 1.0 else math.degrees(math.asin(max(0.0, max_sin_gl_free)))

    # 2D separable Taylor amplitude weights for low sidelobes
    wx = taylor(n_x, nbar=4, sll=taper_sll_db, norm=False)
    wy = taylor(n_y, nbar=4, sll=taper_sll_db, norm=False)
    weights = np.outer(wx, wy)
    weights /= np.sum(weights)

    # Element coordinates centered at origin
    xs = (np.arange(n_x) - 0.5 * (n_x - 1)) * pitch_m
    ys = (np.arange(n_y) - 0.5 * (n_y - 1)) * pitch_m
    xx, yy = np.meshgrid(xs, ys, indexing="ij")

    th0 = math.radians(scan_theta_deg)
    ph0 = math.radians(scan_phi_deg)
    u0 = math.sin(th0) * math.cos(ph0)
    v0 = math.sin(th0) * math.sin(ph0)

    # Steering excitation phase
    exc = weights * np.exp(-1j * k * (xx * u0 + yy * v0))

    # Evaluate E-plane principal cut (phi = scan_phi_deg, theta in [-89, +89] deg)
    thetas_deg = np.linspace(-89.0, 89.0, 1781)
    thetas_rad = np.radians(thetas_deg)
    u = np.sin(thetas_rad) * math.cos(ph0)
    v = np.sin(thetas_rad) * math.sin(ph0)

    # Vectorized array factor sum
    phase_term = np.exp(1j * k * (xx[:, :, None] * u[None, None, :] + yy[:, :, None] * v[None, None, :]))
    af = np.sum(exc[:, :, None] * phase_term, axis=(0, 1))
    # Active element factor ~ cos(theta)^0.65 in E-field (cos^1.3 in power)
    ef = np.cos(thetas_rad) ** 0.65
    pat = np.abs(af * ef)
    pat_db = 20.0 * np.log10(np.maximum(pat / np.max(pat), 1e-12))

    peak_idx = int(np.argmax(pat_db))
    actual_peak_deg = float(thetas_deg[peak_idx])

    # Measure sidelobe level outside actual mainlobe (half-null width scales as 1/cos(theta0))
    mainlobe_half_deg = 12.0 / max(math.cos(th0), 0.35)
    sidelobe_mask = np.abs(thetas_deg - actual_peak_deg) > mainlobe_half_deg
    max_sll_db = float(np.max(pat_db[sidelobe_mask]))
    scan_loss_db = float(10.0 * math.log10(max(math.cos(th0) ** 1.3, 1e-6)))

    return {
        "scan_theta_cmd_deg": scan_theta_deg,
        "actual_peak_deg": actual_peak_deg,
        "d_over_lambda": d_over_lam,
        "grating_lobe_free_limit_deg": max_gl_free_deg,
        "grating_lobe_free_at_60deg": max_gl_free_deg >= 60.0,
        "max_sidelobe_db": max_sll_db,
        "scan_loss_db": scan_loss_db,
        "taper_efficiency": float((np.sum(weights) ** 2) / (n_x * n_y * np.sum(weights ** 2))),
    }


def generate_em_specs(output_path: Path | None = None) -> Dict[str, object]:
    """Run all S3 EM simulations and write em_specs.json."""
    uc_nom = simulate_unit_cell_skrf(v_bias=8.0)
    sweep = bias_sweep_phase_agility()
    wr90 = simulate_wr90_transition_skrf()
    af_0 = compute_16x16_array_pattern(scan_theta_deg=0.0)
    af_p60 = compute_16x16_array_pattern(scan_theta_deg=60.0)
    af_m60 = compute_16x16_array_pattern(scan_theta_deg=-60.0)

    specs: Dict[str, object] = {
        "stage": "S3_METAMATERIAL_EM",
        "frequency_ghz": 10.0,
        "unit_cell_pitch_mm": PITCH_MM,
        "unit_cell_nominal_8v": {
            "v_bias_v": uc_nom["v_bias_v"],
            "c_var_pf": uc_nom["c_var_pf"],
            "s11_10ghz_db": uc_nom["s11_10ghz_db"],
            "min_s11_db": uc_nom["min_s11_db"],
            "min_s11_freq_ghz": uc_nom["min_s11_freq_ghz"],
        },
        "varactor_bias_sweep": sweep,
        "wr90_feed_transition": {
            "fc_te10_ghz": wr90["fc_te10_ghz"],
            "fc_te20_ghz": wr90["fc_te20_ghz"],
            "z_te10_10ghz_ohm": wr90["z_te10_10ghz_ohm"],
            "s11_10ghz_db": wr90["s11_10ghz_db"],
            "s21_10ghz_db": wr90["s21_10ghz_db"],
            "worst_s11_9p5_10p5_db": wr90["worst_s11_9p5_10p5_db"],
        },
        "array_16x16_patterns": {
            "broadside_0deg": af_0,
            "steered_plus_60deg": af_p60,
            "steered_minus_60deg": af_m60,
        },
    }

    if output_path is not None:
        output_path.write_text(json.dumps(specs, indent=2), encoding="utf-8")
    return specs


if __name__ == "__main__":
    out_p = Path(__file__).resolve().parent / "em_specs.json"
    res = generate_em_specs(out_p)
    print(
        f"S3 EM | UnitCell S11@10GHz={res['unit_cell_nominal_8v']['s11_10ghz_db']:.2f} dB | "
        f"PhaseSpan={res['varactor_bias_sweep']['phase_agility_deg']:.1f} deg | "
        f"WR90 S11={res['wr90_feed_transition']['s11_10ghz_db']:.2f} dB | "
        f"Broadside SLL={res['array_16x16_patterns']['broadside_0deg']['max_sidelobe_db']:.2f} dB"
    )
