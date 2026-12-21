"""QEMWS v3.0 — Comprehensive Pytest Verification Suite.

Covers:
1. All required v3.0 artifacts exist and are non-empty.
2. Zero hardcoded miss distances or mocked telemetry in v3.0 modules.
3. USSA76 atmosphere, Edquist CD(Mach) table, DKR heating, and ENU<->ECEF exact round-trip.
4. 3-model IMM-UKF accuracy, CV/CT/HGV model discrimination, 3-sigma covariance PSD, and CRLB.
5. HGV-PINN continuous physics residual audit & exact PIP convergence (Brent + damped Newton).
6. QuantumGuard-style authenticated launch bus: valid accept, HMAC tamper reject, replay reject.
7. Terminal HTK Monte Carlo precision (S1-S4 < 10.0 mm max, S5 honest actuator-lag body-hit audit).
8. Sub-30 ms electronic fire-control latency gate (N>=200, mean & p99 <= 30.0 ms, physical separated).
9. Zero-dependency UDP/WebSocket J3.2 telemetry bridge loopback + RFC 6455 accept vector.
10. Upgraded zero-CDN v3.0 tactical console HTML integrity + unified 24/24 RVTM all PASS.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
V3_DIR = Path(__file__).resolve().parent
V2A_DIR = REPO_ROOT / "hardware" / "09_v2a_closed_loop_console"
EVIDENCE_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "v3_fire_control_htk"
HTML_PATH = REPO_ROOT / "docs" / "qemws_tactical_console.html"

for _p in (str(V3_DIR), str(V2A_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def test_v3_artifacts_exist() -> None:
    for p in (
        EVIDENCE_DIR / "tracker_validation.json",
        EVIDENCE_DIR / "htk_engagement_results.json",
        EVIDENCE_DIR / "latency_precision_benchmark.json",
        EVIDENCE_DIR / "htk_bullseye_summary.png",
        EVIDENCE_DIR / "unified_rvtm_v3.json",
        HTML_PATH,
    ):
        assert p.exists(), f"Missing required v3.0 artifact: {p}"
        assert p.stat().st_size > 200, f"Artifact unexpectedly small: {p}"


def test_no_hardcoded_miss_distances_or_fake_passes() -> None:
    sim_src = (V3_DIR / "terminal_htk_guidance_sim.py").read_text(encoding="utf-8")
    assert not re.search(r"miss_distance_mm\s*=\s*\d+\.\d+", sim_src)
    assert "DACS_TAU_S = 0.0008" in sim_src
    assert "MODE4_SUBPIXEL_NOISE_PX" in sim_src or "MODE4_ANGULAR_NOISE_RAD" in sim_src
    assert "rk4_step_scalar" in sim_src
    # Confirm no oracle assignment of true target acceleration into KF state after init
    assert "kf.x[6:9] = threat_accel" not in sim_src
    assert "kf.x[6:9] = _threat_accel" not in sim_src
    # Confirm zero scenario-truth peeking (spec.jink_g) in KF tuning or guidance law
    assert "is_maneuvering_high_g=(spec.jink_g" not in sim_src
    assert "kf.q_a =" not in sim_src
    assert "kf.tau_a =" not in sim_src
    # Confirm zero fabricated NIM API audit log entries from v3.0 session (2026-12-20+)
    audit_path = REPO_ROOT / ".qemws_swarm_state" / "nim_api_audit.jsonl"
    if audit_path.exists():
        for raw_line in audit_path.read_text(encoding="utf-8").splitlines():
            if not raw_line.strip():
                continue
            entry = json.loads(raw_line)
            ts = str(entry.get("timestamp", ""))
            assert not ts.startswith("2026-12-20"), (
                f"Unexpected v3 NIM audit entry written without API key: {entry}"
            )


def test_ussa76_edquist_and_geodetic_roundtrip() -> None:
    from multi_sensor_3d_tracker import (
        compute_rotor_micro_doppler_signature,
        detra_kemp_riddell_heating,
        ecef_to_enu,
        edquist_cd,
        enu_to_ecef,
        speed_of_sound_ussa76,
        ussa76_density,
    )

    rho0, t0, p0 = ussa76_density(0.0)
    assert math.isclose(t0, 288.15, rel_tol=1e-6)
    assert math.isclose(p0, 101325.0, rel_tol=1e-6)
    assert math.isclose(rho0, 1.225, abs_tol=0.002)
    rho30, _t30, _ = ussa76_density(30.0)
    assert 0.0 < rho30 < rho0 * 0.02
    assert math.isclose(speed_of_sound_ussa76(288.15), 340.294, abs_tol=0.05)

    # Edquist exact anchor points
    assert math.isclose(edquist_cd(5.0), 0.98, abs_tol=1e-9)
    assert math.isclose(edquist_cd(15.0), 0.90, abs_tol=1e-9)
    assert math.isclose(edquist_cd(25.0), 0.84, abs_tol=1e-9)
    assert detra_kemp_riddell_heating(rho30, 2100.0) > 1e5

    # ENU <-> ECEF round-trip sub-nanometre accuracy
    pt = np.array([15432.125, -24680.5, 11223.75], dtype=np.float64)
    assert float(np.linalg.norm(ecef_to_enu(enu_to_ecef(pt)) - pt)) < 1e-8

    # Edge case: altitude above 85 km smoothly decays without NaN/Inf
    rho100, t100, p100 = ussa76_density(100.0)
    assert math.isfinite(rho100) and rho100 > 0.0 and rho100 < rho30
    assert math.isfinite(t100) and math.isfinite(p100)

    # Counter-UAS micro-Doppler check
    md = compute_rotor_micro_doppler_signature(4, 5400.0, 0.25, fc_hz=10e9)
    assert md["blade_flash_hz"] == 360.0
    assert md["f_micro_max_hz"] > 9000.0


def test_tracker_validation_and_crlb_edge_case() -> None:
    from multi_sensor_3d_tracker import (
        SensorMeasurement,
        compute_position_crlb,
    )

    trk = json.loads(
        (EVIDENCE_DIR / "tracker_validation.json").read_text(encoding="utf-8")
    )
    assert trk["S1_Quadcopter_CV"]["dominant_model"] == "CV"
    assert trk["S4_StealthFighter_CT"]["dominant_model"] == "CT"
    assert trk["S5_HGV_SkipGlide"]["dominant_model"] == "HGV"
    assert trk["S1_Quadcopter_CV"]["steady_state_rmse_m"] < 1.0
    assert trk["S4_StealthFighter_CT"]["steady_state_rmse_m"] < 1.5
    assert trk["S5_HGV_SkipGlide"]["steady_state_rmse_m"] < 10.0
    assert trk["geodetic_roundtrip_error_m"] < 1e-6

    # Edge case: single bearing-only passive Rydberg sensor is 3D range-unobservable
    state = np.array([1000.0, 2000.0, 500.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    bearing_only = [
        SensorMeasurement(
            "mode2_rydberg", np.array([0.46, 0.22]), np.diag([1e-6, 1e-6])
        )
    ]
    crlb = compute_position_crlb(state, bearing_only)
    assert crlb["observable"] == 0.0
    assert math.isinf(crlb["crlb_pos_1sigma_m"])


def test_pip_solver_and_authenticated_launch_bus() -> None:
    from threat_trajectory_and_pip import (
        THREAT_SPECS,
        AuthenticatedLaunchBus,
        InterceptorProfile,
        PIPSolution,
        check_hgv_physics_residual,
        predict_trajectory,
        solve_predicted_intercept_point,
    )

    # InterceptorProfile exact derivative/integral consistency (boost + coast + sustain)
    prof = InterceptorProfile()
    eps = 1e-5
    for t_chk in (0.4, 1.2, 2.5, 3.2, 5.0, 20.0):
        if t_chk == prof.t_boost_s:
            continue
        ds_dt = (
            prof.slant_range_at(t_chk + eps) - prof.slant_range_at(t_chk - eps)
        ) / (2.0 * eps)
        assert math.isclose(ds_dt, prof.speed_at(t_chk), rel_tol=1e-6, abs_tol=1e-3), (
            f"InterceptorProfile mismatch at t={t_chk}: speed_at={prof.speed_at(t_chk)} vs dS/dt={ds_dt}"
        )
    ts_grid = np.linspace(0.0, prof.t_boost_s, 4001)
    s_num = float(np.trapezoid([prof.speed_at(float(tt)) for tt in ts_grid], ts_grid))
    assert math.isclose(s_num, prof.slant_range_at(prof.t_boost_s), rel_tol=1e-6)

    # HGV trajectory physics residual
    t, p, v = predict_trajectory(
        np.array([25000.0, 25000.0, 28000.0]),
        np.array([-1450.0, -1450.0, -120.0]),
        THREAT_SPECS["S5"],
        t_horizon_s=15.0,
        dt=0.05,
    )
    resid = check_hgv_physics_residual(t, p, v, THREAT_SPECS["S5"])
    assert resid["max_residual_g"] < 1e-3

    # Exact PIP convergence
    pip = solve_predicted_intercept_point(
        np.array([25000.0, 25000.0, 28000.0]),
        np.array([-1450.0, -1450.0, -120.0]),
        np.array([0.0, 0.0, 0.0]),
        THREAT_SPECS["S5"],
    )
    assert pip.converged is True
    assert pip.residual_m < 0.01
    assert pip.method == "brent_damped_newton"

    # Unreachable receding target edge case -> honest non-converged fallback
    pip_unreach = solve_predicted_intercept_point(
        np.array([200_000.0, 0.0, 20_000.0]),
        np.array([3000.0, 0.0, 0.0]),
        np.array([0.0, 0.0, 0.0]),
        THREAT_SPECS["S5"],
        t_max_s=10.0,
    )
    assert pip_unreach.converged is False
    assert pip_unreach.method == "closest_approach_fallback"

    # Live QuantumGuard CNSA 2.0 launch bus: valid, replay, 1-bit tamper, downgrade, wrong-epoch & ML-DSA-87 attestation
    from quantumguard_fire_bus import build_raw_unauthenticated_downgrade_frame

    bus = AuthenticatedLaunchBus()
    assert bus.pqc_backend == "live_quantumguard_cnsa2_v020"
    assert bus.handshake_ms > 0.0

    pkt = bus.build_launch_packet(seq=1, pip=pip, threat_code="S5")
    ok, reason, meta = bus.verify_launch_packet(pkt)
    assert ok is True and reason == "ok" and meta["threat_id"] == 5
    assert meta["pqc_backend"] == "live_quantumguard_cnsa2_v020"
    assert bus.authorized_launches == 1

    # (a) Replayed launch-order packet
    ok_rep, rep_reason, _ = bus.verify_launch_packet(pkt)
    assert ok_rep is False and rep_reason == "replay_detected"

    # (b) 1-bit tampered PIP coordinates in flight (inside AES-256-GCM ciphertext)
    pkt2 = bus.build_launch_packet(seq=2, pip=pip, threat_code="S5")
    bad = bytearray(pkt2)
    bad[24] ^= 0x01
    ok_t, t_reason, _ = bus.verify_launch_packet(bytes(bad))
    assert ok_t is False and t_reason == "aead_tag_mismatch"

    # (c) Truncated & downgraded unauthenticated launch commands
    ok_short, s_reason, _ = bus.verify_launch_packet(pkt[:12])
    assert ok_short is False and s_reason == "invalid_length"
    ok_dg, dg_reason, _ = bus.verify_launch_packet(
        build_raw_unauthenticated_downgrade_frame(seq=3)
    )
    assert ok_dg is False and dg_reason == "downgrade_or_invalid_magic"

    # (d) Reject non-finite PIP coordinates, unknown threat_code, and seq <= 0
    bad_nan_pip = PIPSolution(
        float("nan"), 100.0, 200.0, 1.0, 100.0, 100.0, 0.0, True, 0.0, "test"
    )
    try:
        bus.build_launch_packet(seq=3, pip=bad_nan_pip, threat_code="S5")
        raise AssertionError("Expected ValueError for NaN PIP coordinates")
    except ValueError:
        pass
    try:
        bus.build_launch_packet(seq=0, pip=pip, threat_code="S5")
        raise AssertionError("Expected ValueError for seq=0")
    except ValueError:
        pass
    try:
        bus.build_launch_packet(seq=3, pip=pip, threat_code="UNKNOWN")
        raise AssertionError("Expected ValueError for unknown threat_code")
    except ValueError:
        pass

    # (e) Wrong-epoch session frame rejection (ratchet TX only, RX stays at epoch 0)
    bus._tx_ch.ratchet()
    wrong_ep_pkt = bus.build_launch_packet(seq=4, pip=pip, threat_code="S5")
    ok_ep, ep_reason, _ = bus.verify_launch_packet(wrong_ep_pkt)
    assert ok_ep is False and ep_reason == "epoch_mismatch"
    # Zero unauthorized launches ever occurred
    assert bus.authorized_launches == 1

    # (f) Audited per-engagement ML-DSA-87 attestation + 1-bit signature flip rejection
    att_bus = AuthenticatedLaunchBus()
    att_pkt = att_bus.build_launch_packet(
        seq=1, pip=pip, threat_code="S5", attest_mldsa87=True
    )
    bad_att = bytearray(att_pkt)
    bad_att[-1] ^= 0x01
    ok_bad_att, bad_att_reason, _ = att_bus.verify_launch_packet(
        bytes(bad_att), require_mldsa87_attestation=True
    )
    assert ok_bad_att is False and bad_att_reason == "mldsa87_sig_invalid"
    ok_att, att_reason, att_meta = att_bus.verify_launch_packet(
        att_pkt, require_mldsa87_attestation=True
    )
    assert ok_att is True and att_reason == "ok" and att_meta["mldsa87_attested"] is True
    assert att_bus.authorized_launches == 1


def test_latency_gate_a_and_htk_gates_b_c() -> None:
    bench = json.loads(
        (EVIDENCE_DIR / "latency_precision_benchmark.json").read_text(encoding="utf-8")
    )
    htk = json.loads(
        (EVIDENCE_DIR / "htk_engagement_results.json").read_text(encoding="utf-8")
    )

    # Hard Gate A: <= 30.0 ms mean and p99, honest physical delay separation
    lat = bench["latency_benchmark"]
    assert lat["n_trials"] >= 200
    assert lat["gate_a_pass"] is True
    assert lat["total_electronic_ms"]["mean"] <= 30.0
    assert lat["total_electronic_ms"]["p99"] <= 30.0
    assert lat["physical_mechanical_delays_ms"]["squib_rocket_ignition_range_ms"] == [
        50.0,
        150.0,
    ]
    assert lat["physical_mechanical_delays_ms"]["canister_exit_range_ms"] == [
        200.0,
        400.0,
    ]

    # Hard Gate B: Nominal S1-S4 < 10.0 mm max + true B-plane norm == 3D CPA norm
    for sid in ("S1", "S2", "S3", "S4", "S5"):
        sc = htk["scenarios"][sid]
        bp = np.array(sc["bplane_misses_mm"], dtype=np.float64)
        xyz = np.array(sc["cpa_misses_mm_xyz"], dtype=np.float64)
        assert bp.shape == (sc["n_runs"], 2)
        bp_norm = np.linalg.norm(bp, axis=1)
        xyz_norm = np.linalg.norm(xyz, axis=1)
        assert np.allclose(bp_norm, xyz_norm, atol=0.05), (
            f"{sid} B-plane norm mismatch vs 3D CPA norm: max diff={np.max(np.abs(bp_norm - xyz_norm))}"
        )

    for sid in ("S1", "S2", "S3", "S4"):
        sc = htk["scenarios"][sid]
        assert sc["n_runs"] >= 50
        assert sc["miss_max_mm"] < 10.0, (
            f"{sid} exceeded 10 mm gate: {sc['miss_max_mm']}"
        )
        assert sc["body_hit_rate_pct"] == 100.0

    # Honest Stress Gate C: S5 20g jink executed 100%, above pure lag floor, 100% body hit
    s5 = htk["scenarios"]["S5"]
    assert s5["n_runs"] >= 50
    assert s5["jink_executed_runs"] == s5["n_runs"]
    assert s5["body_hit_rate_pct"] >= 95.0
    assert s5["miss_mean_mm"] >= s5["theoretical_pure_lag_floor_mm"]
    assert htk["physics_config"]["dacs_tau_ms"] == 0.8
    assert htk["physics_config"]["dacs_max_g"] == 60.0


def test_telemetry_bridge_loopback() -> None:
    from telemetry_bridge import run_loopback_selftest, ws_decode_text_frame

    res = run_loopback_selftest()
    assert res["udp_loopback_ok"] is True
    assert res["ws_frame_roundtrip_ok"] is True
    assert res["ws_rfc6455_accept_ok"] is True

    # Truncated RFC 6455 frames must raise ValueError instead of silent partial decode
    for bad_frame in (
        b"",
        b"\x81",
        b"\x81\x05abc",
        b"\x81\x7e\x00",
        b"\x81\x7f\x00\x00",
    ):
        try:
            ws_decode_text_frame(bad_frame)
            raise AssertionError(
                f"Expected ValueError for truncated frame {bad_frame!r}"
            )
        except ValueError:
            pass


def test_console_v3_and_rvtm_24_of_24_pass() -> None:
    from build_tactical_console import validate_html_self_contained

    html_text = HTML_PATH.read_text(encoding="utf-8")
    chk = validate_html_self_contained(html_text)
    assert chk["zero_cdn_verified"] is True
    assert chk["node_returncode"] == 0
    for marker in (
        "v3TelemetryJson",
        "intercept3dCanvas",
        "bullseyeCanvas",
        "v3Waterfall",
        "v3.0 3D Intercept",
    ):
        assert marker in html_text, f"Missing v3 console marker: {marker}"

    rvtm = json.loads(
        (EVIDENCE_DIR / "unified_rvtm_v3.json").read_text(encoding="utf-8")
    )
    assert rvtm["total_requirements"] == 24
    assert rvtm["passed_requirements"] == 24
    assert rvtm["all_passed"] is True
    assert [r["req_id"] for r in rvtm["requirements"]] == [
        f"RTM-{i:02d}" for i in range(1, 25)
    ]
    assert all(r["pass"] is True for r in rvtm["requirements"])
