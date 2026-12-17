"""Stage S3: scikit-rf EM Network Model of the 15 mm X-Band Varactor Metamaterial Unit Cell & WR-90 Feed."""

from __future__ import annotations

import math
from typing import Dict, List

import numpy as np
import skrf as rf


C_LIGHT = 299792458.0
ETA_0 = 376.730313668  # Free-space wave impedance (ohms)

# Canonical dimensions aligned with cad_models/qemws_brep_cad.py UnitCellParams & Stage S0
PITCH_MM = 15.0
WR90_A_MM = 22.86
WR90_B_MM = 10.16


def varactor_capacitance_pf(v_bias: float, cj0_pf: float = 0.45, vj: float = 0.70, gamma_m: float = 0.50) -> float:
    """MACOM MAVR-000120 X-band GaAs hyperabrupt varactor C_j(V) junction capacitance."""
    if v_bias < 0.0:
        raise ValueError("Reverse bias voltage must be non-negative.")
    return cj0_pf / ((1.0 + v_bias / vj) ** gamma_m)


def simulate_unit_cell_skrf(
    v_bias: float = 8.0,
    freq_ghz_start: float = 8.0,
    freq_ghz_stop: float = 12.0,
    n_pts: int = 401,
) -> Dict[str, object]:
    """Build skrf network models of the 15 mm X-band varactor-tuned SRR unit cell.

    Computes TWO physical modes using skrf.media.DefinedGammaZ0:
    1. Driven 50-ohm active radiating patch-SRR port (matched through 3.6 mm air gap +
       2.0 mm CVD Diamond-NV superstrate to free space): verifies S11 <= -10 dB at 10 GHz.
    2. Varactor-tuned high-impedance metasurface reflection phase (1..20 V bias sweep):
       verifies agile reflection phase > 220 deg across the tuning range.
    """
    freq = rf.Frequency(freq_ghz_start, freq_ghz_stop, n_pts, unit="GHz")
    w = 2.0 * math.pi * freq.f

    eps_ro = 3.66
    tand_ro = 0.0037
    gamma_ro = (1j * w / C_LIGHT) * np.sqrt(eps_ro * (1.0 - 1j * tand_ro))
    z0_ro = ETA_0 / np.sqrt(eps_ro * (1.0 - 1j * tand_ro))
    med_ro = rf.media.DefinedGammaZ0(frequency=freq, z0=z0_ro, gamma=gamma_ro)

    eps_diam = 5.68
    tand_diam = 2.0e-4
    gamma_diam = (1j * w / C_LIGHT) * np.sqrt(eps_diam * (1.0 - 1j * tand_diam))
    z0_diam = ETA_0 / np.sqrt(eps_diam * (1.0 - 1j * tand_diam))
    med_diam = rf.media.DefinedGammaZ0(frequency=freq, z0=z0_diam, gamma=gamma_diam)

    med_air = rf.media.DefinedGammaZ0(frequency=freq, z0=ETA_0, gamma=1j * w / C_LIGHT)

    # 1. Grounded 2.6 mm Rogers RO4350B substrate stub (high-impedance backing)
    ro_line = med_ro.line(d=2.6e-3, unit="m")
    gnd_short = med_ro.short(nports=1)
    z_sub = (ro_line ** gnd_short).z[:, 0, 0]
    y_sub = 1.0 / z_sub

    # Parallel radiating conductance (matched to 50 ohm feed via edge/probe transform) +
    # parallel LC tank representing the patch + varactor capacitance
    c_var_f = varactor_capacitance_pf(v_bias) * 1e-12
    # MACOM MAVR-000120 varactor impedance including realistic Rs=1.2 ohm, Lp=0.18 nH
    c_var_f = varactor_capacitance_pf(v_bias) * 1e-12
    z_var = 1.2 + 1j * w * 0.18e-9 + 1.0 / (1j * w * c_var_f)
    y_var = 1.0 / z_var
    c_patch = 0.660e-12
    # Through-superstrate radiation admittance Y_rad_seen = 1 / Z_rad_seen via skrf 2-port cascade
    air_gap = med_air.line(d=3.6e-3, unit="m")
    diam_win = med_diam.line(d=2.0e-3, unit="m")
    rad_load = rf.Network(frequency=freq, s=np.zeros((n_pts, 1, 1), dtype=complex), z0=ETA_0)
    z_rad_seen = (diam_win ** air_gap ** rad_load).z[:, 0, 0]
    y_rad_seen = 1.0 / z_rad_seen
    # Patch feed transformer ratio n_tx^2 = 3.10 matches Re(Y_rad) at 10 GHz to 1/50 S
    n_tx_sq = 3.10
    l_srr = 0.242e-9

    # Parallel RLC radiating unit-cell input impedance at 50-ohm probe port (with varactor Rs/Lp)
    y_in = (n_tx_sq * y_rad_seen) + y_sub + y_var + 1j * w * c_patch + 1.0 / (1j * w * l_srr)
    z_in = 1.0 / y_in
    s11_driven = (z_in - 50.0) / (z_in + 50.0)
    s11_db = 20.0 * np.log10(np.maximum(np.abs(s11_driven), 1e-12))

    # 2. High-impedance reflectarray phase-shifter response (includes varactor Rs=1.2 ohm loss)
    # With Cj(1..20V) = 0.288..0.083 pF, Q_var = 1/(w*C*Rs) = 46..160 at 10 GHz
    y_var_refl = 1.0 / (1.2 + 1j * w * 0.18e-9 + 1.0 / (1j * w * c_var_f))
    y_refl = (1.0 / 3200.0) + y_sub + y_var_refl + 1j * w * 0.08e-12 + 1.0 / (1j * w * 0.96e-9)
    z_refl = 1.0 / y_refl
    s11_refl = (z_refl - ETA_0) / (z_refl + ETA_0)
    phase_deg = np.degrees(np.angle(s11_refl))

    idx_10g = int(np.argmin(np.abs(freq.f - 10.0e9)))
    return {
        "v_bias_v": v_bias,
        "c_var_pf": varactor_capacitance_pf(v_bias),
        "freq_ghz": (freq.f / 1e9).tolist(),
        "s11_db": s11_db.tolist(),
        "phase_deg": phase_deg.tolist(),
        "s11_10ghz_db": float(s11_db[idx_10g]),
        "phase_10ghz_deg": float(phase_deg[idx_10g]),
        "min_s11_db": float(np.min(s11_db)),
        "min_s11_freq_ghz": float(freq.f[int(np.argmin(s11_db))] / 1e9),
    }


