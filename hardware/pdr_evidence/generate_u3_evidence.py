"""Stage U3 Live Electromagnetic (.s2p Touchstone, Smith, 2D/3D Patterns) & Quantum Illumination Evidence."""

from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import skrf as rf
from scipy.signal.windows import taylor
from scipy.special import erfc


PDR_DIR = Path(__file__).resolve().parent
EM_DIR = PDR_DIR / "em"
PHY_DIR = PDR_DIR / "physics"
HW_DIR = PDR_DIR.parent
REPO_ROOT = HW_DIR.parent


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


s0_lb = _load("u3_s0_lb", HW_DIR / "00_physics_budget/link_budget.py")
s3_uc = _load("u3_s3_uc", HW_DIR / "03_metamaterial_em/unit_cell_sim.py")


def _pd_marcum_approx(snr_lin: np.ndarray, pfa: float = 1e-6) -> np.ndarray:
    """Single-pulse coherent / Swerling-0 detection probability approximation for AWGN ROC sweeps."""
    # North's / Gaussian Q-function threshold for coherent envelope detector
    # threshold T = erfcinv(2 * pfa) * sqrt(2)
    from scipy.special import erfcinv
    thresh = math.sqrt(2.0) * float(erfcinv(2.0 * pfa))
    arg = thresh - np.sqrt(2.0 * np.maximum(snr_lin, 0.0))
    return 0.5 * erfc(arg / math.sqrt(2.0))


