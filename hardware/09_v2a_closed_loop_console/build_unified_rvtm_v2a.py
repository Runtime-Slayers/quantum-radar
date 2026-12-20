"""Build Unified 18/18 RVTM (RTM-01..18) for QEMWS v2.2 (Track A).

Aggregates RTM-01..15 verbatim from ``hardware/pdr_evidence/v2b_mode4_cdr/unified_rvtm_v2.json``
and computes RTM-16, RTM-17, and RTM-18 directly from generated WP 6A/6B artifacts.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CONSOLE_DIR = Path(__file__).resolve().parent
if str(CONSOLE_DIR) not in sys.path:
    sys.path.insert(0, str(CONSOLE_DIR))

from build_tactical_console import validate_html_self_contained

IN_RVTM_V2B = REPO_ROOT / "hardware" / "pdr_evidence" / "v2b_mode4_cdr" / "unified_rvtm_v2.json"
IN_SUMMARY = REPO_ROOT / "hardware" / "pdr_evidence" / "v2a_closed_loop" / "closed_loop_summary.json"
IN_TELEMETRY = REPO_ROOT / "hardware" / "pdr_evidence" / "v2a_closed_loop" / "engagement_telemetry.json"
IN_HTML = REPO_ROOT / "docs" / "qemws_tactical_console.html"
OUT_RVTM_V2A = REPO_ROOT / "hardware" / "pdr_evidence" / "v2a_closed_loop" / "unified_rvtm_v2a.json"


def build_rvtm_v2a() -> dict[str, Any]:
    base = json.loads(IN_RVTM_V2B.read_text(encoding="utf-8"))
    summary = json.loads(IN_SUMMARY.read_text(encoding="utf-8"))
    telemetry = json.loads(IN_TELEMETRY.read_text(encoding="utf-8"))
    html_text = IN_HTML.read_text(encoding="utf-8")
    html_chk = validate_html_self_contained(html_text)

    s1 = summary["scenarios"]["Stealth_Cloud_Ingress_DRFM"]
    s2 = summary["scenarios"]["NonStealth_ClearAir_Duel"]
    s3 = summary["scenarios"]["Heavy_Cloud_AllWeather_Fallback"]
    n_steps_min = min(sc["n_steps"] for sc in telemetry["scenarios"])

    rtm16_pass = bool(
        s1["first_mode2_step"] is not None
        and s1["first_mode13_step"] is not None
        and s1["first_mode4_id_step"] is not None
        and s1["first_mode2_step"] < s1["first_mode13_step"] < s1["first_mode4_id_step"]
        and s1["final_imm_ekf_rmse_m"] < 10.0
        and (s1["drfm_reject_rate_pct"] or 0.0) >= 95.0
        and (s1["clear_le15_accuracy_pct"] or 0.0) >= 85.0
        and s1["mode4_mean_latency_ms"] < 15.0
        and (s1["mean_classified_band1_ratio"] or 0.0) > (s2["mean_classified_band1_ratio"] or 1.0)
        and n_steps_min >= 40
    )
    rtm17_pass = bool(
        s1["cloud_abstain_rate_pct"] >= 95.0
        and s1["false_ids_in_cloud"] == 0
        and s3["cloud_abstain_rate_pct"] >= 95.0
        and s3["false_ids_in_cloud"] == 0
        and s3["final_imm_ekf_rmse_m"] < 10.0
        and (s3["drfm_reject_rate_pct"] or 0.0) >= 95.0
    )
    rtm18_pass = bool(
        IN_HTML.exists()
        and html_chk["zero_cdn_verified"]
        and html_chk["telemetry_scenarios"] == 3
        and html_chk["node_syntax_checked"]
        and html_chk["node_returncode"] == 0
    )

    new_reqs = [
        {
            "req_id": "RTM-16",
            "title": "Closed-Loop Mode 1-4 Handoff, DRFM Spoof Rejection & RAM-vs-Metal Separation",
            "threshold": "M2<M1/3<M4 handoff, RMSE<10 m, DRFM rej>=95%, S1 <=15km ID>=85%, lat<15 ms, B1_RAM>B1_metal, steps>=40",
            "measured": {
                "min_steps_per_scenario": n_steps_min,
                "s1_handoff_steps": [s1["first_mode2_step"], s1["first_mode13_step"], s1["first_mode4_id_step"]],
                "s1_imm_ekf_rmse_m": s1["final_imm_ekf_rmse_m"],
                "s1_drfm_reject_rate_pct": s1["drfm_reject_rate_pct"],
                "s1_clear_le15_accuracy_pct": s1["clear_le15_accuracy_pct"],
                "s1_mode4_mean_latency_ms": s1["mode4_mean_latency_ms"],
                "s1_band1_ratio_ram": s1["mean_classified_band1_ratio"],
                "s2_band1_ratio_metal": s2["mean_classified_band1_ratio"],
            },
            "artifact": "hardware/pdr_evidence/v2a_closed_loop/closed_loop_summary.json",
            "pass": rtm16_pass,
        },
        {
            "req_id": "RTM-17",
            "title": "Honest All-Weather Cloud Abstention Fallback (Modes 1-3 Continuity)",
            "threshold": "S1 & S3 cloud_abstain>=95%, false_ids_in_cloud==0, S3 RMSE<10 m, S3 DRFM rej>=95%",
            "measured": {
                "s1_cloud_abstain_pct": s1["cloud_abstain_rate_pct"],
                "s1_false_ids_in_cloud": s1["false_ids_in_cloud"],
                "s3_cloud_abstain_pct": s3["cloud_abstain_rate_pct"],
                "s3_false_ids_in_cloud": s3["false_ids_in_cloud"],
                "s3_imm_ekf_rmse_m": s3["final_imm_ekf_rmse_m"],
                "s3_drfm_reject_rate_pct": s3["drfm_reject_rate_pct"],
            },
            "artifact": "hardware/pdr_evidence/v2a_closed_loop/closed_loop_summary.json",
            "pass": rtm17_pass,
        },
        {
            "req_id": "RTM-18",
            "title": "Self-Contained Zero-CDN Tactical Replay Console Integrity",
            "threshold": "HTML exists, zero external http/https refs, embedded JSON parses (3 scenarios), node --check exit 0",
            "measured": {
                "html_path": "docs/qemws_tactical_console.html",
                "html_size_kb": round(IN_HTML.stat().st_size / 1024.0, 1),
                "zero_cdn_verified": html_chk["zero_cdn_verified"],
                "telemetry_scenarios": html_chk["telemetry_scenarios"],
                "node_syntax_checked": html_chk["node_syntax_checked"],
                "node_returncode": html_chk["node_returncode"],
            },
            "artifact": "docs/qemws_tactical_console.html",
            "pass": rtm18_pass,
        },
    ]

    reqs = list(base["requirements"]) + new_reqs
    passed = sum(1 for r in reqs if r["pass"])
    rvtm = {
        "system": "QEMWS v2.2 (Track A) — Modes 1-4 Closed-Loop Simulator & Tactical Console",
        "base_release": "v1.0 PDR 51af952 (11/11) + v2.0 Mode 4 4805ce2 + v2.1 Track B 33b7b1e (15/15)",
        "total_requirements": len(reqs),
        "passed_requirements": passed,
        "all_passed": passed == len(reqs),
        "requirements": reqs,
    }
    OUT_RVTM_V2A.parent.mkdir(parents=True, exist_ok=True)
    OUT_RVTM_V2A.write_text(json.dumps(rvtm, indent=2), encoding="utf-8")
    return rvtm


def main() -> int:
    rvtm = build_rvtm_v2a()
    print(f"[6C] Wrote {OUT_RVTM_V2A.relative_to(REPO_ROOT)}: {rvtm['passed_requirements']}/{rvtm['total_requirements']} PASS")
    return 0 if rvtm["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
