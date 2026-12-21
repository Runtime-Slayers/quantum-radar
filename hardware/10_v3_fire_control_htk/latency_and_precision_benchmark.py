"""QEMWS v3.0 — End-to-End Electronic Reaction Latency & HTK Precision Benchmark.

Strictly separates:
1. Electronic Fire-Control Reaction Time (HARD GATE A: mean & p99 <= 30.0 ms):
   - Mode 4 RTL hardware detection latency (loaded verbatim from verified v2.1 closure
     artifact: ``197.5 ns`` max, ``55.25 ns`` mean)
   - Live 3D IMM-UKF Track Lock step (``ThreeModelIMMUKF.step``)
   - Live Threat ID / kinematic classification check
   - Live 3D Trajectory Prediction + Exact PIP convergence (Brent + damped Newton)
   - Live QuantumGuard-style HMAC-SHA256 Launch Packet generation & constant-time verify
   Measured with ``time.perf_counter_ns()`` across N >= 200 live trials.
2. Physical Mechanical / Pyrotechnic Delays (HONEST SEPARATION — NOT merged into electronic gate):
   - Squib / solid rocket-motor ignition delay: 50 to 150 ms
   - Canister exit / launch tube clearance: 200 to 400 ms
3. Terminal Hit-to-Kill Precision:
   - HARD GATE B: Nominal threats S1, S2, S3, S4 terminal 3D miss distance < 10.0 mm.
   - HONEST STRESS GATE C: S5 (Mach 7 HGV, sudden 20g jink at t_go = 0.05 s) reported
     against theoretical actuator-lag physical floor and target airframe radius (600 mm).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[1]
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from multi_sensor_3d_tracker import (  # noqa: E402
    ThreeModelIMMUKF,
    run_tracker_validation,
    simulate_sensor_measurements,
)
from terminal_htk_guidance_sim import run_monte_carlo_suite  # noqa: E402
from threat_trajectory_and_pip import (  # noqa: E402
    THREAT_SPECS,
    AuthenticatedLaunchBus,
    InterceptorProfile,
    check_hgv_physics_residual,
    predict_trajectory,
    solve_predicted_intercept_point,
)

OUT_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "v3_fire_control_htk"
RTL_CLOSURE_PATH = (
    REPO_ROOT
    / "hardware"
    / "pdr_evidence"
    / "v2b_mode4_cdr"
    / "rtl"
    / "mode4_rtl_closure.json"
)

ELECTRONIC_LATENCY_GATE_MS = 30.0
NOMINAL_MISS_GATE_MM = 10.0


def load_verified_v21_rtl_latency_ns() -> dict[str, float]:
    """Read verified v2.1 Mode 4 Timepix3 RTL latency verbatim from closure artifact."""
    if not RTL_CLOSURE_PATH.exists():
        raise FileNotFoundError(
            f"Missing verified v2.1 RTL closure artifact: {RTL_CLOSURE_PATH}"
        )
    rtl = json.loads(RTL_CLOSURE_PATH.read_text(encoding="utf-8"))
    sim = rtl["simulation"]
    return {
        "mean_frame_end_latency_ns": float(sim["mean_frame_end_latency_ns"]),
        "max_frame_end_latency_ns": float(sim["max_frame_end_latency_ns"]),
        "max_frame_end_latency_ms": float(sim["max_frame_end_latency_ns"]) / 1e6,
    }


def benchmark_electronic_reaction_pipeline(
    n_trials: int = 200, seed: int = 2026
) -> dict[str, Any]:
    """Time the live detection-to-authenticated-launch pipeline across N >= 200 trials."""
    if n_trials < 200:
        raise ValueError(f"HARD GATE A requires N >= 200 trials, got {n_trials}")
    rtl = load_verified_v21_rtl_latency_ns()
    rng = np.random.default_rng(seed)

    spec_s4 = THREAT_SPECS["S4"]
    x_true = np.array(
        [12000.0, 18000.0, 9000.0, -320.0, -380.0, 0.0, 32.0, -28.0, 0.0],
        dtype=np.float64,
    )
    tracker = ThreeModelIMMUKF(
        x_true + np.array([2.0, -2.0, 1.0, 0.5, -0.5, 0.0, 0.0, 0.0, 0.0])
    )
    bus = AuthenticatedLaunchBus()
    prof = InterceptorProfile()
    int_pos0 = np.array([0.0, 0.0, 0.0], dtype=np.float64)

    # Warm-up (10 iterations) so Python/NumPy/BLAS caches reflect operational steady-state
    for k in range(10):
        meas = simulate_sensor_measurements(x_true, rng, cloud_blocked=False)
        est = tracker.step(0.05, meas)
        pip = solve_predicted_intercept_point(
            est.state_enu[0:3], est.state_enu[3:6], int_pos0, spec_s4, profile=prof
        )
        pkt = bus.build_launch_packet(seq=k + 1, pip=pip, threat_code="S4")
        ok, _, _ = bus.verify_launch_packet(pkt)
        if not ok:
            raise RuntimeError("Warm-up launch packet auth failed")

    stage_track_ms = np.zeros(n_trials, dtype=np.float64)
    stage_id_ms = np.zeros(n_trials, dtype=np.float64)
    stage_pip_ms = np.zeros(n_trials, dtype=np.float64)
    stage_auth_ms = np.zeros(n_trials, dtype=np.float64)
    total_elec_ms = np.zeros(n_trials, dtype=np.float64)

    seq = 100
    for i in range(n_trials):
        meas = simulate_sensor_measurements(x_true, rng, cloud_blocked=False)
        t0 = time.perf_counter_ns()
        est = tracker.step(0.02, meas)
        t1 = time.perf_counter_ns()

        # Threat ID decision from live track speed + dominant IMM model
        speed = float(np.linalg.norm(est.state_enu[3:6]))
        threat_code = "S5" if speed > 1500.0 else ("S4" if speed > 320.0 else "S1")
        _ = (threat_code, est.dominant_model)
        t2 = time.perf_counter_ns()

        pip = solve_predicted_intercept_point(
            est.state_enu[0:3],
            est.state_enu[3:6],
            int_pos0,
            THREAT_SPECS[threat_code],
            profile=prof,
        )
        t3 = time.perf_counter_ns()

        seq += 1
        pkt = bus.build_launch_packet(seq=seq, pip=pip, threat_code=threat_code)
        ok, reason, _ = bus.verify_launch_packet(pkt)
        t4 = time.perf_counter_ns()
        if not ok:
            raise RuntimeError(
                f"Launch packet verification failed on trial {i}: {reason}"
            )

        stage_track_ms[i] = (t1 - t0) / 1e6
        stage_id_ms[i] = (t2 - t1) / 1e6
        stage_pip_ms[i] = (t3 - t2) / 1e6
        stage_auth_ms[i] = (t4 - t3) / 1e6
        total_elec_ms[i] = rtl["max_frame_end_latency_ms"] + (t4 - t0) / 1e6

    mean_ms = float(np.mean(total_elec_ms))
    p95_ms = float(np.percentile(total_elec_ms, 95))
    p99_ms = float(np.percentile(total_elec_ms, 99))
    max_ms = float(np.max(total_elec_ms))
    gate_a_pass = bool(
        mean_ms <= ELECTRONIC_LATENCY_GATE_MS and p99_ms <= ELECTRONIC_LATENCY_GATE_MS
    )

    return {
        "n_trials": n_trials,
        "rtl_v21_latency_ns": rtl,
        "quantumguard_handshake_ms": bus.handshake_ms,
        "quantumguard_provenance": bus.provenance_dict(),
        "stages_mean_ms": {
            "mode4_rtl_max_ms": round(rtl["max_frame_end_latency_ms"], 6),
            "imm_ukf_track_lock_ms": round(float(np.mean(stage_track_ms)), 4),
            "threat_id_ms": round(float(np.mean(stage_id_ms)), 5),
            "pip_trajectory_solve_ms": round(float(np.mean(stage_pip_ms)), 4),
            "live_quantumguard_aead_bus_ms": round(float(np.mean(stage_auth_ms)), 4),
            "live_quantumguard_aead_bus_p99_ms": round(float(np.percentile(stage_auth_ms, 99)), 4),
        },
        "total_electronic_ms": {
            "mean": round(mean_ms, 4),
            "p95": round(p95_ms, 4),
            "p99": round(p99_ms, 4),
            "max": round(max_ms, 4),
        },
        "gate_a_threshold_ms": ELECTRONIC_LATENCY_GATE_MS,
        "gate_a_pass": gate_a_pass,
        "pqc_backend": bus.pqc_backend,
        "physical_mechanical_delays_ms": {
            "note": "Honest separation: NOT included in electronic reaction-time gate",
            "squib_rocket_ignition_range_ms": [50.0, 150.0],
            "canister_exit_range_ms": [200.0, 400.0],
            "total_mechanical_range_ms": [250.0, 550.0],
            "total_electronic_plus_mechanical_range_ms": [
                round(mean_ms + 250.0, 2),
                round(mean_ms + 550.0, 2),
            ],
        },
    }


def _plot_bullseye_summary(
    htk: dict[str, Any], lat: dict[str, Any], out_png: Path
) -> None:
    """Render clean 2-panel engineering summary (latency waterfall + S1-S5 miss bullseye)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.2), facecolor="#0b1220")
    for ax in (ax1, ax2):
        ax.set_facecolor("#111b2e")
        ax.tick_params(colors="#cbd5e1")
        for sp in ax.spines.values():
            sp.set_color("#334155")

    # Left: Electronic (< 30 ms) vs Physical Mechanical Delays
    rtl_ns = float(lat["rtl_v21_latency_ns"]["max_frame_end_latency_ns"])
    labels = [
        "Mode 4 RTL\n(v2.1 max)",
        "IMM-UKF +\nPIP + Auth (mean)",
        "Total Elec.\n(p99)",
        "Motor Ignition\n(Physical)",
        "Canister Exit\n(Physical)",
    ]
    vals = [
        rtl_ns / 1e6,
        lat["total_electronic_ms"]["mean"] - (rtl_ns / 1e6),
        lat["total_electronic_ms"]["p99"],
        100.0,
        300.0,
    ]
    xerrs = [0.0, 0.0, 0.0, 50.0, 100.0]  # 50-150 ms ignition, 200-400 ms canister exit
    colors = [
        "#22d3ee",
        "#38bdf8",
        "#10b981" if lat["gate_a_pass"] else "#ef4444",
        "#f59e0b",
        "#f97316",
    ]
    y_pos = np.arange(len(labels))
    bars = ax1.barh(
        y_pos,
        vals,
        xerr=xerrs,
        error_kw={"ecolor": "#e2e8f0", "elinewidth": 1.2, "capsize": 3},
        color=colors,
        height=0.58,
    )
    ax1.axvline(
        30.0,
        color="#ef4444",
        linestyle="--",
        linewidth=1.4,
        label="Electronic Gate (30.0 ms)",
    )
    ax1.set_xlim(0.0, 490.0)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels, color="#e2e8f0", fontsize=8.5)
    ax1.invert_yaxis()
    ax1.set_xlabel("Latency (ms)", color="#cbd5e1")
    ax1.set_title(
        "QEMWS v3.0 Reaction-Time Waterfall\n(Electronic vs. Physical Separation)",
        color="#f8fafc",
        fontsize=10.5,
    )
    ax1.legend(
        loc="upper right",
        facecolor="#0f172a",
        edgecolor="#334155",
        labelcolor="#f1f5f9",
        fontsize=8,
    )
    value_labels = [
        f"{rtl_ns:.1f} ns",
        f"{vals[1]:.2f} ms",
        f"{vals[2]:.2f} ms",
        "50-150 ms",
        "200-400 ms",
    ]
    for bar, v, err, txt in zip(bars, vals, xerrs, value_labels, strict=True):
        right_edge = v + err
        x_txt = max(right_edge + 8.0, 38.0) if right_edge < 30.0 else (right_edge + 8.0)
        ax1.text(
            x_txt,
            bar.get_y() + bar.get_height() / 2.0,
            txt,
            va="center",
            color="#e2e8f0",
            fontsize=8,
        )

    # Right: S1-S5 miss distance (mean, p95, max in mm)
    sids = ["S1", "S2", "S3", "S4", "S5"]
    x = np.arange(len(sids))
    w = 0.25
    means = [htk["scenarios"][s]["miss_mean_mm"] for s in sids]
    p95s = [htk["scenarios"][s]["miss_p95_mm"] for s in sids]
    maxs = [htk["scenarios"][s]["miss_max_mm"] for s in sids]
    ax2.bar(x - w, means, width=w, color="#38bdf8", label="Mean")
    ax2.bar(x, p95s, width=w, color="#818cf8", label="p95")
    ax2.bar(x + w, maxs, width=w, color="#f43f5e", label="Max")
    ax2.axhline(
        10.0,
        color="#10b981",
        linestyle="--",
        linewidth=1.4,
        label="Nominal Gate (10.0 mm)",
    )
    ax2.set_yscale("log")
    ax2.set_xticks(x)
    ax2.set_xticklabels(
        ["S1\nQuad", "S2\nCruise", "S3\nBallistic", "S4\nF-35A", "S5\nHGV 20g"],
        color="#e2e8f0",
        fontsize=8.5,
    )
    ax2.set_ylabel("3D Miss Distance (mm, log scale)", color="#cbd5e1")
    ax2.set_title(
        "Terminal HTK Miss Distance (N=50 MC/Scenario)\nZEM-SMG + 0.8 ms 60g DACS + 0.02 px Seeker",
        color="#f8fafc",
        fontsize=10.5,
    )
    ax2.legend(
        loc="upper left",
        facecolor="#0f172a",
        edgecolor="#334155",
        labelcolor="#f1f5f9",
        fontsize=8,
    )
    ax2.grid(axis="y", color="#1e293b", linewidth=0.7)

    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