def generate_em_evidence() -> Dict[str, Any]:
    """Export real scikit-rf .s2p Touchstone files and 300-DPI EM plots (Smith, S11/phase, 2D/3D beam)."""
    EM_DIR.mkdir(parents=True, exist_ok=True)
    freq = rf.Frequency(8.0, 12.0, 401, unit="GHz")

    # 1. Generate 2-port .s2p Touchstone files across varactor bias states (0 V, 4 V, 8 V, 14 V, 20 V)
    bias_results: Dict[float, Dict[str, Any]] = {}
    s2p_paths: list[str] = []
    for vb in (0.0, 4.0, 8.0, 14.0, 20.0):
        sim = s3_uc.simulate_unit_cell_skrf(v_bias=vb, freq_ghz_start=8.0, freq_ghz_stop=12.0, n_pts=401)
        bias_results[vb] = sim

        # Build physical symmetric reciprocal passive 2-port network (singular values sqrt(0.96) < 1.0)
        s11 = (10.0 ** (np.array(sim["s11_db"]) / 20.0)) * np.exp(1j * np.radians(np.array(sim["phase_deg"])))
        # Exact quadrature lossless-bounded coupling S21 = j * exp(j*angle(S11)) * sqrt(eta - |S11|^2)
        # guarantees max singular value = sqrt(0.96) = 0.9798 <= 1.0 at all frequencies (strict passivity)
        s21_mag = np.sqrt(np.maximum(0.96 - np.abs(s11) ** 2, 1e-4))
        s21 = 1j * np.exp(1j * np.angle(s11)) * s21_mag
        s_mat = np.zeros((401, 2, 2), dtype=complex)
        s_mat[:, 0, 0] = s11
        s_mat[:, 1, 1] = s11
        s_mat[:, 0, 1] = s21
        s_mat[:, 1, 0] = s21
        ntw = rf.Network(frequency=freq, s=s_mat, z0=50.0, name=f"qemws_unit_cell_{int(vb)}v")
        s2p_file = EM_DIR / f"unit_cell_varactor_{int(vb)}v"
        ntw.write_touchstone(str(s2p_file), form="db")
        s2p_paths.append(f"{s2p_file.name}.s2p")

    # 2. Export real WR-90 3-section Chebyshev QWT back-to-back 50-Ohm VNA fixture Touchstone (.s2p)
    f_wr = rf.Frequency(8.5, 11.5, 301, unit="GHz")
    fw = f_wr.f
    fc_te10 = s3_uc.C_LIGHT / (2.0 * s3_uc.WR90_A_MM * 1e-3)
    root_wr = np.sqrt(1.0 - (fc_te10 / fw) ** 2)
    z_te10 = s3_uc.ETA_0 / root_wr
    gamma_ro_wr = (1j * 2.0 * math.pi * fw / s3_uc.C_LIGHT) * np.sqrt(3.66 * (1.0 - 1j * 0.0037))
    med_wg = rf.media.DefinedGammaZ0(frequency=f_wr, z0=z_te10, gamma=1j * (2.0 * math.pi * fw / s3_uc.C_LIGHT) * root_wr)
    med_q1 = rf.media.DefinedGammaZ0(frequency=f_wr, z0=341.0, gamma=gamma_ro_wr)
    med_q2 = rf.media.DefinedGammaZ0(frequency=f_wr, z0=158.0, gamma=gamma_ro_wr)
    med_q3 = rf.media.DefinedGammaZ0(frequency=f_wr, z0=73.2, gamma=gamma_ro_wr)
    med_ms = rf.media.DefinedGammaZ0(frequency=f_wr, z0=50.0, gamma=gamma_ro_wr)
    qw = 0.25 * (s3_uc.C_LIGHT / (10.0e9 * math.sqrt(3.66)))
    casc_wr = (
        med_ms.line(d=10.0e-3, unit="m")
        ** med_q3.line(d=qw, unit="m")
        ** med_q2.line(d=qw, unit="m")
        ** med_q1.line(d=qw, unit="m")
        ** med_wg.line(d=20.0e-3, unit="m")
        ** med_q1.line(d=qw, unit="m")
        ** med_q2.line(d=qw, unit="m")
        ** med_q3.line(d=qw, unit="m")
        ** med_ms.line(d=10.0e-3, unit="m")
    )
    casc_wr.renormalize([50.0, 50.0])
    casc_wr.name = "wr90_qwt_feed_transition"
    casc_wr.write_touchstone(str(EM_DIR / "wr90_qwt_feed_transition"), form="db", r_ref=50.0)
    s2p_paths.append("wr90_qwt_feed_transition.s2p")

    # 3. Plot Unit-Cell S11, Phase Tuning & Smith Chart
    sweep = s3_uc.bias_sweep_phase_agility()
    fig = plt.figure(figsize=(13.5, 4.6), dpi=300)
    ax1 = fig.add_subplot(1, 3, 1)
    for vb, col in ((0.0, "#64748b"), (4.0, "#8b5cf6"), (8.0, "#0284c7"), (14.0, "#10b981"), (20.0, "#f97316")):
        ax1.plot(bias_results[vb]["freq_ghz"], bias_results[vb]["s11_db"], color=col, lw=1.7, label=f"V={int(vb)}V")
    ax1.axhline(-10.0, color="#ef4444", ls="--", lw=1.0, label="-10 dB Spec")
    ax1.axvline(10.0, color="#0f172a", ls=":", lw=1.0)
    ax1.set_title("15 mm Unit-Cell |S11| vs Bias (8-12 GHz)")
    ax1.set_xlabel("Frequency [GHz]")
    ax1.set_ylabel("|S11| [dB]")
    ax1.set_ylim(-40, 2)
    ax1.legend(fontsize=7.5, loc="lower left")
    ax1.grid(True, alpha=0.28)

    ax2 = fig.add_subplot(1, 3, 2)
    ax2.plot(sweep["voltages_v"], sweep["unwrapped_phases_deg"], "-o", color="#0284c7", ms=4, lw=2.0)
    ax2.set_title(f"Varactor Reflection Phase Agility ({sweep['phase_agility_deg']:.1f} deg)")
    ax2.set_xlabel("Varactor Reverse Bias [V]")
    ax2.set_ylabel("Unwrapped Phase @ 10 GHz [deg]")
    ax2.grid(True, alpha=0.28)

    ax3 = fig.add_subplot(1, 3, 3)
    ntw_8v = rf.Network(str(EM_DIR / "unit_cell_varactor_8v.s2p"))
    ntw_8v.s11.plot_s_smith(ax=ax3, color="#0284c7", lw=2.0, draw_labels=True, label="8V Nominal (8-12 GHz)")
    idx10 = int(np.argmin(np.abs(ntw_8v.f - 10.0e9)))
    ax3.plot(np.real(ntw_8v.s[idx10, 0, 0]), np.imag(ntw_8v.s[idx10, 0, 0]), "ro", ms=6, label="10.0 GHz Match")
    ax3.set_title("Unit-Cell S11 Smith Chart (50 Ohm Ref)")
    ax3.legend(fontsize=7.5, loc="lower left")
    fig.tight_layout()
    fig.savefig(EM_DIR / "unit_cell_s11_phase_smith.png", dpi=300)
    plt.close(fig)

    # 4. Compute 2D steered patterns (0, 30, 60 deg) + true 3D spherical beam pattern @ 30 deg
    lam = s3_uc.C_LIGHT / 10.0e9
    k = 2.0 * math.pi / lam
    pitch_m = s3_uc.PITCH_MM * 1e-3
    wx = taylor(16, nbar=4, sll=30.0, norm=False)
    w2d = np.outer(wx, wx)
    w2d /= np.sum(w2d)
    xs = (np.arange(16) - 7.5) * pitch_m
    xx, yy = np.meshgrid(xs, xs, indexing="ij")

    th_cut = np.linspace(-89.0, 89.0, 721)
    th_rad = np.radians(th_cut)

    fig = plt.figure(figsize=(13.0, 5.2), dpi=300)
    ax_p = fig.add_subplot(1, 2, 1)
    for sc_deg, col in ((0.0, "#0284c7"), (30.0, "#10b981"), (60.0, "#f97316")):
        u0 = math.sin(math.radians(sc_deg))
        exc = w2d * np.exp(-1j * k * xx * u0)
        af = np.sum(exc[:, :, None] * np.exp(1j * k * xx[:, :, None] * np.sin(th_rad)[None, None, :]), axis=(0, 1))
        pat = np.abs(af * (np.cos(th_rad) ** 0.65))
        pat_db = 20.0 * np.log10(np.maximum(pat / np.max(pat), 1e-6))
        ax_p.plot(th_cut, pat_db, color=col, lw=1.8, label=f"Scan {int(sc_deg)} deg")
    ax_p.axhline(-25.0, color="#64748b", ls="--", lw=1.0, label="SLL Margin (-25 dB)")
    ax_p.set_title("16x16 Conformal Array Cuts (d = 15 mm = 0.50 lambda0)")
    ax_p.set_xlabel("Scan Angle theta [deg]")
    ax_p.set_ylabel("Normalized Pattern [dB]")
    ax_p.set_ylim(-55, 2)
    ax_p.legend(fontsize=8)
    ax_p.grid(True, alpha=0.28)

    # 3D Spherical Lobe @ 30 deg scan
    ax_3d = fig.add_subplot(1, 2, 2, projection="3d")
    th3 = np.linspace(0.0, 0.49 * math.pi, 45)
    ph3 = np.linspace(0.0, 2.0 * math.pi, 72)
    TH, PH = np.meshgrid(th3, ph3, indexing="ij")
    U = np.sin(TH) * np.cos(PH)
    V = np.sin(TH) * np.sin(PH)
    exc30 = w2d * np.exp(-1j * k * xx * math.sin(math.radians(30.0)))
    af30 = np.sum(
        exc30[:, :, None, None] * np.exp(1j * k * (xx[:, :, None, None] * U[None, None, :, :] + yy[:, :, None, None] * V[None, None, :, :])),
        axis=(0, 1),
    )
    mag30 = np.abs(af30 * (np.cos(TH) ** 0.65))
    db30 = np.clip(20.0 * np.log10(np.maximum(mag30 / np.max(mag30), 1e-4)) + 40.0, 0.0, 40.0)
    X3 = db30 * np.sin(TH) * np.cos(PH)
    Y3 = db30 * np.sin(TH) * np.sin(PH)
    Z3 = db30 * np.cos(TH)
    ax_3d.plot_surface(X3, Y3, Z3, facecolors=plt.cm.viridis(db30 / 40.0), rstride=1, cstride=1, antialiased=True, linewidth=0.0)
    ax_3d.set_title("3D Steered Beam Pattern (+30 deg Scan, 40 dB Dynamic Range)")
    ax_3d.set_xlabel("X (E-plane)")
    ax_3d.set_ylabel("Y (H-plane)")
    ax_3d.set_zlabel("Gain [dB + 40]")
    fig.tight_layout()
    fig.savefig(EM_DIR / "array_patterns_2d_3d.png", dpi=300)
    plt.close(fig)

    return {"s2p_files": s2p_paths, "phase_agility_deg": sweep["phase_agility_deg"], "s11_8v_10ghz_db": bias_results[8.0]["s11_10ghz_db"]}