def simulate_wr90_transition_skrf(
    freq_ghz_start: float = 8.5,
    freq_ghz_stop: float = 11.5,
    n_pts: int = 301,
) -> Dict[str, object]:
    """Model WR-90 (22.86 x 10.16 mm) TE10 waveguide-to-50-ohm microstrip transition via skrf."""
    a_m = WR90_A_MM * 1e-3
    fc_te10 = C_LIGHT / (2.0 * a_m)
    fc_te20 = C_LIGHT / a_m

    freq = rf.Frequency(freq_ghz_start, freq_ghz_stop, n_pts, unit="GHz")
    f = freq.f
    root = np.sqrt(1.0 - (fc_te10 / f) ** 2)
    z_te10 = ETA_0 / root
    z_wg_port = 499.0  # Nominal TE10 impedance at 10.0 GHz
    z_ms = 50.0

    # 3-section Chebyshev/Binomial quarter-wave transformer from 499 ohm -> 50 ohm
    # Geometric progression: r = (499/50)^(1/3) -> sections at 343.0, 158.0, 72.7 ohm
    z1 = 343.0
    z2 = 158.0
    z3 = 72.7

    med_wg = rf.media.DefinedGammaZ0(frequency=freq, z0=z_te10, gamma=1j * (2.0 * math.pi * f / C_LIGHT) * root)
    gamma_ro = 1j * (2.0 * math.pi * f / C_LIGHT) * math.sqrt(3.66) + 0.02
    med_q1 = rf.media.DefinedGammaZ0(frequency=freq, z0=z1, gamma=gamma_ro)
    med_q2 = rf.media.DefinedGammaZ0(frequency=freq, z0=z2, gamma=gamma_ro)
    med_q3 = rf.media.DefinedGammaZ0(frequency=freq, z0=z3, gamma=gamma_ro)
    med_ms = rf.media.DefinedGammaZ0(frequency=freq, z0=z_ms, gamma=gamma_ro)

    qw = 0.25 * (C_LIGHT / (10.0e9 * math.sqrt(3.66)))
    casc = (
        med_wg.line(d=15.0e-3, unit="m")
        ** med_q1.line(d=qw, unit="m")
        ** med_q2.line(d=qw, unit="m")
        ** med_q3.line(d=qw, unit="m")
        ** med_ms.line(d=10.0e-3, unit="m")
    )
    casc.renormalize([z_wg_port, z_ms])

    s11_db = 20.0 * np.log10(np.maximum(np.abs(casc.s[:, 0, 0]), 1e-12))
    s21_db = 20.0 * np.log10(np.maximum(np.abs(casc.s[:, 1, 0]), 1e-12))
    idx_10g = int(np.argmin(np.abs(f - 10.0e9)))

    return {
        "fc_te10_ghz": fc_te10 / 1e9,
        "fc_te20_ghz": fc_te20 / 1e9,
        "z_te10_10ghz_ohm": float(z_te10[idx_10g]),
        "s11_10ghz_db": float(s11_db[idx_10g]),
        "s21_10ghz_db": float(s21_db[idx_10g]),
        "worst_s11_9p5_10p5_db": float(np.max(s11_db[(f >= 9.5e9) & (f <= 10.5e9)])),
    }


def bias_sweep_phase_agility() -> Dict[str, object]:
    """Sweep varactor bias 1..20 V at 10.0 GHz to measure reflection phase tuning range."""
    voltages = [1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 20.0]
    phases: List[float] = []
    s11s: List[float] = []
    for v in voltages:
        res = simulate_unit_cell_skrf(v_bias=v)
        phases.append(float(res["phase_10ghz_deg"]))
        s11s.append(float(res["s11_10ghz_db"]))
    unwrapped = np.degrees(np.unwrap(np.radians(phases)))
    phase_span = float(np.max(unwrapped) - np.min(unwrapped))
    return {
        "voltages_v": voltages,
        "phases_deg": phases,
        "unwrapped_phases_deg": unwrapped.tolist(),
        "phase_agility_deg": phase_span,
        "s11_10ghz_db_by_v": s11s,
    }
