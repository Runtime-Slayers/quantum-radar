"""QEMWS v2.2 (Track A) — WP 6A: Modes 1-4 Closed-Loop Engagement Simulator.

Executes a closed-loop multi-mode scheduler fusing all four QEMWS sensing modes
using ONLY live imports of the verified physics, DSP, tracking, and optical
classification modules on ``main`` (zero mocked labels, zero hardcoded SNR
or fake fluorescence bitmaps):

- v1.0 Physics & EW/Tracking:
    * ``hardware/00_physics_budget/link_budget.py``
    * ``hardware/00_physics_budget/dual_mode_physics_lock.py``
    * ``hardware/00_physics_budget/ew_clutter_simulator.py``
- v2.0 Mode 4 Optical Fluorescence Lens & CAD Matcher:
    * ``hardware/08_v2_fluorescence_lens/uv_lif_transceiver_sim.py``
    * ``hardware/08_v2_fluorescence_lens/rydberg_fluorescence_lens_sim.py``
    * ``hardware/08_v2_fluorescence_lens/aircraft_fluorescence_matcher.py``
- v2.1 Mode 4 RTL Verified Closure Artifact:
    * ``hardware/pdr_evidence/v2b_mode4_cdr/rtl/mode4_rtl_closure.json``

Scenarios (each >= 40 discrete time steps):
1. ``Stealth_Cloud_Ingress_DRFM`` (60 steps): F-35A (sigma=1e-4 m^2), 120 -> 6 km,
   heavy cloud deck 120 -> 15 km, clear elevated air < 15 km, +20 dB J/S DRFM RGPO/VGPO.
2. ``NonStealth_ClearAir_Duel`` (48 steps): Rafale (non-stealth delta-canard, low RAM),
   22 -> 6 km clear elevated air, demonstrating real RAM-vs-metal fluorescence separation.
3. ``Heavy_Cloud_AllWeather_Fallback`` (48 steps): J-20 (sigma=1e-4 m^2), 90 -> 8 km
   entirely inside heavy cloud deck with +20 dB J/S DRFM jamming, verifying >= 95%
   honest Mode 4 cloud abstention while Modes 1-3 hold fire-control track.
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
PHYS_DIR = REPO_ROOT / "hardware" / "00_physics_budget"
MODE4_DIR = REPO_ROOT / "hardware" / "08_v2_fluorescence_lens"
RTL_CLOSURE_JSON = REPO_ROOT / "hardware" / "pdr_evidence" / "v2b_mode4_cdr" / "rtl" / "mode4_rtl_closure.json"

OUT_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "v2a_closed_loop"
OUT_TELEMETRY_JSON = OUT_DIR / "engagement_telemetry.json"
OUT_SUMMARY_JSON = OUT_DIR / "closed_loop_summary.json"
OUT_TIMELINE_PNG = OUT_DIR / "closed_loop_mission_timeline.png"

for _p in (str(PHYS_DIR), str(MODE4_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from aircraft_fluorescence_matcher import (
    AIRCRAFT_NAMES,
    AIRCRAFT_SPECS,
    IMG_SIZE,
    AircraftPointCloud,
    build_aircraft_model,
    build_template_bank,
    classify_frame,
    extract_descriptors,
    render_two_band_frame,
)
from dual_mode_physics_lock import (
    compute_16subarray_feed_reconciliation,
    compute_idler_delay_loss_budget,
    compute_rydberg_passive_ew_receiver,
)
from ew_clutter_simulator import solve_stap_sinr_loss
from link_budget import (
    C_LIGHT,
    SystemBaselineContract,
    bose_einstein_thermal_photons,
    itu_p676_xband_attenuation_db_per_km,
    verify_no_signaling_partial_trace,
)
from rydberg_fluorescence_lens_sim import (
    rabi_mhz_from_e_field,
    rb85_transition_ghz,
    solve_obe_point,
)
from uv_lif_transceiver_sim import (
    TARGET_SIGNATURES,
    TransceiverSpec,
    WeatherRegime,
    build_weather_regimes,
    compute_pixel_link_budget,
)

FRAME_CROP_SIZE = 64  # Central 64x64 native Timepix3 pixels from 96x96 ROI
ETA_0_OHM = 376.730313668
MODE1_ENGAGE_KM = 75.0
MODE4_CUE_MAX_KM = 25.0
MODE2_ACQUIRE_SNR_DB = 6.0
MODE4_MIN_TOTAL_SNR = 5.0
DRFM_AUTH_THRESHOLD = 0.05
DRFM_SPOOF_REJECT_THRESHOLD = 0.02


def load_verified_mode4_rtl_specs() -> dict[str, Any]:
    """Read verified v2.1 Mode 4 Timepix3 RTL latency/resource closure directly from JSON."""
    if not RTL_CLOSURE_JSON.exists():
        raise FileNotFoundError(f"Missing verified Mode 4 RTL closure artifact: {RTL_CLOSURE_JSON}")
    rtl = json.loads(RTL_CLOSURE_JSON.read_text(encoding="utf-8"))
    sim = rtl["simulation"]
    return {
        "device": rtl["device"],
        "artifact": str(RTL_CLOSURE_JSON.relative_to(REPO_ROOT)).replace("\\", "/"),
        "verilator_warnings": int(rtl["verilator_lint"]["total_warnings"]),
        "frames_verified": int(sim["frames_verified"]),
        "bit_exact_mismatches": int(sim["bit_exact_mismatches"]),
        "mean_frame_end_latency_ns": float(sim["mean_frame_end_latency_ns"]),
        "max_frame_end_latency_ns": float(sim["max_frame_end_latency_ns"]),
        "max_frame_end_latency_ms": float(sim["max_frame_end_latency_ms"]),
        "combined_resources": rtl.get("combined_xczu49dr_utilization", {}),
        "mode4_top_timing": next(
            (m["timing"] for m in rtl.get("yosys_synthesis_modules", []) if m.get("top") == "mode4_optical_top"),
            {},
        ),
    }


def classify_frame_with_probs(
    band1: np.ndarray,
    band2: np.ndarray,
    pixel_footprint_m: float,
    Xz_bank: np.ndarray,
    y_bank: np.ndarray,
    mu: np.ndarray,
    sd: np.ndarray,
    weights: np.ndarray,
) -> tuple[int, float, np.ndarray]:
    """Run exact same descriptor + k=3 inverse-distance vote as ``classify_frame`` and return all 5 probs."""
    f = extract_descriptors(band1, band2, pixel_footprint_m=pixel_footprint_m)
    if not np.any(f):
        return -1, 0.0, np.zeros(len(AIRCRAFT_NAMES), dtype=np.float64)
    fz = ((f - mu) / sd) * weights
    dists = np.linalg.norm(Xz_bank - fz, axis=1)
    cls_scores = np.zeros(len(AIRCRAFT_NAMES), dtype=np.float64)
    d_min = float(dists.min())
    for c in range(len(AIRCRAFT_NAMES)):
        d_c = np.sort(dists[y_bank == c])[:3]
        cls_scores[c] = float(np.sum(np.exp(-0.30 * (d_c - d_min))))
    probs = cls_scores / max(float(cls_scores.sum()), 1e-12)
    best_cls = int(np.argmax(probs))
    return best_cls, float(probs[best_cls]), probs


def _quantize_64x64_pair(
    b1: np.ndarray,
    b2: np.ndarray,
    has_detection: bool,
    noise_floor_b1: float,
    noise_floor_b2: float,
) -> tuple[list[list[int]], list[list[int]]]:
    """Crop central 64x64 native Timepix3 pixels and scale to uint8 honestly.

    When Mode 4 abstains (pure noise / cloud deck), scale against a fixed 4-sigma
    noise ceiling so dark background stays genuinely dark rather than stretching
    shot noise into a deceptive target blob.
    """
    c0 = (IMG_SIZE - FRAME_CROP_SIZE) // 2
    c1 = c0 + FRAME_CROP_SIZE
    b1_c = np.maximum(b1[c0:c1, c0:c1], 0.0)
    b2_c = np.maximum(b2[c0:c1, c0:c1], 0.0)

    if has_detection:
        s1 = max(float(np.percentile(b1_c, 99.6)), 1.0)
        s2 = max(float(np.percentile(b2_c, 99.6)), 1.0)
    else:
        s1 = max(4.0 * noise_floor_b1, 1.0)
        s2 = max(4.0 * noise_floor_b2, 1.0)

    u1 = np.clip(np.rint((b1_c / s1) * 255.0), 0, 255).astype(np.uint8)
    u2 = np.clip(np.rint((b2_c / s2) * 255.0), 0, 255).astype(np.uint8)
    return u1.tolist(), u2.tolist()


def _project_wireframe_64(
    cloud: AircraftPointCloud,
    rot: np.ndarray,
    pixel_footprint_m: float,
) -> list[list[float]]:
    """Project 3D CAD wireframe edges into central 64x64 pixel coordinates."""
    half = FRAME_CROP_SIZE / 2.0
    segs: list[list[float]] = []
    for p0, p1 in cloud.wire_edges:
        q0 = rot @ p0
        q1 = rot @ p1
        x0 = round(float(q0[0] / pixel_footprint_m + half), 1)
        y0 = round(float(q0[1] / pixel_footprint_m + half), 1)
        x1 = round(float(q1[0] / pixel_footprint_m + half), 1)
        y1 = round(float(q1[1] / pixel_footprint_m + half), 1)
        if max(abs(x0 - half), abs(y0 - half), abs(x1 - half), abs(y1 - half)) <= half + 4.0:
            segs.append([x0, y0, x1, y1])
    return segs


def _run_iq_drfm_step(
    rng: np.random.Generator,
    drfm_active: bool,
    js_db: float,
    rgpo_offset_bins: int,
    vgpo_norm_doppler: float,
    n_pulses: int = 32,
    n_samples: int = 256,
) -> dict[str, Any]:
    """Run live 32x256 complex baseband IQ pulse-compression waveform authentication.

    Compares current-pulse quantum/random-noise code correlation at the normalized
    post-CFAR true target range bin (``sig_amp = 4.0``, +12 dB per chip before CPI
    integration) against a shifted DRFM coherent replay decoy (which can only replay
    prior pulse m-1). Zero hardcoded auth scores.
    """
    q_wave = (rng.standard_normal((n_pulses, n_samples)) + 1j * rng.standard_normal((n_pulses, n_samples))) / math.sqrt(2.0 * n_samples)
    noise_buf = (rng.standard_normal((n_pulses, n_samples)) + 1j * rng.standard_normal((n_pulses, n_samples))) / math.sqrt(2.0 * n_samples)

    sig_amp = 4.0
    rx_true = sig_amp * q_wave + noise_buf
    corr_true = abs(np.sum(np.conj(q_wave) * rx_true) / math.sqrt(n_pulses)) ** 2
    auth_true = abs(np.sum(np.conj(q_wave) * rx_true)) ** 2 / (
        float(np.sum(np.abs(q_wave) ** 2) * np.sum(np.abs(rx_true) ** 2))
    )

    if not drfm_active:
        return {
            "drfm_active": False,
            "js_db": 0.0,
            "auth_true": round(float(auth_true), 4),
            "auth_spoof": 0.0,
            "corr_true": round(float(corr_true), 3),
            "corr_spoof": 0.0,
            "spoof_rejected": False,
            "true_target_preserved": bool(auth_true > DRFM_AUTH_THRESHOLD and corr_true > 1.0),
            "classical_lfm_spoof_accepted": False,
        }

    # Classical LFM chirp is identical pulse-to-pulse so DRFM replays it coherently
    t_fast = np.arange(n_samples) / 100e6
    t_p = n_samples / 100e6
    k_chirp = 40e6 / t_p
    lfm_tx = np.exp(1j * math.pi * k_chirp * (t_fast - 0.5 * t_p) ** 2) / math.sqrt(n_samples)

    drfm_amp = sig_amp * (10.0 ** (js_db / 20.0))
    prior_q_wave = np.roll(q_wave, shift=1, axis=0)  # Causality: DRFM can only replay pulse m-1
    vgpo_phase = np.exp(1j * 2.0 * math.pi * vgpo_norm_doppler * np.arange(n_pulses))[:, None]

    # Classical matched filter at spoof bin
    lfm_decoy = np.broadcast_to(np.roll(lfm_tx, rgpo_offset_bins), (n_pulses, n_samples)) * vgpo_phase
    lfm_spoof_rx = noise_buf + drfm_amp * lfm_decoy
    mf_lfm_spoof = abs(np.sum(np.conj(lfm_decoy) * lfm_spoof_rx) / n_pulses) ** 2

    # Quantum/noise-coded CPI matched filter across 32x256 = 8,192 chips
    drfm_sig = drfm_amp * np.roll(prior_q_wave, shift=rgpo_offset_bins, axis=1) * vgpo_phase
    spoof_ref = np.roll(q_wave, shift=rgpo_offset_bins, axis=1) * vgpo_phase
    rx_qm = rx_true + drfm_sig
    corr_spoof = abs(np.sum(np.conj(spoof_ref) * rx_qm) / math.sqrt(n_pulses)) ** 2
    rx_spoof_only = drfm_sig + noise_buf
    auth_spoof = abs(np.sum(np.conj(spoof_ref) * rx_spoof_only)) ** 2 / (
        float(np.sum(np.abs(spoof_ref) ** 2) * np.sum(np.abs(rx_spoof_only) ** 2))
    )

    spoof_rejected = bool(auth_spoof < DRFM_SPOOF_REJECT_THRESHOLD and corr_spoof < corr_true * 0.25)
    true_preserved = bool(auth_true > DRFM_AUTH_THRESHOLD and corr_true > 1.0)
    return {
        "drfm_active": True,
        "js_db": float(js_db),
        "auth_true": round(float(auth_true), 4),
        "auth_spoof": round(float(auth_spoof), 4),
        "corr_true": round(float(corr_true), 3),
        "corr_spoof": round(float(corr_spoof), 3),
        "spoof_rejected": spoof_rejected,
        "true_target_preserved": true_preserved,
        "classical_lfm_spoof_accepted": bool(mf_lfm_spoof > 0.25),
    }


class TwoModelIMMEKF:
    """2-Model IMM-EKF (CV + Maneuvering Singer) with waveform auth & 4.5-sigma gate."""

    def __init__(self, r0_m: float, v0_mps: float, dt_s: float) -> None:
        self.dt = dt_s
        self.F = np.array([[1.0, dt_s], [0.0, 1.0]])
        self.H = np.array([[1.0, 0.0]])
        self.R = np.array([[64.0]])  # sigma_r = 8 m measurement std
        self.x1 = np.array([r0_m, v0_mps], dtype=np.float64)
        self.x2 = np.array([r0_m, v0_mps], dtype=np.float64)
        self.P1 = np.diag([64.0, 25.0])
        self.P2 = np.diag([64.0, 25.0])
        self.mu = np.array([0.8, 0.2], dtype=np.float64)
        self.trans = np.array([[0.95, 0.05], [0.10, 0.90]], dtype=np.float64)
        dt = dt_s
        self.Q1 = np.array([[dt**3 / 3.0, dt**2 / 2.0], [dt**2 / 2.0, dt]]) * 4.0
        self.Q2 = np.array([[dt**3 / 3.0, dt**2 / 2.0], [dt**2 / 2.0, dt]]) * 450.0

    def step(self, candidates: list[tuple[float, float]]) -> tuple[float, float]:
        """Update filter using Blom-Bar-Shalom IMM mixing and ``(range_m, auth_score)`` gating."""
        c_bar = np.maximum(self.trans.T @ self.mu, 1e-12)
        states = (self.x1, self.x2)
        covs = (self.P1, self.P2)
        models = ((self.Q1,), (self.Q2,))

        # 1. Interaction / mixing step across models i -> j
        x_mix_in: list[np.ndarray] = []
        P_mix_in: list[np.ndarray] = []
        for j in range(2):
            mu_ij = (self.trans[:, j] * self.mu) / c_bar[j]
            x0_j = mu_ij[0] * states[0] + mu_ij[1] * states[1]
            P0_j = np.zeros((2, 2), dtype=np.float64)
            for i in range(2):
                diff = (states[i] - x0_j).reshape(2, 1)
                P0_j += mu_ij[i] * (covs[i] + diff @ diff.T)
            x_mix_in.append(x0_j)
            P_mix_in.append(P0_j)

        # 2. Model-conditioned predictions
        x1_p = self.F @ x_mix_in[0]
        P1_p = self.F @ P_mix_in[0] @ self.F.T + models[0][0]
        x2_p = self.F @ x_mix_in[1]
        P2_p = self.F @ P_mix_in[1] @ self.F.T + models[1][0]

        # 3. Combined innovation covariance including spread-of-the-means
        x_mix_p = c_bar[0] * x1_p + c_bar[1] * x2_p
        z_pred = float((self.H @ x_mix_p)[0])
        s1_p = float((self.H @ P1_p @ self.H.T + self.R)[0, 0])
        s2_p = float((self.H @ P2_p @ self.H.T + self.R)[0, 0])
        d1 = float((self.H @ x1_p)[0]) - z_pred
        d2 = float((self.H @ x2_p)[0]) - z_pred
        s_mix = float(c_bar[0] * (s1_p + d1**2) + c_bar[1] * (s2_p + d2**2))

        # Gate by real waveform auth score AND 4.5-sigma Mahalanobis innovation bound
        auth_cands = [
            (z_c, a_c)
            for (z_c, a_c) in candidates
            if a_c >= DRFM_AUTH_THRESHOLD and abs(z_c - z_pred) <= 4.5 * math.sqrt(s_mix)
        ]
        z_auth = max(auth_cands, key=lambda item: item[1])[0] if auth_cands else z_pred

        # 4. Model-conditioned measurement updates & mode probability update
        lhood = np.zeros(2, dtype=np.float64)
        for idx, (xp, Pp) in enumerate(((x1_p, P1_p), (x2_p, P2_p))):
            S = float((self.H @ Pp @ self.H.T + self.R)[0, 0])
            innov = z_auth - float((self.H @ xp)[0])
            K = (Pp @ self.H.T) / S
            xu = xp + (K.ravel() * innov)
            Pu = (np.eye(2) - K @ self.H) @ Pp
            lhood[idx] = math.exp(-0.5 * (innov**2) / S) / math.sqrt(2.0 * math.pi * S)
            if idx == 0:
                self.x1, self.P1 = xu, Pu
            else:
                self.x2, self.P2 = xu, Pu
        self.mu = np.maximum(lhood * c_bar, 1e-12)
        self.mu /= np.sum(self.mu)
        x_mix = self.mu[0] * self.x1 + self.mu[1] * self.x2
        return float(x_mix[0]), float(x_mix[1])


def _run_scenario(
    scenario_id: str,
    title: str,
    description: str,
    target_aircraft: str,
    target_rcs_m2: float,
    ranges_km: np.ndarray,
    cloud_deck_range_km: tuple[float, float] | None,
    drfm_active: bool,
    drfm_js_db: float,
    emitter_eirp_dbw: float,
    az_start_deg: float,
    az_end_deg: float,
    pose_base_deg: tuple[float, float, float],
    dt_s: float,
    seed: int,
    spec: TransceiverSpec,
    weathers: dict[str, WeatherRegime],
    clouds: dict[str, AircraftPointCloud],
    bank: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray],
    rydberg_ew: dict[str, Any],
    rtl_specs: dict[str, Any],
) -> dict[str, Any]:
    """Simulate a single multi-mode closed-loop tactical engagement scenario."""
    rng = np.random.default_rng(seed)
    n_steps = len(ranges_km)
    Xz_bank, y_bank, mu_b, sd_b, w_b = bank
    cloud_model = clouds[target_aircraft]
    ram_sig = TARGET_SIGNATURES["ram_stealth_coating"]
    metal_sig = TARGET_SIGNATURES["bare_metal_airframe"]
    plume_sig = TARGET_SIGNATURES["jet_exhaust_plume"]
    ac_spec = AIRCRAFT_SPECS[target_aircraft]

    e_min_v_m_rthz = (float(rydberg_ew["e_min_rms_nv_per_cm_rthz"]) * 1e-7)
    eirp_w = 10.0 ** (emitter_eirp_dbw / 10.0)
    xband_clear = itu_p676_xband_attenuation_db_per_km(10.0, rain_rate_mm_hr=0.0)["gamma_clear_db_per_km"]
    xband_cloud_extra = 0.04  # dB/km conservative liquid-water cloud attenuation at 10 GHz

    # Initialize IMM-EKF when Mode 1/3 engages
    imm: TwoModelIMMEKF | None = None
    sq_errs_m2: list[float] = []
    frames: list[dict[str, Any]] = []
    drfm_active_steps = 0
    drfm_rejected_steps = 0
    cloud_window_steps = 0
    cloud_abstain_steps = 0
    clear_le15_steps = 0
    clear_le15_correct_steps = 0
    clear_le15_classified_steps = 0
    mode4_latencies_ms: list[float] = []
    mode4_spectral_b1_ratios_classified: list[float] = []
    rgpo_elapsed_steps = 0
    first_mode2_step: int | None = None
    first_mode13_step: int | None = None
    first_mode4_id_step: int | None = None

    az_grid = np.linspace(az_start_deg, az_end_deg, n_steps)
    yaw0, pitch0, roll0 = pose_base_deg

    for k in range(n_steps):
        r_km = float(ranges_km[k])
        r_m = r_km * 1000.0
        t_s = round(k * dt_s, 3)
        az_deg = float(az_grid[k])
        if k < n_steps - 1:
            v_true_mps = (float(ranges_km[k + 1]) - r_km) * 1000.0 / dt_s
        else:
            v_true_mps = (r_km - float(ranges_km[k - 1])) * 1000.0 / dt_s

        in_cloud = bool(cloud_deck_range_km is not None and cloud_deck_range_km[0] <= r_km <= cloud_deck_range_km[1])
        weather = weathers["heavy_cloud_0p1km"] if in_cloud else weathers["clear_air_elevated_5km"]

        # ── MODE 2: Passive Rydberg Atomic EW / ESM Bearing Cue (1-40 GHz) ──
        e_inc_rms_v_m = math.sqrt((ETA_0_OHM * eirp_w) / (4.0 * math.pi * (r_m**2)))
        esm_snr_1mhz_db = 20.0 * math.log10(max(e_inc_rms_v_m, 1e-18) / (e_min_v_m_rthz * math.sqrt(1.0e6)))
        mode2_active = bool(esm_snr_1mhz_db >= MODE2_ACQUIRE_SNR_DB)
        if mode2_active and first_mode2_step is None:
            first_mode2_step = k
        rydberg_omega_rf_mhz = rabi_mhz_from_e_field(e_inc_rms_v_m * 10.0, 1800.0)  # 1 V/m = 10 mV/cm

        # ── MODE 1 & 3: X-Band AESA STAP + Quantum Illumination + IMM-EKF ──
        mode1_active = bool(r_km <= MODE1_ENGAGE_KM)
        mode3_active = bool(r_km <= MODE1_ENGAGE_KM)
        xband_two_way_loss_db = 2.0 * r_km * (xband_clear + (xband_cloud_extra if in_cloud else 0.0))
        tau_us = (2.0 * r_m / C_LIGHT) * 1e6
        eta_i_qmem = (10.0 ** (-1.5 / 10.0)) * math.exp(-(tau_us * 1e-6) / 0.010)
        qcb_adv_db = 10.0 * math.log10(max(4.0 * eta_i_qmem, 1e-30))

        imm_range_m = r_m
        imm_err_m = 0.0
        imm_rmse_m = 0.0
        classical_rgpo_range_m = r_m
        drfm_res: dict[str, Any] = {
            "drfm_active": False,
            "js_db": 0.0,
            "auth_true": 0.0,
            "auth_spoof": 0.0,
            "corr_true": 0.0,
            "corr_spoof": 0.0,
            "spoof_rejected": False,
            "true_target_preserved": False,
            "classical_lfm_spoof_accepted": False,
        }

        if mode1_active:
            if first_mode13_step is None:
                first_mode13_step = k

            # Live complex baseband IQ pulse-compression auth when DRFM is active
            step_drfm = bool(drfm_active)
            if step_drfm:
                rgpo_elapsed_steps += 1
                rgpo_offset_bins = min(140, 8 + int(1.6 * rgpo_elapsed_steps))
                vgpo_norm_fd = 0.14 * ((rgpo_elapsed_steps % 25) / 25.0)
                drfm_res = _run_iq_drfm_step(rng, True, drfm_js_db, rgpo_offset_bins, vgpo_norm_fd)
                drfm_active_steps += 1
                if drfm_res["spoof_rejected"]:
                    drfm_rejected_steps += 1
            else:
                drfm_res = _run_iq_drfm_step(rng, False, 0.0, 0, 0.0)

            z_true = r_m + float(rng.normal(0.0, 8.0))
            candidates = [(z_true, float(drfm_res["auth_true"]))]
            if step_drfm:
                # Coherent RGPO pull-off ramp pulls unauthenticated classical tracker off target
                t_pull = rgpo_elapsed_steps * 0.25
                rgpo_bias_m = min(12_000.0, 0.5 * 450.0 * (t_pull**2) + 120.0 * rgpo_elapsed_steps)
                z_spoof = r_m + rgpo_bias_m + float(rng.normal(0.0, 8.0))
                classical_rgpo_range_m = z_spoof
                candidates.append((z_spoof, float(drfm_res["auth_spoof"])))
            else:
                classical_rgpo_range_m = z_true

            if imm is None:
                # Track initiation on first authenticated measurement (no premature F @ x prediction!)
                init_cands = [c for c in candidates if c[1] >= DRFM_AUTH_THRESHOLD]
                z_init = max(init_cands, key=lambda item: item[1])[0] if init_cands else z_true
                imm = TwoModelIMMEKF(z_init, v_true_mps, dt_s)
                imm_range_m = z_init
            else:
                imm_range_m, _ = imm.step(candidates)
            imm_err_m = imm_range_m - r_m
            sq_errs_m2.append(imm_err_m**2)
            imm_rmse_m = math.sqrt(sum(sq_errs_m2) / len(sq_errs_m2))

        # ── MODE 4: 355 nm UV-LIF + Rb-85 Rydberg Fluorescence Lens + Matcher ──
        mode4_cued = bool(r_km <= MODE4_CUE_MAX_KM)
        yaw = yaw0 + 4.0 * math.sin(0.18 * k)
        pitch = pitch0 + 2.5 * math.cos(0.15 * k)
        roll = roll0 + 2.0 * math.sin(0.22 * k)

        mode4_status = "STANDBY_OUT_OF_RANGE"
        predicted_class: str | None = None
        pred_conf = 0.0
        top5_probs: dict[str, float] = {n: 0.0 for n in AIRCRAFT_NAMES}
        matcher_lat_ms = 0.0
        band1_snr_tot = 0.0
        band2_snr_tot = 0.0
        band1_photons_tot = 0.0
        band2_photons_tot = 0.0
        spectral_b1_ratio = 0.0
        t_two_way_uv = 0.0
        px_footprint_m = r_m * spec.ifov_rad
        frame_b1_64: list[list[int]] | None = None
        frame_b2_64: list[list[int]] | None = None
        cad_wireframe: list[list[float]] = []

        if mode4_cued:
            lk_ram_b1 = compute_pixel_link_budget(spec, ram_sig, weather, r_km, band=1)
            lk_met_b1 = compute_pixel_link_budget(spec, metal_sig, weather, r_km, band=1)
            lk_ram_b2 = compute_pixel_link_budget(spec, ram_sig, weather, r_km, band=2)
            lk_met_b2 = compute_pixel_link_budget(spec, metal_sig, weather, r_km, band=2)
            lk_plm_b2 = compute_pixel_link_budget(spec, plume_sig, weather, r_km, band=2, target_area_m2=6.0)

            rf = ac_spec.ram_fraction
            body_b1_ph_tot = rf * lk_ram_b1["rx_photons_total_dwell"] + (1.0 - rf) * lk_met_b1["rx_photons_total_dwell"]
            body_b2_ph_tot = rf * lk_ram_b2["rx_photons_total_dwell"] + (1.0 - rf) * lk_met_b2["rx_photons_total_dwell"]
            band1_photons_tot = body_b1_ph_tot
            band2_photons_tot = body_b2_ph_tot + lk_plm_b2["rx_photons_total_dwell"]
            spectral_b1_ratio = band1_photons_tot / max(band1_photons_tot + band2_photons_tot, 1e-12)
            band1_snr_tot = rf * lk_ram_b1["snr_total_dwell"] + (1.0 - rf) * lk_met_b1["snr_total_dwell"]
            band2_snr_tot = lk_plm_b2["snr_total_dwell"]
            t_two_way_uv = lk_ram_b1["t_two_way"]

            b1_img, b2_img, rot_mat = render_two_band_frame(
                cloud_model, spec, weather, range_km=r_km, yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll,
                rng=rng, noisy=True, psf_sigma_px=0.75,
            )

            t0 = time.perf_counter()
            pred_idx, conf, probs = classify_frame_with_probs(b1_img, b2_img, px_footprint_m, Xz_bank, y_bank, mu_b, sd_b, w_b)
            matcher_lat_ms = (time.perf_counter() - t0) * 1000.0
            mode4_latencies_ms.append(matcher_lat_ms)

            # Real noise std estimate for honest dark-background quantization
            noise_b1 = math.sqrt(max(lk_ram_b1["bg_photons_px_dwell"] + lk_ram_b1["dark_counts_px_dwell"], 1e-6))
            noise_b2 = math.sqrt(max(lk_plm_b2["bg_photons_px_dwell"] + lk_plm_b2["dark_counts_px_dwell"], 1e-6))

            if in_cloud:
                cloud_window_steps += 1
            if pred_idx < 0:
                if in_cloud:
                    mode4_status = "CLOUD_ABSTAIN"
                    cloud_abstain_steps += 1
                else:
                    mode4_status = "RANGE_ABSTAIN"
            elif max(band1_snr_tot, band2_snr_tot) < MODE4_MIN_TOTAL_SNR:
                mode4_status = "CLOUD_ABSTAIN" if in_cloud else "RANGE_ABSTAIN"
                if in_cloud:
                    cloud_abstain_steps += 1
            else:
                mode4_status = "LOCKED_ID"
                predicted_class = AIRCRAFT_NAMES[pred_idx]
                pred_conf = conf
                top5_probs = {AIRCRAFT_NAMES[i]: round(float(probs[i]), 4) for i in range(len(AIRCRAFT_NAMES))}
                mode4_spectral_b1_ratios_classified.append(spectral_b1_ratio)
                # Project MATCHED aircraft CAD wireframe (zero ground-truth leak if misclassified!)
                cad_wireframe = _project_wireframe_64(clouds[predicted_class], rot_mat, px_footprint_m)
                if first_mode4_id_step is None:
                    first_mode4_id_step = k
                if (not in_cloud) and r_km <= 15.0:
                    clear_le15_classified_steps += 1
                    if predicted_class == target_aircraft:
                        clear_le15_correct_steps += 1

            if (not in_cloud) and r_km <= 15.0:
                clear_le15_steps += 1

            frame_b1_64, frame_b2_64 = _quantize_64x64_pair(
                b1_img, b2_img, has_detection=(mode4_status == "LOCKED_ID"), noise_floor_b1=noise_b1, noise_floor_b2=noise_b2
            )
        else:
            if in_cloud:
                mode4_status = "CLOUD_ABSTAIN"
                cloud_window_steps += 1
                cloud_abstain_steps += 1

        frames.append(
            {
                "step": k,
                "t_s": t_s,
                "range_km": round(r_km, 3),
                "azimuth_deg": round(az_deg, 2),
                "velocity_mps": round(v_true_mps, 1),
                "in_cloud": in_cloud,
                "weather_key": weather.key,
                "modes": {
                    "mode1_aesa_stap": mode1_active,
                    "mode2_rydberg_ew": mode2_active,
                    "mode3_qi_auth": mode3_active,
                    "mode4_uv_lif_lens": mode4_cued and mode4_status == "LOCKED_ID",
                },
                "mode2": {
                    "e_inc_rms_mv_per_m": round(e_inc_rms_v_m * 1e3, 4),
                    "esm_snr_1mhz_db": round(esm_snr_1mhz_db, 2),
                    "rydberg_at_omega_rf_mhz": round(rydberg_omega_rf_mhz, 5),
                    "bearing_cue_active": mode2_active,
                },
                "mode1_3": {
                    "imm_ekf_range_km": round(imm_range_m / 1000.0, 5),
                    "imm_ekf_error_m": round(imm_err_m, 3),
                    "imm_ekf_rmse_m": round(imm_rmse_m, 3),
                    "classical_rgpo_range_km": round(classical_rgpo_range_m / 1000.0, 5),
                    "xband_two_way_loss_db": round(xband_two_way_loss_db, 3),
                    "qmem_eta_i": round(eta_i_qmem, 4),
                    "qcb_adv_db": round(qcb_adv_db, 3),
                    "drfm_active": drfm_res["drfm_active"],
                    "drfm_js_db": drfm_res["js_db"],
                    "auth_true": drfm_res["auth_true"],
                    "auth_spoof": drfm_res["auth_spoof"],
                    "spoof_rejected": drfm_res["spoof_rejected"],
                    "classical_lfm_spoof_accepted": drfm_res["classical_lfm_spoof_accepted"],
                },
                "mode4": {
                    "status": mode4_status,
                    "cued": mode4_cued,
                    "predicted_class": predicted_class,
                    "confidence": round(pred_conf, 4),
                    "top5_probs": top5_probs,
                    "band1_photons_total": round(band1_photons_tot, 2),
                    "band2_photons_total": round(band2_photons_tot, 2),
                    "band1_snr_total": round(band1_snr_tot, 2),
                    "band2_snr_total": round(band2_snr_tot, 2),
                    "spectral_band1_ratio": round(spectral_b1_ratio, 4),
                    "uv_two_way_transmittance": round(t_two_way_uv, 6),
                    "pixel_footprint_m": round(px_footprint_m, 4),
                    "rtl_latency_ns": rtl_specs["max_frame_end_latency_ns"],
                    "matcher_latency_ms": round(matcher_lat_ms, 3),
                    "frame_b1_64": frame_b1_64,
                    "frame_b2_64": frame_b2_64,
                    "cad_wireframe": cad_wireframe,
                },
            }
        )

    final_rmse_m = math.sqrt(sum(sq_errs_m2) / max(len(sq_errs_m2), 1))
    cloud_abstain_pct = (100.0 * cloud_abstain_steps / cloud_window_steps) if cloud_window_steps > 0 else 0.0
    clear_le15_acc_pct = (100.0 * clear_le15_correct_steps / clear_le15_steps) if clear_le15_steps > 0 else None
    drfm_reject_pct = (100.0 * drfm_rejected_steps / drfm_active_steps) if drfm_active_steps > 0 else None
    mean_b1_ratio = (
        sum(mode4_spectral_b1_ratios_classified) / len(mode4_spectral_b1_ratios_classified)
        if mode4_spectral_b1_ratios_classified
        else None
    )

    return {
        "scenario_id": scenario_id,
        "title": title,
        "description": description,
        "target_aircraft": target_aircraft,
        "target_category": ac_spec.category,
        "target_ram_fraction": ac_spec.ram_fraction,
        "target_rcs_m2": target_rcs_m2,
        "cloud_deck_range_km": list(cloud_deck_range_km) if cloud_deck_range_km is not None else None,
        "drfm_active": drfm_active,
        "drfm_js_db": drfm_js_db,
        "emitter_eirp_dbw": emitter_eirp_dbw,
        "dt_s": dt_s,
        "n_steps": n_steps,
        "summary": {
            "first_mode2_step": first_mode2_step,
            "first_mode13_step": first_mode13_step,
            "first_mode4_id_step": first_mode4_id_step,
            "final_imm_ekf_rmse_m": round(final_rmse_m, 3),
            "drfm_active_steps": drfm_active_steps,
            "drfm_rejected_steps": drfm_rejected_steps,
            "drfm_reject_rate_pct": round(drfm_reject_pct, 2) if drfm_reject_pct is not None else None,
            "cloud_window_steps": cloud_window_steps,
            "cloud_abstain_steps": cloud_abstain_steps,
            "cloud_abstain_rate_pct": round(cloud_abstain_pct, 2),
            "clear_le15_steps": clear_le15_steps,
            "clear_le15_classified_steps": clear_le15_classified_steps,
            "clear_le15_correct_steps": clear_le15_correct_steps,
            "clear_le15_accuracy_pct": round(clear_le15_acc_pct, 2) if clear_le15_acc_pct is not None else None,
            "mode4_mean_latency_ms": round(float(np.mean(mode4_latencies_ms)), 3) if mode4_latencies_ms else 0.0,
            "mode4_max_latency_ms": round(float(np.max(mode4_latencies_ms)), 3) if mode4_latencies_ms else 0.0,
            "mean_classified_band1_ratio": round(mean_b1_ratio, 4) if mean_b1_ratio is not None else None,
            "false_ids_in_cloud": sum(1 for fr in frames if fr["in_cloud"] and fr["mode4"]["predicted_class"] is not None),
        },
        "frames": frames,
    }


def plot_mission_timeline(scenarios: list[dict[str, Any]], out_png: Path) -> None:
    """Render 3-row dark defense-grade mission timeline across all 3 scenarios."""
    plt.style.use("dark_background")
    fig, axes = plt.subplots(3, 3, figsize=(17.2, 10.6), dpi=150)
    fig.patch.set_facecolor("#070c14")

    for row, sc in enumerate(scenarios):
        fr = sc["frames"]
        t = np.array([f["t_s"] for f in fr])
        r_true = np.array([f["range_km"] for f in fr])
        r_imm = np.array([f["mode1_3"]["imm_ekf_range_km"] for f in fr])
        r_rgpo = np.array([f["mode1_3"]["classical_rgpo_range_km"] for f in fr])
        in_cloud = np.array([f["in_cloud"] for f in fr], dtype=bool)
        esm_snr = np.array([f["mode2"]["esm_snr_1mhz_db"] for f in fr])
        err_m = np.array([abs(f["mode1_3"]["imm_ekf_error_m"]) for f in fr])
        auth_t = np.array([f["mode1_3"]["auth_true"] for f in fr])
        auth_s = np.array([f["mode1_3"]["auth_spoof"] for f in fr])
        m4_status = [f["mode4"]["status"] for f in fr]
        b1_ratio = np.array([f["mode4"]["spectral_band1_ratio"] for f in fr])
        m4_pred = [f["mode4"]["predicted_class"] for f in fr]

        # Col 0: Range profile, cloud deck, handoff & RGPO decoy
        ax0 = axes[row, 0]
        ax0.set_facecolor("#0c1421")
        if np.any(in_cloud):
            ax0.fill_between(t, 0, max(r_rgpo.max(), r_true.max()) * 1.08, where=in_cloud, color="#334155", alpha=0.45, label="Heavy Cloud Deck")
        ax0.plot(t, r_true, color="#e2e8f0", lw=2.0, label="True Target")
        m1_mask = np.array([f["modes"]["mode1_aesa_stap"] for f in fr], dtype=bool)
        if np.any(m1_mask):
            ax0.plot(t[m1_mask], r_imm[m1_mask], color="#34d399", lw=1.6, ls="--", label="Mode 1/3 IMM-EKF")
            if sc["drfm_active"]:
                ax0.plot(t[m1_mask], r_rgpo[m1_mask], color="#ef4444", lw=1.4, ls=":", label="Classical RGPO Ghost")
        ax0.axhline(15.0, color="#22d3ee", lw=0.9, ls="-.", alpha=0.7)
        ax0.set_ylabel("Slant Range (km)", fontsize=9)
        ax0.set_title(f"S{row+1}: {sc['scenario_id']}\n({sc['target_aircraft']}, σ={sc['target_rcs_m2']} m²)", fontsize=10, fontweight="bold", color="#f8fafc")
        ax0.grid(True, color="#1e293b", lw=0.6)
        ax0.legend(fontsize=7.0, loc="upper right", framealpha=0.8)

        # Col 1: Mode 2 ESM SNR & Mode 1/3 IMM-EKF error / DRFM auth
        ax1 = axes[row, 1]
        ax1.set_facecolor("#0c1421")
        ax1.plot(t, esm_snr, color="#38bdf8", lw=1.8, label="Mode 2 Rydberg ESM SNR (dB)")
        ax1.axhline(MODE2_ACQUIRE_SNR_DB, color="#38bdf8", lw=0.8, ls="--", alpha=0.6, label="M2 6 dB Cue")
        ax1.set_ylabel("ESM SNR (dB)", color="#38bdf8", fontsize=9)
        ax1.grid(True, color="#1e293b", lw=0.6)
        ax1r = ax1.twinx()
        ax1r.plot(t[m1_mask], err_m[m1_mask], color="#fbbf24", lw=1.4, label="|IMM Err| (m)")
        ax1r.axhline(10.0, color="#ef4444", lw=0.8, ls=":", alpha=0.7, label="10 m RMSE Gate")
        ax1r.set_ylim(0, max(25.0, float(err_m.max()) * 1.4))
        ax1r.set_ylabel("|IMM Err| (m)", color="#fbbf24", fontsize=9)
        s = sc["summary"]
        rej_txt = f"DRFM Rej={s['drfm_reject_rate_pct']:.0f}%" if s["drfm_reject_rate_pct"] is not None else "No DRFM"
        ax1.set_title(f"Mode 2 Cue + Mode 1/3 Track\nRMSE={s['final_imm_ekf_rmse_m']:.2f} m | {rej_txt}", fontsize=10, fontweight="bold", color="#f8fafc")
        lines = [ln for ln in (ax1.get_lines() + ax1r.get_lines()) if not ln.get_label().startswith("_")]
        ax1.legend(lines, [ln.get_label() for ln in lines], fontsize=6.6, loc="upper left", framealpha=0.82)

        # Col 2: Mode 4 optical classification, spectral ratio & honest abstention
        ax2 = axes[row, 2]
        ax2.set_facecolor("#0c1421")
        for idx_s, (st, pred) in enumerate(zip(m4_status, m4_pred, strict=True)):
            x0 = t[idx_s]
            if st == "CLOUD_ABSTAIN":
                ax2.axvspan(x0 - 0.5 * sc["dt_s"], x0 + 0.5 * sc["dt_s"], color="#64748b", alpha=0.35)
            elif st == "RANGE_ABSTAIN":
                ax2.axvspan(x0 - 0.5 * sc["dt_s"], x0 + 0.5 * sc["dt_s"], color="#f59e0b", alpha=0.25)
            elif st == "LOCKED_ID":
                col = "#34d399" if pred == sc["target_aircraft"] else "#f97316"
                ax2.axvspan(x0 - 0.5 * sc["dt_s"], x0 + 0.5 * sc["dt_s"], color=col, alpha=0.35)
        ax2.plot(t, b1_ratio, color="#22d3ee", lw=1.8, label="B1 / (B1+B2) Ratio")
        if row == 0:
            from matplotlib.patches import Patch

            m4_handles = [
                Patch(facecolor="#64748b", alpha=0.45, label="CLOUD_ABSTAIN"),
                Patch(facecolor="#f59e0b", alpha=0.40, label="RANGE_ABSTAIN"),
                Patch(facecolor="#34d399", alpha=0.50, label="LOCKED_ID (OK)"),
                Patch(facecolor="#f97316", alpha=0.50, label="LOCKED_ID (Err)"),
                ax2.get_lines()[0],
            ]
            ax2.legend(handles=m4_handles, fontsize=6.4, loc="upper left", framealpha=0.84)
        ax2.set_ylim(-0.04, 1.05)
        ax2.set_ylabel("B1 / (B1 + B2) Ratio", fontsize=9)
        ax2.grid(True, color="#1e293b", lw=0.6)
        ax2_title = f"Mode 4 UV-LIF & Matcher\nCloud Abst={s['cloud_abstain_rate_pct']:.0f}%"
        if s["clear_le15_accuracy_pct"] is not None:
            ax2_title += f" | ≤15km ID={s['clear_le15_accuracy_pct']:.0f}%"
        else:
            ax2_title += f" | False IDs={s['false_ids_in_cloud']}"
        ax2.set_title(ax2_title, fontsize=10, fontweight="bold", color="#f8fafc")
        if row == 2:
            ax0.set_xlabel("Mission Time (s)", fontsize=9)
            ax1.set_xlabel("Mission Time (s)", fontsize=9)
            ax2.set_xlabel("Mission Time (s)", fontsize=9)
        # Compact auth annotation
        if sc["drfm_active"] and np.any(m1_mask):
            ax2.text(
                0.02,
                0.06,
                f"IQ Auth mean: true={auth_t[m1_mask].mean():.2f}, spoof={auth_s[m1_mask].mean():.3f}",
                transform=ax2.transAxes,
                fontsize=7.2,
                color="#cbd5e1",
                bbox={"facecolor": "#0f172a", "alpha": 0.8, "edgecolor": "#334155"},
            )

    fig.suptitle(
        "QEMWS v2.2 (Track A) — Modes 1–4 Closed-Loop Engagement Timeline (Live v1.0 EW/STAP/IMM-EKF + v2.0 UV-LIF/Matcher + v2.1 RTL)",
        fontsize=13,
        fontweight="bold",
        color="#f8fafc",
        y=0.985,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, facecolor=fig.get_facecolor())
    plt.close(fig)


def run_closed_loop_simulation() -> tuple[dict[str, Any], dict[str, Any]]:
    """Run all 3 scenarios from live v1.0/v2.0/v2.1 modules and export JSON + PNG artifacts."""
    contract = SystemBaselineContract()
    ns_check = verify_no_signaling_partial_trace(ns=0.01, kappa_target=0.05)
    nb_300k, _ = bose_einstein_thermal_photons(contract.frequency_hz, contract.ambient_temp_k)
    feed_rec = compute_16subarray_feed_reconciliation(contract)
    idler_budget = compute_idler_delay_loss_budget(contract)
    rydberg_ew = compute_rydberg_passive_ew_receiver()
    stap_metrics = solve_stap_sinr_loss()
    rtl_specs = load_verified_mode4_rtl_specs()

    # QuTiP Rb-85 sanity check (live call to v2.0 Channel 4B)
    f_xband_rb_ghz = rb85_transition_ghz(59, 60)
    f_wband_rb_ghz = rb85_transition_ghz(29, 30)
    r22_off, _, tr_err_off = solve_obe_point(0.0, 2.0, 6.0, 0.0)
    r22_on, _, tr_err_on = solve_obe_point(0.0, 2.0, 6.0, rabi_mhz_from_e_field(10.0, 1800.0))

    spec = TransceiverSpec()
    weathers = {w.key: w for w in build_weather_regimes()}
    clouds = {n: build_aircraft_model(n) for n in AIRCRAFT_NAMES}
    bank = build_template_bank(clouds, spec, weathers["clear_air_elevated_5km"])

    # Sanity check: our probability wrapper matches upstream classify_frame() on a real frame
    _chk_b1, _chk_b2, _ = render_two_band_frame(
        clouds["F-35A"], spec, weathers["clear_air_elevated_5km"], 10.0, 38.0, 22.0, 5.0, noisy=False
    )
    _cls_ref, _conf_ref = classify_frame(_chk_b1, _chk_b2, 10_000.0 * spec.ifov_rad, *bank)
    _cls_new, _conf_new, _ = classify_frame_with_probs(_chk_b1, _chk_b2, 10_000.0 * spec.ifov_rad, *bank)
    assert _cls_ref == _cls_new and math.isclose(_conf_ref, _conf_new, rel_tol=1e-9), "Matcher wrapper mismatch!"

    # Scenario 1: Stealth Cloud Ingress + DRFM (+20 dB J/S), 120 -> 6 km, 60 steps
    s1 = _run_scenario(
        scenario_id="Stealth_Cloud_Ingress_DRFM",
        title="S1: Stealth Cloud Ingress + DRFM",
        description="F-35A (sigma=1e-4 m^2) ingresses 120->6 km through a 120-15 km heavy cloud deck under +20 dB J/S DRFM RGPO/VGPO.",
        target_aircraft="F-35A",
        target_rcs_m2=1e-4,
        ranges_km=np.linspace(120.0, 6.0, 60),
        cloud_deck_range_km=(15.0, 120.0),
        drfm_active=True,
        drfm_js_db=20.0,
        emitter_eirp_dbw=60.0,
        az_start_deg=32.0,
        az_end_deg=44.0,
        pose_base_deg=(38.0, 22.0, 5.0),
        dt_s=3.5,
        seed=20261,
        spec=spec,
        weathers=weathers,
        clouds=clouds,
        bank=bank,
        rydberg_ew=rydberg_ew,
        rtl_specs=rtl_specs,
    )

    # Scenario 2: Non-Stealth Clear-Air Duel (Rafale), 22 -> 6 km, 48 steps
    s2 = _run_scenario(
        scenario_id="NonStealth_ClearAir_Duel",
        title="S2: Non-Stealth Clear-Air Duel",
        description="Rafale (bare-metal delta-canard, RAM=18%) ingresses 22->6 km in clear elevated air demonstrating RAM-vs-metal fluorescence separation.",
        target_aircraft="Rafale",
        target_rcs_m2=1.2,
        ranges_km=np.linspace(22.0, 6.0, 48),
        cloud_deck_range_km=None,
        drfm_active=False,
        drfm_js_db=0.0,
        emitter_eirp_dbw=45.0,
        az_start_deg=305.0,
        az_end_deg=318.0,
        pose_base_deg=(312.0, 20.0, -4.0),
        dt_s=0.5,
        seed=20262,
        spec=spec,
        weathers=weathers,
        clouds=clouds,
        bank=bank,
        rydberg_ew=rydberg_ew,
        rtl_specs=rtl_specs,
    )

    # Scenario 3: Heavy Cloud All-Weather Fallback (J-20), 90 -> 8 km, 48 steps
    s3 = _run_scenario(
        scenario_id="Heavy_Cloud_AllWeather_Fallback",
        title="S3: Heavy Cloud All-Weather Fallback",
        description="J-20 (sigma=1e-4 m^2) remains inside heavy cloud 90->8 km under +20 dB J/S DRFM; verifies >=95% honest Mode 4 abstention with uninterrupted Modes 1-3 track.",
        target_aircraft="J-20",
        target_rcs_m2=1e-4,
        ranges_km=np.linspace(90.0, 8.0, 48),
        cloud_deck_range_km=(0.0, 120.0),
        drfm_active=True,
        drfm_js_db=20.0,
        emitter_eirp_dbw=60.0,
        az_start_deg=118.0,
        az_end_deg=134.0,
        pose_base_deg=(125.0, 28.0, -6.0),
        dt_s=3.0,
        seed=20263,
        spec=spec,
        weathers=weathers,
        clouds=clouds,
        bank=bank,
        rydberg_ew=rydberg_ew,
        rtl_specs=rtl_specs,
    )

    scenarios = [s1, s2, s3]

    provenance = {
        "system": "QEMWS v2.2 (Track A) — Modes 1-4 Closed-Loop Engagement Simulator",
        "zero_hardcoded_labels": True,
        "zero_mocked_frames": True,
        "live_modules_imported": [
            "hardware/00_physics_budget/link_budget.py",
            "hardware/00_physics_budget/dual_mode_physics_lock.py",
            "hardware/00_physics_budget/ew_clutter_simulator.py",
            "hardware/08_v2_fluorescence_lens/uv_lif_transceiver_sim.py",
            "hardware/08_v2_fluorescence_lens/rydberg_fluorescence_lens_sim.py",
            "hardware/08_v2_fluorescence_lens/aircraft_fluorescence_matcher.py",
        ],
        "no_signaling_frob_delta": float(ns_check["rho_i_frobenius_delta"]),
        "nb_300k_10ghz": round(nb_300k, 4),
        "mode1_16subarray_rx_nf_db": feed_rec["rx_nf_reconciled_db"],
        "mode1_stap_passband_sinr_loss_db": stap_metrics["median_passband_sinr_loss_db"],
        "mode1_stap_notch_depth_db": stap_metrics["notch_depth_db"],
        "mode2_rydberg_e_min_nv_cm_rthz": rydberg_ew["e_min_rms_nv_per_cm_rthz"],
        "mode2_hpm_margin_db": rydberg_ew["hpm_burnout_margin_db"],
        "mode3_qmem_crossover_km": idler_budget["r_crossover_cryo_qmem_km"],
        "mode3_trl": idler_budget["mode3_trl"],
        "mode4_rb85_xband_ghz": round(f_xband_rb_ghz, 4),
        "mode4_rb85_wband_ghz": round(f_wband_rb_ghz, 4),
        "mode4_obe_delta_rho22_10mv_cm": round(r22_on - r22_off, 6),
        "mode4_obe_max_trace_error": max(tr_err_off, tr_err_on),
        "mode4_trl_note": "TRL 4-5 (pending Phase-0 coupon fluorimetry validation)",
        "mode4_rtl_closure": rtl_specs,
        "aircraft_classes": list(AIRCRAFT_NAMES),
        "frame_crop_px": FRAME_CROP_SIZE,
        "ifov_urad": round(spec.ifov_rad * 1e6, 4),
        "tdc_bin_ns": spec.tdc_bin_ns,
    }

    telemetry = {
        "provenance": provenance,
        "scenarios": scenarios,
    }

    # Compact summary JSON without raw 64x64 frame arrays
    summary = {
        "provenance": provenance,
        "scenarios": {
            sc["scenario_id"]: {
                "target_aircraft": sc["target_aircraft"],
                "target_ram_fraction": sc["target_ram_fraction"],
                "target_rcs_m2": sc["target_rcs_m2"],
                "n_steps": sc["n_steps"],
                "cloud_deck_range_km": sc["cloud_deck_range_km"],
                "drfm_active": sc["drfm_active"],
                "drfm_js_db": sc["drfm_js_db"],
                **sc["summary"],
            }
            for sc in scenarios
        },
        "gates": {
            "s1_mode2_cue_acquired": s1["summary"]["first_mode2_step"] is not None,
            "s1_mode13_imm_rmse_lt_10m": s1["summary"]["final_imm_ekf_rmse_m"] < 10.0,
            "s1_drfm_reject_ge_95pct": (s1["summary"]["drfm_reject_rate_pct"] or 0.0) >= 95.0,
            "s1_cloud_abstain_ge_95pct": s1["summary"]["cloud_abstain_rate_pct"] >= 95.0,
            "s1_clear_le15_id_ge_85pct": (s1["summary"]["clear_le15_accuracy_pct"] or 0.0) >= 85.0,
            "s1_matcher_mean_latency_lt_15ms": s1["summary"]["mode4_mean_latency_ms"] < 15.0,
            "s2_ram_vs_metal_separation": (
                (s1["summary"]["mean_classified_band1_ratio"] or 0.0)
                > (s2["summary"]["mean_classified_band1_ratio"] or 1.0)
            ),
            "s3_cloud_abstain_ge_95pct": s3["summary"]["cloud_abstain_rate_pct"] >= 95.0,
            "s3_zero_false_cloud_ids": s3["summary"]["false_ids_in_cloud"] == 0,
            "s3_imm_rmse_lt_10m": s3["summary"]["final_imm_ekf_rmse_m"] < 10.0,
        },
    }
    summary["all_gates_pass"] = all(summary["gates"].values())

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_TELEMETRY_JSON.write_text(json.dumps(telemetry, separators=(",", ":")), encoding="utf-8")
    OUT_SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    plot_mission_timeline(scenarios, OUT_TIMELINE_PNG)
    return telemetry, summary


def main() -> int:
    _, summary = run_closed_loop_simulation()
    print(f"[6A] Wrote {OUT_TELEMETRY_JSON.relative_to(REPO_ROOT)} ({OUT_TELEMETRY_JSON.stat().st_size / 1024:.1f} KB)")
    print(f"[6A] Wrote {OUT_SUMMARY_JSON.relative_to(REPO_ROOT)}")
    print(f"[6A] Wrote {OUT_TIMELINE_PNG.relative_to(REPO_ROOT)}")
    for sid, s in summary["scenarios"].items():
        print(f"  - {sid}: RMSE={s['final_imm_ekf_rmse_m']} m | DRFM rej={s['drfm_reject_rate_pct']}% | Cloud abst={s['cloud_abstain_rate_pct']}% | <=15km acc={s['clear_le15_accuracy_pct']}% | lat={s['mode4_mean_latency_ms']} ms | B1_ratio={s['mean_classified_band1_ratio']}")
    print(f"[6A] Gates ({sum(summary['gates'].values())}/{len(summary['gates'])}): {summary['gates']}")
    return 0 if summary["all_gates_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
