"""Sprint 3A Verification Tests: Routed OpenVPX KiCad PCBs (0-DRC) & PDN/EMI."""

from __future__ import annotations

import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
FAB_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "sprint3" / "fab"
KICAD_DIR = REPO_ROOT / "hardware" / "04_pcb_electronics" / "kicad"


def test_routed_kicad_pcbs_zero_drc_and_fab_outputs() -> None:
    for pcb_name in ("rf_frontend_12layer_ro4350b.kicad_pcb", "rfsoc_3u_openvpx_carrier.kicad_pcb"):
        assert (KICAD_DIR / pcb_name).exists(), f"Missing routed PCB: {pcb_name}"

    summary_path = FAB_DIR / "kicad_drc_fab_summary.json"
    assert summary_path.exists()
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    assert data["all_drc_clean"] is True
    assert len(data["drc_and_fab"]) == 2
    for entry in data["drc_and_fab"]:
        assert entry["drc_errors"] == 0
        assert entry["unconnected_pads"] == 0
        assert entry["footprint_errors"] == 0
        assert entry["gerber_and_drill_files"] >= 22
        assert entry["cpl_components"] >= 15
        assert entry["step_bytes"] > 10000
        assert entry["svg_bytes"] > 50000
        assert entry["pass"] is True

    # Verify non-empty SMD solder mask apertures & paste stencils + real stackup job metadata
    for sub, stem in (("rf_frontend", "rf_frontend_12layer_ro4350b"), ("rfsoc_carrier", "rfsoc_3u_openvpx_carrier")):
        gbr = FAB_DIR / sub / "gerbers"
        assert (gbr / f"{stem}-F_Mask.gts").stat().st_size > 1200, f"Empty F_Mask in {sub}"
        assert (gbr / f"{stem}-F_Paste.gtp").stat().st_size > 1200, f"Empty F_Paste in {sub}"
        jb = json.loads((gbr / f"{stem}-job.gbrjob").read_text(encoding="utf-8"))
        assert jb["GeneralSpecs"]["BoardThickness"] == 2.318
        assert "ENIG" in jb["GeneralSpecs"]["Finish"]

    assert (FAB_DIR / "openvpx_pcb_layouts.png").stat().st_size > 50000
    assert (FAB_DIR / "fab_notes_ipc6012_class3.md").exists()


def test_pdn_and_mil_std_461g_emi_pass() -> None:
    rep_path = FAB_DIR / "pdn_emi_report.json"
    assert rep_path.exists()
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    assert rep["all_passed"] is True
    pdn = rep["pdn_0v85_core"]
    assert pdn["z_max_10k_100m_mohm"] <= pdn["z_target_mohm"]
    assert pdn["transient_droop_mv"] <= 25.0
    assert rep["ce102_28v_filter"]["attenuation_150khz_db"] >= 40.0
    assert rep["emi_mil_std_461g"]["min_enclosure_se_100mhz_18ghz_db"] >= 45.0
    assert (FAB_DIR / "pdn_emi_verification.png").stat().st_size > 50000
