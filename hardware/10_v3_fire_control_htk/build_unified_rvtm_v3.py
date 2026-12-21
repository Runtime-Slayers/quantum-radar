"""Build Unified 24/24 RVTM (RTM-01..24) for QEMWS v3.0.

Aggregates RTM-01..18 verbatim from Track A (``hardware/pdr_evidence/v2a_closed_loop/unified_rvtm_v2a.json``)
and computes RTM-19..24 strictly from live v3.0 evidence artifacts (ZERO hardcoded passes).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CONSOLE_V2A_DIR = REPO_ROOT / "hardware" / "09_v2a_closed_loop_console"
V3_DIR = Path(__file__).resolve().parent
for _p in (str(CONSOLE_V2A_DIR), str(V3_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from build_tactical_console import validate_html_self_contained  # noqa: E402
from telemetry_bridge import run_loopback_selftest  # noqa: E402

IN_RVTM_V2A = (
    REPO_ROOT
    / "hardware"
    / "pdr_evidence"
    / "v2a_closed_loop"
    / "unified_rvtm_v2a.json"
)
V3_EVIDENCE = REPO_ROOT / "hardware" / "pdr_evidence" / "v3_fire_control_htk"
IN_TRACKER = V3_EVIDENCE / "tracker_validation.json"
IN_HTK = V3_EVIDENCE / "htk_engagement_results.json"
IN_BENCH = V3_EVIDENCE / "latency_precision_benchmark.json"
IN_HTML = REPO_ROOT / "docs" / "qemws_tactical_console.html"
OUT_RVTM_V3 = V3_EVIDENCE / "unified_rvtm_v3.json"


def build_rvtm_v3() -> dict[str, Any]:
    base = json.loads(IN_RVTM_V2A.read_text(encoding="utf-8"))
    trk = json.loads(IN_TRACKER.read_text(encoding="utf-8"))
    htk = json.loads(IN_HTK.read_text(encoding="utf-8"))
    bench = json.loads(IN_BENCH.read_text(encoding="utf-8"))
    html_text = IN_HTML.read_text(encoding="utf-8")
    html_chk = validate_html_self_contained(html_text)
    bridge_chk = run_loopback_selftest()

    s1_t = trk["S1_Quadcopter_CV"]
    s4_t = trk["S4_StealthFighter_CT"]
    s5_t = trk["S5_HGV_SkipGlide"]
    rtm19_pass = bool(
        s1_t["dominant_model"] == "CV"
        and s4_t["dominant_model"] == "CT"
        and s5_t["dominant_model"] == "HGV"
        and s1_t["steady_state_rmse_m"] < 1.0
        and s4_t["steady_state_rmse_m"] < 1.5
        and s5_t["steady_state_rmse_m"] < 10.0
        and trk["geodetic_roundtrip_error_m"] < 1e-6
    )

    hgv_res = bench["hgv_pinn_residual"]
    pip_s5 = bench["pip_s5_example"]
    rtm20_pass = bool(
        hgv_res["max_residual_g"] < 0.05
        and pip_s5["converged"] is True
        and pip_s5["residual_m"] < 0.1
    )

    lat = bench["latency_benchmark"]
    mech = lat["physical_mechanical_delays_ms"]
    rtm21_pass = bool(
        lat["n_trials"] >= 200
        and lat["gate_a_pass"] is True
        and lat["total_electronic_ms"]["mean"] <= 30.0
        and lat["total_electronic_ms"]["p99"] <= 30.0
        and mech["squib_rocket_ignition_range_ms"] == [50.0, 150.0]
        and mech["canister_exit_range_ms"] == [200.0, 400.0]
    )

    nom_max = {
        sid: htk["scenarios"][sid]["miss_max_mm"] for sid in ("S1", "S2", "S3", "S4")
    }
    rtm22_pass = bool(all(v < 10.0 for v in nom_max.values()))

    s5_h = htk["scenarios"]["S5"]
    rtm23_pass = bool(
        s5_h["n_runs"] >= 50
        and s5_h["jink_executed_runs"] == s5_h["n_runs"]
        and s5_h["body_hit_rate_pct"] >= 95.0
        and s5_h["miss_mean_mm"] >= s5_h["theoretical_pure_lag_floor_mm"]
        and htk["physics_config"]["dacs_tau_ms"] == 0.8
        and htk["physics_config"]["seeker_subpixel_noise_px"] == 0.02
    )

    auth = bench["auth_bus_audit"]
    has_v3_tab = (
        ("v3TelemetryJson" in html_text)
        and ("v3.0 3D Intercept" in html_text)
        and ("bullseyeCanvas" in html_text)
    )
    rtm24_pass = bool(
        auth["pqc_backend"] == "live_quantumguard_cnsa2_v020"
        and "simulated" not in json.dumps(auth).lower()
        and auth["valid_packet_accepted"] is True
        and auth["replay_rejected"] is True
        and auth["tamper_rejected"] is True
        and auth["downgrade_rejected"] is True
        and auth["wrong_epoch_rejected"] is True
        and auth["mldsa87_attestation_verified"] is True
        and auth["unauthorized_launches"] == 0
        and bridge_chk["udp_loopback_ok"] is True
        and bridge_chk["ws_frame_roundtrip_ok"] is True
        and html_chk["zero_cdn_verified"] is True
        and html_chk["node_returncode"] == 0
        and has_v3_tab
    )

    new_reqs = [
        {
            "req_id": "RTM-19",
            "title": "3D Multi-Sensor IMM-UKF Localization Accuracy, Mode Discrimination & CRLB Audit",
            "threshold": "CV/CT/HGV dominant match, RMSE S1<1.0m S4<1.5m S5<10.0m, ENU<->ECEF RT<1e-6m",
            "measured": {
                "S1_rmse_m": s1_t["steady_state_rmse_m"],
                "S1_dom": s1_t["dominant_model"],
                "S4_rmse_m": s4_t["steady_state_rmse_m"],
                "S4_dom": s4_t["dominant_model"],
                "S5_rmse_m": s5_t["steady_state_rmse_m"],
                "S5_dom": s5_t["dominant_model"],
                "enu_ecef_roundtrip_m": trk["geodetic_roundtrip_error_m"],
            },
            "artifact": "hardware/pdr_evidence/v3_fire_control_htk/tracker_validation.json",
            "pass": rtm19_pass,
        },
        {
            "req_id": "RTM-20",
            "title": "HGV-PINN USSA76/Edquist Physics Residual & Exact PIP Convergence",
            "threshold": "max_residual_g < 0.05 g, PIP converged=True, residual_m < 0.1 m",
            "measured": {
                "hgv_mean_residual_g": hgv_res["mean_residual_g"],
                "hgv_max_residual_g": hgv_res["max_residual_g"],
                "pip_s5_converged": pip_s5["converged"],
                "pip_s5_residual_m": pip_s5["residual_m"],
                "pip_s5_t_intercept_s": pip_s5["t_intercept_s"],
            },
            "artifact": "hardware/pdr_evidence/v3_fire_control_htk/latency_precision_benchmark.json",
            "pass": rtm20_pass,
        },
        {
            "req_id": "RTM-21",
            "title": "Sub-30 ms Electronic Fire-Control Latency (Honest Mechanical Separation)",
            "threshold": "N>=200, mean<=30.0 ms, p99<=30.0 ms; ignition 50-150 ms & exit 200-400 ms separated",
            "measured": {
                "n_trials": lat["n_trials"],
                "rtl_v21_max_ns": lat["rtl_v21_latency_ns"]["max_frame_end_latency_ns"],
                "electronic_mean_ms": lat["total_electronic_ms"]["mean"],
                "electronic_p95_ms": lat["total_electronic_ms"]["p95"],
                "electronic_p99_ms": lat["total_electronic_ms"]["p99"],
                "electronic_max_ms": lat["total_electronic_ms"]["max"],
                "ignition_range_ms": mech["squib_rocket_ignition_range_ms"],
                "canister_exit_range_ms": mech["canister_exit_range_ms"],
            },
            "artifact": "hardware/pdr_evidence/v3_fire_control_htk/latency_precision_benchmark.json",
            "pass": rtm21_pass,
        },
        {
            "req_id": "RTM-22",
            "title": "Millimetre Terminal Hit-to-Kill Precision on Nominal Threats (S1-S4)",
            "threshold": "S1, S2, S3, S4 terminal 3D miss max < 10.0 mm across N=50 MC runs each",
            "measured": {
                sid: {
                    "mean_mm": htk["scenarios"][sid]["miss_mean_mm"],
                    "p95_mm": htk["scenarios"][sid]["miss_p95_mm"],
                    "max_mm": htk["scenarios"][sid]["miss_max_mm"],
                }
                for sid in ("S1", "S2", "S3", "S4")
            },
            "artifact": "hardware/pdr_evidence/v3_fire_control_htk/htk_engagement_results.json",
            "pass": rtm22_pass,
        },
        {
            "req_id": "RTM-23",
            "title": "S5 20g Hypersonic Jink Honest Actuator-Lag HTK Body-Hit Audit",
            "threshold": "N>=50, jink executed 100%, body_hit>=95%, miss>=pure_lag_floor, tau=0.8ms, noise=0.02px",
            "measured": {
                "miss_mean_mm": s5_h["miss_mean_mm"],
                "miss_p95_mm": s5_h["miss_p95_mm"],
                "miss_max_mm": s5_h["miss_max_mm"],
                "airframe_radius_mm": s5_h["airframe_radius_mm"],
                "body_hit_rate_pct": s5_h["body_hit_rate_pct"],
                "pure_lag_floor_mm": s5_h["theoretical_pure_lag_floor_mm"],
                "filter_plus_lag_floor_mm": s5_h[
                    "theoretical_filter_plus_lag_floor_mm"
                ],
                "jink_executed_runs": s5_h["jink_executed_runs"],
            },
            "artifact": "hardware/pdr_evidence/v3_fire_control_htk/htk_engagement_results.json",
            "pass": rtm23_pass,
        },
        {
            "req_id": "RTM-24",
            "title": "Authenticated Launch Bus, UDP/WS J3.2 Bridge & Zero-CDN v3.0 Console",
            "threshold": "HMAC valid/replay/tamper pass, UDP+WS loopback pass, zero-CDN HTML & v3 tab present",
            "measured": {
                "auth_bus_audit": auth,
                "telemetry_bridge_selftest": bridge_chk,
                "html_zero_cdn_verified": html_chk["zero_cdn_verified"],
                "html_node_returncode": html_chk["node_returncode"],
                "html_has_v3_tab": has_v3_tab,
            },
            "artifact": "docs/qemws_tactical_console.html",
            "pass": rtm24_pass,
        },
    ]

    reqs = list(base["requirements"]) + new_reqs
    passed = sum(1 for r in reqs if r["pass"])
    run_id = hashlib.sha256(
        json.dumps({"bench": bench["auth_bus_audit"], "lat": lat["total_electronic_ms"], "htk": nom_max}, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]
    rvtm = {
        "system": "QEMWS v3.1 — Live QuantumGuard CNSA 2.0 Fire-Control & Millimetre HTK Engine",
        "run_id": run_id,
        "base_release": "v1.0 PDR (11/11) + v2.0 Mode 4 + v2.1 Track B (15/15) + v2.2 Track A (18/18) + v3.1 Live QuantumGuard",
        "total_requirements": len(reqs),
        "passed_requirements": passed,
        "all_passed": passed == len(reqs),
        "requirements": reqs,
    }
    OUT_RVTM_V3.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = OUT_RVTM_V3.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(rvtm, indent=2), encoding="utf-8")
    tmp_path.replace(OUT_RVTM_V3)
    return rvtm


def main() -> int:
    rvtm = build_rvtm_v3()
    print(
        f"Wrote {OUT_RVTM_V3.relative_to(REPO_ROOT)}: {rvtm['passed_requirements']}/{rvtm['total_requirements']} PASS"
    )
    return 0 if rvtm["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
