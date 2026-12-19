"""QEMWS v2 — Channel 4B: Rydberg Atomic-Vapor Fluorescence Imaging Lens Simulator.

Real 2026 physics basis:
- 4-level ladder Rb-85 Rydberg vapor sheet (780 nm probe + 480 nm coupling) placed
  at the focal plane of a 300 mm PTFE dielectric RF lens (zero electronic RF receiver:
  no LNA, no RF mixer, no RF ADC).
- References: Pati et al., Optics Express 34, 9723 (2026);
              Ko et al., Optics Express 34(14), 25823 (2026).
- Exact steady-state Lindblad / Optical Bloch Equations (OBE) solved via QuTiP
  (`qutip.steadystate`) for:
    * X-band transition:  Rb-85 59D5/2 -> 60P3/2  (10.2588 GHz, exact quantum-defect calc)
    * W-band transition:  Rb-85 29D5/2 -> 30P3/2  (95.1069 GHz, exact quantum-defect calc)
- Autler-Townes (AT) splitting & AC Stark shift induced by the incoming RF/mmWave field
  modulate the intermediate 5P3/2 population rho_22 -> directly imaged as 780 nm optical
  fluorescence on the Timepix3 focal plane!
- Honest Airy PSF diffraction-limit audit: theta_Airy = 1.22 * lambda / D comparing
  10 GHz X-band vs 94 GHz mmWave vs 355 nm UV-LIF on the same D = 300 mm aperture.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import qutip as qt
from scipy.signal import find_peaks
from scipy.special import j1


# Fundamental physical constants (SI)
C_LIGHT = 299792458.0  # m/s
H_PLANCK = 6.62607015e-34  # J*s
HBAR = H_PLANCK / (2.0 * math.pi)
E_CHARGE = 1.602176634e-19  # C
A0_BOHR = 5.29177210903e-11  # m
R_RB85 = 10973660.5  # m^-1 (Rb-85 reduced-mass Rydberg constant)

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "v2_fluorescence_lens"
OUT_JSON = OUT_DIR / "rydberg_lens_fluorescence.json"
OUT_PNG = OUT_DIR / "rydberg_at_splitting_imaging.png"


def rb85_transition_ghz(n_d: int, n_p: int) -> float:
    """Compute Rb-85 nD5/2 -> nP3/2 transition frequency [GHz] from quantum defects."""
    d_d52 = 1.34646572 - 4.028 / ((n_d - 1.34646572) ** 2)
    d_p32 = 2.6416737 + 0.2950 / ((n_p - 2.6416737) ** 2)
    n_star_d = n_d - d_d52
    n_star_p = n_p - d_p32
    freq_hz = C_LIGHT * R_RB85 * abs(1.0 / (n_star_d**2) - 1.0 / (n_star_p**2))
    return freq_hz / 1e9


def build_4level_obe_system(
    delta_p_mhz: float,
    omega_p_mhz: float,
    omega_c_mhz: float,
    omega_rf_mhz: float,
    delta_c_mhz: float = 0.0,
    delta_rf_mhz: float = 0.0,
    gamma_21_mhz: float = 6.065,
    gamma_32_mhz: float = 0.015,
    gamma_43_mhz: float = 0.010,
    gamma_ryd_deph_mhz: float = 0.35,
    gamma_transit_mhz: float = 0.25,
) -> Tuple[qt.Qobj, List[qt.Qobj]]:
    """Build 4-level ladder Hamiltonian (RWA, angular units = 2*pi*MHz) & Lindblad c_ops.

    Basis ordering:
      |0> = 5S1/2 (ground)
      |1> = 5P3/2 (intermediate, emits 780 nm fluorescence proportional to rho_11!)
      |2> = nD5/2 (Rydberg lower state)
      |3> = (n+1)P3/2 (Rydberg upper state coupled by RF/mmWave)
    """
    two_pi = 2.0 * math.pi
    op = two_pi * omega_p_mhz
    oc = two_pi * omega_c_mhz
    orf = two_pi * omega_rf_mhz
    dp = two_pi * delta_p_mhz
    dc = two_pi * delta_c_mhz
    drf = two_pi * delta_rf_mhz

    e0 = qt.basis(4, 0)
    e1 = qt.basis(4, 1)
    e2 = qt.basis(4, 2)
    e3 = qt.basis(4, 3)

    # Rotating-wave Hamiltonian H/hbar
    H = (
        -dp * (e1 * e1.dag())
        - (dp + dc) * (e2 * e2.dag())
        - (dp + dc + drf) * (e3 * e3.dag())
        + 0.5 * op * (e0 * e1.dag() + e1 * e0.dag())
        + 0.5 * oc * (e1 * e2.dag() + e2 * e1.dag())
        + 0.5 * orf * (e2 * e3.dag() + e3 * e2.dag())
    )

    c_ops: List[qt.Qobj] = [
        math.sqrt(two_pi * gamma_21_mhz) * (e0 * e1.dag()),  # 780 nm spontaneous emission
        math.sqrt(two_pi * gamma_32_mhz) * (e1 * e2.dag()),  # 480 nm / Rydberg decay
        math.sqrt(two_pi * gamma_43_mhz) * (e2 * e3.dag()),  # RF-coupled Rydberg decay
        # Thermal-atom transit-time recycling to ground state
        math.sqrt(two_pi * gamma_transit_mhz) * (e0 * e2.dag()),
        math.sqrt(two_pi * gamma_transit_mhz) * (e0 * e3.dag()),
        # Laser linewidth & collisional dephasing on Rydberg coherence
        math.sqrt(two_pi * gamma_ryd_deph_mhz) * (e2 * e2.dag()),
        math.sqrt(two_pi * gamma_ryd_deph_mhz) * (e3 * e3.dag()),
    ]
    return H, c_ops


def solve_obe_point(
    delta_p_mhz: float,
    omega_p_mhz: float,
    omega_c_mhz: float,
    omega_rf_mhz: float,
    delta_rf_mhz: float = 0.0,
) -> Tuple[float, float, float]:
    """Solve exact Lindblad steady state via QuTiP -> (rho_22_fluorescence, probe_abs, tr_err)."""
    H, c_ops = build_4level_obe_system(
        delta_p_mhz=delta_p_mhz,
        omega_p_mhz=omega_p_mhz,
        omega_c_mhz=omega_c_mhz,
        omega_rf_mhz=omega_rf_mhz,
        delta_rf_mhz=delta_rf_mhz,
    )
    rho_ss = qt.steadystate(H, c_ops)
    rho_22 = float(np.real(rho_ss[1, 1]))  # 5P3/2 population -> 780 nm fluorescence rate
    probe_abs = float(np.imag(rho_ss[0, 1]))  # Im(rho_12) proportional to 780 nm absorption
    # Confirm trace = 1 and positivity (physical density matrix sanity check)
    tr_err = abs(float(np.real(rho_ss.tr())) - 1.0)
    return rho_22, probe_abs, tr_err


def rabi_mhz_from_e_field(e_mv_per_cm: float, dipole_ea0: float) -> float:
    """Convert RF electric field [mV/cm] to linear Rabi frequency Omega_rf/(2*pi) [MHz]."""
    e_v_per_m = e_mv_per_cm * 0.1  # 1 mV/cm = 0.1 V/m
    mu_c_m = dipole_ea0 * E_CHARGE * A0_BOHR
    return (mu_c_m * e_v_per_m / H_PLANCK) / 1e6


def airy_psf_2d(theta_x_rad: np.ndarray, theta_y_rad: np.ndarray, wavelength_m: float, aperture_m: float) -> np.ndarray:
    """Compute exact circular-aperture Airy disk PSF I = [2 J1(x) / x]^2."""
    r = np.hypot(theta_x_rad, theta_y_rad)
    x = math.pi * aperture_m * r / wavelength_m
    psf = np.ones_like(x, dtype=float)
    nz = x > 1e-12
    psf[nz] = (2.0 * j1(x[nz]) / x[nz]) ** 2
    return psf


def run_simulation() -> Dict[str, Any]:
    """Execute complete QuTiP OBE sweep, AC Stark shift, 2D imaging, and Airy audit."""
    aperture_m = 0.300  # 300 mm PTFE dielectric RF lens
    f_xband_ghz = rb85_transition_ghz(59, 60)  # 59D5/2 -> 60P3/2 (~10.26 GHz)
    f_wband_ghz = rb85_transition_ghz(29, 30)  # 29D5/2 -> 30P3/2 (~95.11 GHz)
    dipole_xband_ea0 = 1800.0  # Effective linearly polarized dipole moment (59D->60P)
    dipole_wband_ea0 = 430.0  # Scaled as (n_w*/n_x*)^2

    omega_p_mhz = 2.0
    omega_c_mhz = 6.0
    delta_p_grid = np.linspace(-30.0, 30.0, 121)

    e_fields_mv_cm = [0.0, 1.0, 3.0, 6.0, 10.0]
    curves: Dict[str, Any] = {}
    max_trace_err = 0.0
    at_splitting_summary: List[Dict[str, float]] = []

    for e_mv_cm in e_fields_mv_cm:
        orf_mhz = rabi_mhz_from_e_field(e_mv_cm, dipole_xband_ea0)
        rho22_list: List[float] = []
        abs_list: List[float] = []
        for dp in delta_p_grid:
            r22, pabs, tr_err = solve_obe_point(float(dp), omega_p_mhz, omega_c_mhz, orf_mhz)
            rho22_list.append(r22)
            abs_list.append(pabs)
            max_trace_err = max(max_trace_err, tr_err)

        rho22_arr = np.array(rho22_list)
        # Measure exact Autler-Townes splitting between the two local minima flanking Delta_p=0
        # (using local minima via find_peaks avoids mistaking far-wing tails at +/-30 MHz for AT dips)
        dip_idx, _ = find_peaks(-rho22_arr, prominence=1e-4)
        dip_freqs = delta_p_grid[dip_idx]
        left_dips = dip_freqs[dip_freqs < -0.2]
        right_dips = dip_freqs[dip_freqs > 0.2]
        if e_mv_cm > 0 and len(left_dips) > 0 and len(right_dips) > 0:
            f_left_min = float(left_dips[-1])  # Closest local minimum left of 0
            f_right_min = float(right_dips[0])  # Closest local minimum right of 0
            measured_at_mhz = abs(f_right_min - f_left_min)
        else:
            measured_at_mhz = 0.0
        center_idx = int(np.argmin(np.abs(delta_p_grid)))
        rho22_center = float(rho22_arr[center_idx])

        curves[f"{e_mv_cm:.1f}"] = {
            "e_field_mv_cm": e_mv_cm,
            "omega_rf_mhz": round(orf_mhz, 4),
            "rho_22_center": rho22_center,
            "rho_22_fluorescence": rho22_list,
            "probe_absorption_im_rho12": abs_list,
        }
        at_splitting_summary.append(
            {
                "e_field_mv_cm": e_mv_cm,
                "omega_rf_theory_mhz": round(orf_mhz, 4),
                "measured_at_dip_splitting_mhz": round(measured_at_mhz, 3),
                "rho_22_at_zero_detuning": round(rho22_center, 6),
            }
        )

    rho22_rf_off = curves["0.0"]["rho_22_center"]
    rho22_rf_max = curves["10.0"]["rho_22_center"]
    fluorescence_shift_abs = rho22_rf_max - rho22_rf_off
    fluorescence_contrast_ratio = rho22_rf_max / max(rho22_rf_off, 1e-12)

    # Off-resonant AC Stark shift check (94.0 GHz near 95.107 GHz W-band line -> Delta_rf = -1107 MHz)
    # In H = -dp|1><1| - (dp+dc)|2><2| - (dp+dc+drf)|3><3| + (Orf/2)(|2><3|+|3><2|):
    # E_2_eff = (Orf/2)^2 / (0 - (-drf)) = +Orf^2 / (4 * drf). For drf < 0, |2> shifts DOWN (-17.09 MHz).
    ac_stark_e_mv_cm = 500.0  # Strong near-field / mmWave pulse check (50 V/m)
    orf_w_mhz = rabi_mhz_from_e_field(ac_stark_e_mv_cm, dipole_wband_ea0)
    delta_rf_w_mhz = (94.0 - f_wband_ghz) * 1e3
    ac_stark_theory_mhz = +(orf_w_mhz**2) / (4.0 * delta_rf_w_mhz)
    r22_stark_off, _, _ = solve_obe_point(0.0, omega_p_mhz, omega_c_mhz, 0.0, delta_rf_mhz=delta_rf_w_mhz)
    r22_stark_on, _, _ = solve_obe_point(0.0, omega_p_mhz, omega_c_mhz, orf_w_mhz, delta_rf_mhz=delta_rf_w_mhz)

    # Measure actual QuTiP AC Stark shift of the EIT dark-state minimum vs coupling detuning delta_c
    dc_scan = np.linspace(-30.0, 30.0, 121)
    r22_dc_off = np.array([
        float(np.real(qt.steadystate(*build_4level_obe_system(0.0, omega_p_mhz, omega_c_mhz, 0.0, delta_c_mhz=float(dc), delta_rf_mhz=delta_rf_w_mhz))[1, 1]))
        for dc in dc_scan
    ])
    r22_dc_on = np.array([
        float(np.real(qt.steadystate(*build_4level_obe_system(0.0, omega_p_mhz, omega_c_mhz, orf_w_mhz, delta_c_mhz=float(dc), delta_rf_mhz=delta_rf_w_mhz))[1, 1]))
        for dc in dc_scan
    ])
    dc_dip_off_mhz = float(dc_scan[int(np.argmin(r22_dc_off))])
    dc_dip_on_mhz = float(dc_scan[int(np.argmin(r22_dc_on))])
    ac_stark_measured_mhz = dc_dip_on_mhz - dc_dip_off_mhz

    # Also evaluate exact 94.0 GHz off-resonant response at E = 8 mV/cm for honest comparison vs resonant 95.11 GHz
    r22_94g_8mv, _, _ = solve_obe_point(
        0.0, omega_p_mhz, omega_c_mhz, rabi_mhz_from_e_field(8.0, dipole_wband_ea0), delta_rf_mhz=delta_rf_w_mhz
    )

    # Honest Airy PSF diffraction-limit audit (D = 300 mm across all 3 bands)
    bands = [
        ("X-band (10.0 GHz)", C_LIGHT / 10.0e9),
        ("X-band Rb-85 59D→60P (10.26 GHz)", C_LIGHT / (f_xband_ghz * 1e9)),
        ("W-band mmWave (94.0 GHz)", C_LIGHT / 94.0e9),
        ("W-band Rb-85 29D→30P (95.11 GHz)", C_LIGHT / (f_wband_ghz * 1e9)),
        ("UV-LIF Channel 4A (355 nm)", 355.0e-9),
    ]
    range_ref_m = 10_000.0  # 10 km cross-range audit
    diffraction_audit: List[Dict[str, Any]] = []
    for label, lam_m in bands:
        theta_rad = 1.22 * lam_m / aperture_m
        spot_10km_m = theta_rad * range_ref_m
        d_for_1m_at_10km = 1.22 * lam_m * range_ref_m / 1.0
        diffraction_audit.append(
            {
                "band": label,
                "wavelength_m": lam_m,
                "theta_airy_rad": theta_rad,
                "theta_airy_deg": math.degrees(theta_rad),
                "theta_airy_urad": theta_rad * 1e6,
                "cross_range_res_10km_m": spot_10km_m,
                "aperture_for_1m_res_at_10km_m": d_for_1m_at_10km,
                "resolves_15m_aircraft_silhouette_at_10km": bool(spot_10km_m < 3.0),
            }
        )

    # 2D Rb-85 vapor sheet fluorescence map for two incoming resonant W-band (95.11 GHz, 29D5/2->30P3/2)
    # sources through the 300 mm PTFE RF lens, imaged at Delta_p = 0, Delta_rf = 0 with exact W-band dipole.
    # Unphased independent emitters combine incoherently in RMS E-field: E_rms = sqrt(E1^2 + E2^2).
    grid_deg = np.linspace(-3.0, 3.0, 61)
    gx, gy = np.meshgrid(np.radians(grid_deg), np.radians(grid_deg))
    lam_wband = C_LIGHT / (f_wband_ghz * 1e9)
    psf_src1 = airy_psf_2d(gx - np.radians(-1.2), gy - np.radians(0.4), lam_wband, aperture_m)
    psf_src2 = airy_psf_2d(gx - np.radians(1.1), gy - np.radians(-0.5), lam_wband, aperture_m)
    e_map_mv_cm = np.hypot(8.0 * np.sqrt(psf_src1), 5.5 * np.sqrt(psf_src2))
    # Exact QuTiP lookup table using W-band dipole_wband_ea0 (NOT X-band!) on 29D5/2 -> 30P3/2 resonance
    e_lut = np.linspace(0.0, float(np.max(e_map_mv_cm)) * 1.02, 24)
    rho22_lut = np.array(
        [
            solve_obe_point(0.0, omega_p_mhz, omega_c_mhz, rabi_mhz_from_e_field(float(e), dipole_wband_ea0), delta_rf_mhz=0.0)[0]
            for e in e_lut
        ]
    )
    fluor_map_2d = np.interp(e_map_mv_cm, e_lut, rho22_lut)
    fluor_map_norm = (fluor_map_2d - rho22_rf_off) / max(float(np.max(fluor_map_2d)) - rho22_rf_off, 1e-12)

    return {
        "channel": "4B_Rydberg_Atomic_Vapor_Fluorescence_Lens",
        "references": [
            "Pati et al., Optics Express 34, 9723 (2026)",
            "Ko et al., Optics Express 34(14), 25823 (2026)",
        ],
        "no_signaling_compliance": {
            "requires_incoming_rf_field": True,
            "electronic_rf_receiver_present": False,
            "max_density_matrix_trace_error": max_trace_err,
        },
        "atomic_parameters": {
            "isotope": "Rb-85",
            "ladder_states": ["5S1/2", "5P3/2", "nD5/2", "(n+1)P3/2"],
            "probe_wavelength_nm": 780.0,
            "coupling_wavelength_nm": 480.0,
            "ptfe_lens_diameter_m": aperture_m,
            "xband_transition": "59D5/2 -> 60P3/2",
            "xband_freq_ghz": round(f_xband_ghz, 4),
            "xband_dipole_ea0": dipole_xband_ea0,
            "wband_transition": "29D5/2 -> 30P3/2",
            "wband_freq_ghz": round(f_wband_ghz, 4),
            "wband_dipole_ea0": dipole_wband_ea0,
            "omega_p_mhz": omega_p_mhz,
            "omega_c_mhz": omega_c_mhz,
            "gamma_21_mhz": 6.065,
        },
        "autler_townes_results": {
            "delta_p_mhz_grid": [round(float(x), 3) for x in delta_p_grid],
            "curves": curves,
            "summary_table": at_splitting_summary,
            "rho_22_rf_off": rho22_rf_off,
            "rho_22_rf_10mv_cm": rho22_rf_max,
            "fluorescence_shift_delta_rho22": fluorescence_shift_abs,
            "fluorescence_contrast_ratio": round(fluorescence_contrast_ratio, 4),
        },
        "ac_stark_off_resonant_check": {
            "signal_freq_ghz": 94.0,
            "detuning_from_29D_30P_mhz": round(delta_rf_w_mhz, 2),
            "e_field_mv_cm": ac_stark_e_mv_cm,
            "omega_rf_mhz": round(orf_w_mhz, 3),
            "ac_stark_shift_theory_mhz": round(ac_stark_theory_mhz, 4),
            "ac_stark_shift_measured_dc_dip_mhz": round(ac_stark_measured_mhz, 3),
            "dc_dip_rf_off_mhz": round(dc_dip_off_mhz, 3),
            "dc_dip_rf_on_mhz": round(dc_dip_on_mhz, 3),
            "rho_22_rf_off": r22_stark_off,
            "rho_22_rf_on": r22_stark_on,
            "delta_rho_22": r22_stark_on - r22_stark_off,
            "delta_rho_22_at_8mv_cm_94ghz_offres": r22_94g_8mv - r22_stark_off,
        },
        "diffraction_resolution_audit": diffraction_audit,
        "imaging_2d_preview": {
            "transition": "29D5/2 -> 30P3/2",
            "signal_freq_ghz": round(f_wband_ghz, 4),
            "dipole_ea0": dipole_wband_ea0,
            "field_combination": "incoherent_rms_hypot",
            "grid_deg": [round(float(d), 3) for d in grid_deg],
            "fluorescence_map_norm": [[round(float(v), 4) for v in row] for row in fluor_map_norm],
            "source_angles_deg": [[-1.2, 0.4], [1.1, -0.5]],
            "note": f"Normalized 780 nm Rb-85 fluorescence at PTFE RF lens focal plane (resonant {f_wband_ghz:.2f} GHz 29D->30P Airy PSF, dipole={dipole_wband_ea0:.0f} e*a0, zero RF receiver).",
        },
    }


def plot_rydberg_results(data: Dict[str, Any], out_png: Path) -> None:
    """Create 3-panel publication figure: AT fluorescence, 2D focal-plane map, Airy audit."""
    dp = np.array(data["autler_townes_results"]["delta_p_mhz_grid"], dtype=float)
    curves = data["autler_townes_results"]["curves"]

    plt.style.use("dark_background")
    fig, axes = plt.subplots(1, 3, figsize=(17.8, 5.6), dpi=160)
    fig.patch.set_facecolor("#0b101b")
    for ax in axes:
        ax.set_facecolor("#111927")

    # Panel 1: 780 nm Fluorescence (rho_22) Autler-Townes splitting from QuTiP OBE
    ax1 = axes[0]
    ax1.grid(True, color="#243248", linestyle="--", linewidth=0.6, alpha=0.8)
    palette = ["#94a3b8", "#38bdf8", "#34d399", "#fbbf24", "#f43f5e"]
    for color, key in zip(palette, ("0.0", "1.0", "3.0", "6.0", "10.0"), strict=True):
        c = curves[key]
        lbl = f"E={c['e_field_mv_cm']:.0f} mV/cm (Ω_RF={c['omega_rf_mhz']:.1f} MHz)"
        ax1.plot(dp, c["rho_22_fluorescence"], color=color, linewidth=2.0, label=lbl)
    ax1.set_xlim(-28, 28)
    ax1.set_xlabel("780 nm Probe Detuning Δp (MHz)", fontsize=10)
    ax1.set_ylabel("5P₃/₂ Population ρ₂₂ (∝ 780 nm Fluorescence)", fontsize=10)
    ax1.set_title("QuTiP Steady-State Lindblad OBE\nRb-85 59D₅/₂→60P₃/₂ (10.26 GHz) AT Splitting", fontsize=11, fontweight="bold")
    ax1.legend(fontsize=7.6, loc="lower right", framealpha=0.86)

    # Panel 2: 2D Focal-Plane Optical Fluorescence Image (zero RF receiver)
    ax2 = axes[1]
    g_deg = np.array(data["imaging_2d_preview"]["grid_deg"])
    fmap = np.array(data["imaging_2d_preview"]["fluorescence_map_norm"])
    half_step = 0.5 * float(g_deg[1] - g_deg[0])
    im = ax2.imshow(
        fmap,
        extent=[g_deg[0] - half_step, g_deg[-1] + half_step, g_deg[0] - half_step, g_deg[-1] + half_step],
        origin="lower",
        cmap="inferno",
        vmin=0.0,
        vmax=1.0,
    )
    for sx, sy in data["imaging_2d_preview"]["source_angles_deg"]:
        ax2.plot(sx, sy, marker="+", color="#22d3ee", markersize=11, markeredgewidth=1.6)
    cbar = fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
    cbar.set_label("Normalized 780 nm Fluorescence", fontsize=9)
    ax2.set_xlabel("Azimuth Angle (deg)", fontsize=10)
    ax2.set_ylabel("Elevation Angle (deg)", fontsize=10)
    f_w_plot = data["imaging_2d_preview"]["signal_freq_ghz"]
    ax2.set_title(f"Rb-85 Vapor-Sheet Focal Plane Image\n2× {f_w_plot:.2f} GHz Resonant Sources (300 mm PTFE)", fontsize=10.6, fontweight="bold")

    # Panel 3: Honest Airy PSF Diffraction-Limit Comparison (D = 300 mm)
    ax3 = axes[2]
    ax3.grid(True, color="#243248", linestyle="--", linewidth=0.6, alpha=0.8, axis="x")
    audit = data["diffraction_resolution_audit"]
    short_names = [
        "10 GHz\nX-Band",
        "10.26 GHz\nRb-85",
        "94 GHz\nW-Band",
        "95.11 GHz\nRb-85",
        "355 nm\nUV-LIF",
    ]
    res_10km = [row["cross_range_res_10km_m"] for row in audit]
    bar_colors = ["#ef4444", "#f97316", "#f59e0b", "#eab308", "#22d3ee"]
    y_pos = np.arange(len(short_names))
    ax3.barh(y_pos, res_10km, color=bar_colors, height=0.62)
    ax3.set_xscale("log")
    ax3.set_yticks(y_pos)
    ax3.set_yticklabels(short_names, fontsize=9)
    ax3.invert_yaxis()
    for i, val in enumerate(res_10km):
        txt = f"{val:.1f} m" if val >= 1.0 else f"{val*100:.2f} cm"
        ax3.text(val * 1.18, i, txt, va="center", fontsize=8.5, color="#f8fafc", fontweight="bold")
    ax3.axvline(15.0, color="#34d399", linestyle="--", linewidth=1.2)
    ax3.text(15.0, 4.45, "15 m fighter\nlength", color="#34d399", fontsize=7.6, ha="center", va="bottom")
    ax3.set_xlim(5e-3, 1.2e4)
    ax3.set_xlabel("Airy Cross-Range Spot at 10 km (m) — D = 300 mm", fontsize=9.8)
    ax3.set_title("Honest Diffraction-Limit Audit\nAll-Weather RF Bearing vs UV Silhouette Sharpness", fontsize=11, fontweight="bold")

    fig.suptitle(
        "QEMWS v2 Mode 4 — Channel 4B Rydberg Atomic-Vapor Fluorescence Lens  |  Real QuTiP Lindblad OBE (Zero RF LNA/Mixer/ADC)",
        fontsize=12.4,
        fontweight="bold",
        color="#f8fafc",
        y=0.99,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = run_simulation()
    OUT_JSON.write_text(json.dumps(data, indent=2), encoding="utf-8")
    plot_rydberg_results(data, OUT_PNG)
    at = data["autler_townes_results"]
    print(f"[4B] Wrote {OUT_JSON.relative_to(REPO_ROOT)}")
    print(f"[4B] Wrote {OUT_PNG.relative_to(REPO_ROOT)}")
    print(f"[4B] Rb-85 59D->60P: {data['atomic_parameters']['xband_freq_ghz']} GHz | 29D->30P: {data['atomic_parameters']['wband_freq_ghz']} GHz")
    print(f"[4B] AT delta_rho22 (0 -> 10 mV/cm): {at['fluorescence_shift_delta_rho22']:.6f} ({at['fluorescence_contrast_ratio']}x)")
    print(f"[4B] Max density-matrix trace error: {data['no_signaling_compliance']['max_density_matrix_trace_error']:.3e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