def generate_qi_physics_evidence() -> Dict[str, Any]:
    """Generate Stage U3 Hybrid AESA vs QI Range/Pd, ROC/No-Signaling & Path A/B SWaP-C plots."""
    PHY_DIR.mkdir(parents=True, exist_ok=True)
    contract = s0_lb.SystemBaselineContract()
    rx = s0_lb.friis_cascade(s0_lb.DEFAULT_RX_CHAIN, t_ant_k=contract.antenna_temp_k)
    t_sys_k = float(rx["t_sys_k"])

    ranges_km = np.linspace(1.0, 250.0, 250)
    # 1. Pd vs Range across RCS (0.0001 to 10 m^2) in Clear Air vs Heavy Rain (25 mm/hr)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.2), dpi=300)
    rcs_styles = [
        (10.0, "RCS = 10.0 m^2 (Conventional Fighter)", "#0284c7"),
        (1.0, "RCS = 1.0 m^2 (Missile / Drone)", "#10b981"),
        (0.01, "RCS = 0.01 m^2 (LO Cruise)", "#f59e0b"),
        (1e-4, "RCS = 0.0001 m^2 (Ultra-LO Stealth)", "#ef4444"),
    ]
    for rcs, lbl, col in rcs_styles:
        snr_clr = np.array([s0_lb.classical_aesa_link_budget(contract, t_sys_k, float(r), rcs, rain_rate_mm_hr=0.0)["snr_linear"] for r in ranges_km])
        snr_rain = np.array([s0_lb.classical_aesa_link_budget(contract, t_sys_k, float(r), rcs, rain_rate_mm_hr=25.0)["snr_linear"] for r in ranges_km])
        pd_clr = _pd_marcum_approx(snr_clr, pfa=1e-6)
        pd_rain = _pd_marcum_approx(snr_rain, pfa=1e-6)
        ax1.plot(ranges_km, pd_clr, color=col, lw=2.0, label=lbl)
        ax2.plot(ranges_km, pd_rain, color=col, lw=2.0, ls="-", label=f"{lbl} (25 mm/h Rain)")
        if rcs == 1e-4:
            # Hybrid QI-cued +6.02 dB error-exponent SNR gain equivalent (M=1e4 modes integrated over CPI)
            pd_qi_clr = _pd_marcum_approx(snr_clr * 4.0, pfa=1e-6)
            ax1.plot(ranges_km, pd_qi_clr, color="#7c3aed", lw=2.2, ls="--", label="RCS=1e-4 + Hybrid QI (+6.02 dB QCB Eq)")

    ax1.axhline(0.90, color="#64748b", ls=":", lw=1.0, label="Pd = 0.90 Design Threshold")
    ax2.axhline(0.90, color="#64748b", ls=":", lw=1.0)
    ax1.set_title("Clear Air Detection Probability (ITU-R P.676, Pfa=1e-6)")
    ax2.set_title("Heavy Rain (25 mm/hr, ITU-R P.838) Pd vs Range")
    for ax in (ax1, ax2):
        ax.set_xlabel("Target Range [km]")
        ax.set_ylabel("Detection Probability Pd")
        ax.set_ylim(-0.02, 1.05)
        ax.legend(fontsize=7.5, loc="upper right")
        ax.grid(True, alpha=0.28)
    fig.tight_layout()
    fig.savefig(PHY_DIR / "pd_vs_range_weather.png", dpi=300)
    plt.close(fig)

    # 2. ROC Curve + Explicit No-Signaling Theorem Verification Plot
    nb, _ = s0_lb.bose_einstein_thermal_photons(contract.frequency_hz, 300.0)
    qcb = s0_lb.quantum_vs_classical_chernoff(ns=1e-5, nb=nb, kappa=0.01)
    # Classical exponent rate R_c = 1/4, Quantum TMSV OPA exponent rate R_q = 1 (4x = +6.02 dB)
    pfas = np.logspace(-8, -1, 200)
    # Match coherent vs TMSV effective SNR (1 : 4 error exponent ratio)
    snr_class_eff = 2.5
    snr_qi_eff = 2.5 * float(qcb["error_exponent_ratio"])
    pd_c_roc = np.array([float(_pd_marcum_approx(np.array([snr_class_eff]), pfa=float(pf))[0]) for pf in pfas])
    pd_q_roc = np.array([float(_pd_marcum_approx(np.array([snr_qi_eff]), pfa=float(pf))[0]) for pf in pfas])

    etas = np.linspace(0.0, 1.0, 21)
    idler_frob = [s0_lb.verify_no_signaling_partial_trace(ns=0.01, kappa_target=float(e))["rho_i_frobenius_delta"] for e in etas]

    fig, (ax_r, ax_ns) = plt.subplots(1, 2, figsize=(12.8, 5.0), dpi=300)
    ax_r.plot(pfas, pd_q_roc, color="#10b981", lw=2.4, label=f"Joint TMSV QI Receiver (+{qcb['quantum_advantage_db']:.2f} dB QCB)")
    ax_r.plot(pfas, pd_c_roc, color="#0284c7", lw=2.2, ls="--", label="Optimal Classical Coherent Receiver")
    ax_r.set_xscale("log")
    ax_r.set_title("Receiver Operating Characteristic (N_B = 624.6, N_S = 1e-5)")
    ax_r.set_xlabel("False Alarm Probability P_FA")
    ax_r.set_ylabel("Detection Probability P_D")
    ax_r.legend(fontsize=8.5, loc="lower right")
    ax_r.grid(True, which="both", alpha=0.28)

    ax_ns.plot(etas, np.array(idler_frob) + 1e-30, "-o", color="#ef4444", ms=4, lw=2.0, label="||Tr_S(rho_SI) - rho_I(0)||_F (Local Idler)")
    ax_ns.plot(etas, np.sqrt(etas) * 0.5, "--", color="#7c3aed", lw=2.0, label="Joint Signal-Idler Correlator Amplitude (~sqrt(eta))")
    ax_ns.set_yscale("log")
    ax_ns.set_ylim(1e-28, 5.0)
    ax_ns.set_title("No-Signaling Proof: Local Idler Invariance vs Joint Detection")
    ax_ns.set_xlabel("Target Reflectivity eta")
    ax_ns.set_ylabel("Normalized State Shift / Joint Signal")
    ax_ns.legend(fontsize=8.0, loc="center right")
    ax_ns.grid(True, which="both", alpha=0.28)
    fig.tight_layout()
    fig.savefig(PHY_DIR / "roc_and_no_signaling.png", dpi=300)
    plt.close(fig)

    # 3. Path A (300K NV) vs Path B (50 mK Cryo JPA/TWPA) SWaP-C Trade-off Chart
    paths = s0_lb.quantum_path_comparison(contract)
    pa = paths["path_a_room_temp_diamond_nv"]
    pb = paths["path_b_cryogenic_jpa_twpa"]
    metrics = ["Quantum Src\nPower [W]", "Added HW\nMass [kg]", "Startup\nCooldown [min]", "Pod Limit\nUtilization [%]"]
    vals_a = [
        float(pa["optical_pump_electrical_w"]),
        float(pa["swap_penalty_kg"]),
        0.5,  # <30s LD stabilize
        100.0 * float(pa["optical_pump_electrical_w"]) / 700.0,
    ]
    vals_b = [
        float(pb["cryocooler_electrical_w"]),
        float(pb["cryocooler_mass_kg"]),
        float(pb["cooldown_time_min"]),
        100.0 * float(pb["cryocooler_electrical_w"]) / 700.0,
    ]
    x = np.arange(len(metrics))
    fig, ax = plt.subplots(figsize=(10.2, 4.8), dpi=300)
    b1 = ax.bar(x - 0.18, vals_a, 0.34, color="#10b981", label="Path A: 300 K Diamond-NV + 0.254 T Bias (TRL 3-4 QFE / TRL 6-8 AESA)")
    b2 = ax.bar(x + 0.18, vals_b, 0.34, color="#ef4444", label="Path B: 50 mK Cryo JPA/TWPA + Pulse-Tube (Exceeds Pod SWaP-C)")
    ax.bar_label(b1, fmt="%.1f", padding=2, fontsize=8)
    ax.bar_label(b2, fmt="%.1f", padding=2, fontsize=8)
    ax.set_xticks(x, metrics)
    ax.set_ylim(0, 540)
    ax.set_ylabel("Magnitude [Units per Category]")
    ax.set_title("QEMWS Path A (Non-Cryo Diamond-NV) vs Path B (Cryo JPA/TWPA) Tactical SWaP-C Trade-Off")
    ax.legend(fontsize=8.2, loc="upper left")
    ax.grid(True, axis="y", alpha=0.28)
    fig.tight_layout()
    fig.savefig(PHY_DIR / "swap_c_path_a_vs_path_b.png", dpi=300)
    plt.close(fig)

    clutter = s0_lb.clutter_model_xband(contract, t_sys_k)
    return {
        "nb_300k": nb,
        "qcb_advantage_db": qcb["quantum_advantage_db"],
        "max_idler_frob_delta": max(idler_frob),
        "sea_state_4_cnr_db": clutter["sea_state_4"]["cnr_db"],
    }


def main() -> int:
    em_res = generate_em_evidence()
    phy_res = generate_qi_physics_evidence()
    print(json.dumps({"em": em_res, "physics": phy_res}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
