#!/usr/bin/env python3
"""
QEMWS Sprint 2B Deterministic XCZU49DR RFSoC Closure Verification Suite
======================================================================
Verifies Sprint 2B RTL integration, AXI4-Stream backpressure parity, IBIT loopback,
XCZU49DR (<70% utilization ceiling), and zero-WNS timing closure @ 250 MHz.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
HW_DIR = SCRIPT_DIR.parent
REPO_ROOT = HW_DIR.parent
RTL_PDR_DIR = HW_DIR / "pdr_evidence" / "sprint2" / "rtl"


def test_sprint2b_artifacts_and_sdc_present() -> None:
    required = [
        SCRIPT_DIR / "rtl" / "axi_stream_cdc_fifo.sv",
        SCRIPT_DIR / "rtl" / "rfdc_bit_loopback_if.sv",
        SCRIPT_DIR / "rtl" / "rfsoc_top_wrapper.sv",
        SCRIPT_DIR / "constraints" / "qemws_xczu49dr_250mhz.sdc",
        SCRIPT_DIR / "sim" / "tb_rfsoc_top.sv",
        SCRIPT_DIR / "rfsoc_xczu49dr_closure.py",
        RTL_PDR_DIR / "rfsoc_xczu49dr_closure.json",
        RTL_PDR_DIR / "rfsoc_top_stress.vcd",
        RTL_PDR_DIR / "rfsoc_top_waveforms.png",
        RTL_PDR_DIR / "rfsoc_top_wrapper_n16.json.gz",
    ]
    for p in required:
        assert p.exists() and p.stat().st_size > 100, f"Missing/empty Sprint 2B artifact: {p}"


def test_xczu49dr_headroom_timing_and_backpressure_parity() -> None:
    rep = json.loads((RTL_PDR_DIR / "rfsoc_xczu49dr_closure.json").read_text(encoding="utf-8"))
    assert all(rep["gates"].values()), f"RFSoC gates failed: {rep['gates']}"

    util = rep["xczu49dr_256ch_utilization"]
    for k in ("lut_pct", "ff_pct", "dsp48e2_pct", "bram36_pct", "uram_pct"):
        assert 0.0 <= float(util[k]) < 70.0, f"XCZU49DR {k}={util[k]}% exceeds 70% DRDO PDR ceiling"

    for mod in rep["modules_sta"]:
        assert mod["comb_loop_free"] is True, f"Combinational loop in {mod['top']}"
        assert mod["timing"]["timing_met"] is True, f"Timing failure in {mod['top']}"
        assert float(mod["timing"]["wns_ns"]) >= 0.0
        assert int(mod["timing"]["max_ff_to_ff_logic_levels"]) <= 16

    sim = rep["tb_rfsoc_top_parity"]
    assert int(sim["live_frames_verified"]) == 8
    assert int(sim["ibit_frames_verified"]) == 2
    assert int(sim["ekf_packets_emitted"]) == 8
    assert int(sim["bit_exact_mismatches"]) == 0
    assert sim["csr_status_ibit"] == "00000003"


def test_verilator_lint_if_available() -> None:
    if shutil.which("verilator") is None:
        return
    sv_chain = [
        HW_DIR / "01_silicon_asic" / "rtl" / "qtnsd_pkg.sv",
        HW_DIR / "01_silicon_asic" / "rtl" / "qtnsd_correlator.sv",
        SCRIPT_DIR / "rtl" / "axi_stream_cdc_fifo.sv",
        SCRIPT_DIR / "rtl" / "rfdc_bit_loopback_if.sv",
        SCRIPT_DIR / "rtl" / "polyphase_channelizer.sv",
        SCRIPT_DIR / "rtl" / "beamformer_256ch.sv",
        SCRIPT_DIR / "rtl" / "cfar_detector.sv",
        SCRIPT_DIR / "rtl" / "ekf_tracker_if.sv",
        SCRIPT_DIR / "rtl" / "rfsoc_top_wrapper.sv",
    ]
    res = subprocess.run(
        ["verilator", "--lint-only", "-Wall", "--top-module", "rfsoc_top_wrapper"] + [str(p) for p in sv_chain],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"Verilator lint failed:\n{res.stdout}\n{res.stderr}"