def run_full_benchmark(
    n_latency_trials: int = 200, n_mc_runs: int = 50, seed: int = 2026
) -> dict[str, Any]:
    """Execute tracker validation, HGV residual audit, latency bench, and HTK Monte Carlo."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tracker_res = run_tracker_validation(seed=seed)
    (OUT_DIR / "tracker_validation.json").write_text(
        json.dumps(tracker_res, indent=2), encoding="utf-8"
    )

    # HGV-PINN continuous physics residual check
    t_h, p_h, v_h = predict_trajectory(
        np.array([25000.0, 25000.0, 28000.0]),
        np.array([-1450.0, -1450.0, -120.0]),
        THREAT_SPECS["S5"],
        t_horizon_s=15.0,
        dt=0.05,
    )
    hgv_residual = check_hgv_physics_residual(t_h, p_h, v_h, THREAT_SPECS["S5"])
    pip_s5 = solve_predicted_intercept_point(
        np.array([25000.0, 25000.0, 28000.0]),
        np.array([-1450.0, -1450.0, -120.0]),
        np.array([0.0, 0.0, 0.0]),
        THREAT_SPECS["S5"],
    )

    lat_res = benchmark_electronic_reaction_pipeline(
        n_trials=n_latency_trials, seed=seed
    )
    htk_res = run_monte_carlo_suite(n_runs=n_mc_runs, seed=seed)
    (OUT_DIR / "htk_engagement_results.json").write_text(
        json.dumps(htk_res, indent=2), encoding="utf-8"
    )

    # Adversarial live QuantumGuard spoofing, replay, downgrade, wrong-epoch & ML-DSA-87 attestation audit
    from quantumguard_fire_bus import build_raw_unauthenticated_downgrade_frame

    bus = AuthenticatedLaunchBus()
    good_pkt = bus.build_launch_packet(seq=1, pip=pip_s5, threat_code="S5")
    ok_good, _, _ = bus.verify_launch_packet(good_pkt)
    ok_replay, replay_reason, _ = bus.verify_launch_packet(good_pkt)
    pkt2 = bus.build_launch_packet(seq=2, pip=pip_s5, threat_code="S5")
    bad_pkt = bytearray(pkt2)
    bad_pkt[24] ^= 0x01  # 1-bit flip inside AES-256-GCM encrypted PIP ciphertext
    ok_tamper, tamper_reason, _ = bus.verify_launch_packet(bytes(bad_pkt))
    ok_downgrade, dg_reason, _ = bus.verify_launch_packet(
        build_raw_unauthenticated_downgrade_frame(seq=9)
    )
    # Wrong-epoch frame test (advance sender epoch only without receiver)
    bus._tx_ch.ratchet()
    wrong_ep_pkt = bus.build_launch_packet(seq=3, pip=pip_s5, threat_code="S5")
    ok_epoch, ep_reason, _ = bus.verify_launch_packet(wrong_ep_pkt)
    # Audited per-engagement ML-DSA-87 attestation check on fresh bus
    att_bus = AuthenticatedLaunchBus()
    t_att0 = time.perf_counter_ns()
    att_pkt = att_bus.build_launch_packet(
        seq=1, pip=pip_s5, threat_code="S5", attest_mldsa87=True
    )
    ok_att, _, _ = att_bus.verify_launch_packet(
        att_pkt, require_mldsa87_attestation=True
    )
    mldsa87_attest_ms = round((time.perf_counter_ns() - t_att0) / 1e6, 4)
    unauthorized = bus.authorized_launches - 1

    nominal_pass_all = all(
        htk_res["scenarios"][sid]["miss_max_mm"] < NOMINAL_MISS_GATE_MM
        for sid in ("S1", "S2", "S3", "S4")
    )
    nominal_failures = {
        sid: {
            "mean_mm": htk_res["scenarios"][sid]["miss_mean_mm"],
            "p95_mm": htk_res["scenarios"][sid]["miss_p95_mm"],
            "max_mm": htk_res["scenarios"][sid]["miss_max_mm"],
            "root_cause_note": (
                "Check seeker noise floor, KF acceleration lag, or DACS actuator lag tau=0.8ms / dt=0.5ms"
                if htk_res["scenarios"][sid]["miss_max_mm"] >= NOMINAL_MISS_GATE_MM
                else "PASS"
            ),
        }
        for sid in ("S1", "S2", "S3", "S4")
    }

    summary = {
        "system": "QEMWS v3.1 — Live QuantumGuard CNSA 2.0 Fire-Control & Millimetre HTK Benchmark",
        "latency_benchmark": lat_res,
        "hgv_pinn_residual": hgv_residual,
        "pip_s5_example": {
            "x_int_m": round(pip_s5.x_int, 3),
            "y_int_m": round(pip_s5.y_int, 3),
            "z_int_m": round(pip_s5.z_int, 3),
            "t_intercept_s": round(pip_s5.t_intercept_s, 4),
            "closing_velocity_mps": round(pip_s5.closing_velocity_mps, 2),
            "residual_m": round(pip_s5.residual_m, 6),
            "converged": pip_s5.converged,
            "method": pip_s5.method,
        },
        "auth_bus_audit": {
            **bus.provenance_dict(),
            "valid_packet_accepted": ok_good,
            "replay_rejected": (not ok_replay),
            "replay_reason": replay_reason,
            "tamper_rejected": (not ok_tamper),
            "tamper_reason": tamper_reason,
            "downgrade_rejected": (not ok_downgrade),
            "downgrade_reason": dg_reason,
            "wrong_epoch_rejected": (not ok_epoch),
            "wrong_epoch_reason": ep_reason,
            "mldsa87_attestation_verified": ok_att,
            "mldsa87_attestation_sign_verify_ms": mldsa87_attest_ms,
            "unauthorized_launches": unauthorized,
        },
        "gate_b_nominal_mm_threshold": NOMINAL_MISS_GATE_MM,
        "gate_b_nominal_pass_all": nominal_pass_all,
        "gate_b_diagnostics": nominal_failures,
        "gate_c_s5_stress_audit": {
            "miss_mean_mm": htk_res["scenarios"]["S5"]["miss_mean_mm"],
            "miss_p95_mm": htk_res["scenarios"]["S5"]["miss_p95_mm"],
            "miss_max_mm": htk_res["scenarios"]["S5"]["miss_max_mm"],
            "airframe_radius_mm": htk_res["scenarios"]["S5"]["airframe_radius_mm"],
            "body_hit_rate_pct": htk_res["scenarios"]["S5"]["body_hit_rate_pct"],
            "theoretical_pure_lag_floor_mm": htk_res["scenarios"]["S5"][
                "theoretical_pure_lag_floor_mm"
            ],
            "theoretical_filter_plus_lag_floor_mm": htk_res["scenarios"]["S5"][
                "theoretical_filter_plus_lag_floor_mm"
            ],
            "jink_executed_runs": htk_res["scenarios"]["S5"]["jink_executed_runs"],
        },
    }
    (OUT_DIR / "latency_precision_benchmark.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    _plot_bullseye_summary(htk_res, lat_res, OUT_DIR / "htk_bullseye_summary.png")
    return summary


def main() -> int:
    res = run_full_benchmark(n_latency_trials=200, n_mc_runs=50, seed=2026)
    lat = res["latency_benchmark"]
    print(
        f"GATE A (<= 30.0 ms): {'PASS' if lat['gate_a_pass'] else 'FAIL'} | "
        f"mean={lat['total_electronic_ms']['mean']:.3f} ms | p99={lat['total_electronic_ms']['p99']:.3f} ms"
    )
    print(
        f"GATE B (< 10.0 mm S1-S4): {'PASS' if res['gate_b_nominal_pass_all'] else 'FAIL'}"
    )
    for sid, d in res["gate_b_diagnostics"].items():
        print(
            f"  {sid}: mean={d['mean_mm']:.3f} mm, p95={d['p95_mm']:.3f} mm, max={d['max_mm']:.3f} mm [{d['root_cause_note']}]"
        )
    s5 = res["gate_c_s5_stress_audit"]
    print(
        f"GATE C (S5 20g Jink): mean={s5['miss_mean_mm']:.3f} mm, p95={s5['miss_p95_mm']:.3f} mm, "
        f"max={s5['miss_max_mm']:.3f} mm | body_hit={s5['body_hit_rate_pct']:.1f}% vs R={s5['airframe_radius_mm']:.0f} mm"
    )
    print(
        f"Auth bus: valid={res['auth_bus_audit']['valid_packet_accepted']} "
        f"replay_rej={res['auth_bus_audit']['replay_rejected']} "
        f"tamper_rej={res['auth_bus_audit']['tamper_rejected']}"
    )
    return 0 if (lat["gate_a_pass"] and res["gate_b_nominal_pass_all"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
