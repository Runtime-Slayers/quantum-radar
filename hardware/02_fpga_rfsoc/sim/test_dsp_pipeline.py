"""Deterministic Stage S2 RFSoC DSP Verification Suite (Verilator + Yosys + Icarus + Golden Python)."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List


SIM_DIR = Path(__file__).resolve().parent
STAGE_DIR = SIM_DIR.parent
REPO_ROOT = STAGE_DIR.parent.parent

OSS_CAD_BIN = Path.home() / ".apio" / "packages" / "oss-cad-suite" / "bin"
OSS_VERILATOR_ROOT = Path.home() / ".apio" / "packages" / "oss-cad-suite" / "share" / "verilator"

_SPEC = importlib.util.spec_from_file_location("s2_golden_dsp", SIM_DIR / "golden_dsp.py")
assert _SPEC is not None and _SPEC.loader is not None
golden = importlib.util.module_from_spec(_SPEC)
sys.modules["s2_golden_dsp"] = golden
_SPEC.loader.exec_module(golden)


def _find_bin(candidates: List[str]) -> str:
    extra = str(OSS_CAD_BIN) if OSS_CAD_BIN.exists() else ""
    path_env = f"{os.environ.get('PATH', '')}{os.pathsep}{extra}"
    for cand in candidates:
        hit = shutil.which(cand, path=path_env)
        if hit:
            return hit
    raise FileNotFoundError(f"Tool not found: {candidates}")


def test_s2_verilator_lint_all_rtl():
    verilator = _find_bin(["verilator_bin.exe", "verilator_bin", "verilator"])
    env = os.environ.copy()
    if OSS_VERILATOR_ROOT.exists() and "VERILATOR_ROOT" not in env:
        env["VERILATOR_ROOT"] = str(OSS_VERILATOR_ROOT)

    rtl_files = [
        ("beamformer_256ch", STAGE_DIR / "rtl" / "beamformer_256ch.sv"),
        ("polyphase_channelizer", STAGE_DIR / "rtl" / "polyphase_channelizer.sv"),
        ("cfar_detector", STAGE_DIR / "rtl" / "cfar_detector.sv"),
        ("ekf_tracker_if", STAGE_DIR / "rtl" / "ekf_tracker_if.sv"),
    ]
    for top, sv in rtl_files:
        proc = subprocess.run(
            [verilator, "--lint-only", "-Wall", "--top-module", top, str(sv)],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, f"Verilator lint failed on {top}:\n{proc.stdout}\n{proc.stderr}"


def test_s2_bit_exact_rtl_vs_python_golden():
    iverilog = _find_bin(["iverilog.exe", "iverilog"])
    vvp = _find_bin(["vvp.exe", "vvp"])
    with tempfile.TemporaryDirectory() as tmp:
        vvp_path = Path(tmp) / "tb_dsp.vvp"
        comp = subprocess.run(
            [
                iverilog,
                "-g2012",
                "-o",
                str(vvp_path),
                str(STAGE_DIR / "rtl" / "beamformer_256ch.sv"),
                str(STAGE_DIR / "rtl" / "polyphase_channelizer.sv"),
                str(STAGE_DIR / "rtl" / "cfar_detector.sv"),
                str(STAGE_DIR / "rtl" / "ekf_tracker_if.sv"),
                str(SIM_DIR / "tb_dsp_pipeline.sv"),
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        assert comp.returncode == 0, f"iverilog failed:\n{comp.stdout}\n{comp.stderr}"
        sim = subprocess.run([vvp, str(vvp_path)], cwd=str(REPO_ROOT), capture_output=True, text=True)
        assert sim.returncode == 0
        assert "PASS_TB_DSP" in sim.stdout

    # 1. Verify beamformer bit-exactness
    m_bf = re.search(r"BF_OUT:(-?\d+),(-?\d+)", sim.stdout)
    assert m_bf is not None
    rtl_bf = (int(m_bf.group(1)), int(m_bf.group(2)))
    gold_bf = golden.golden_beamform([10 + k for k in range(16)], [2] * 16, [3] * 16, [1] * 16)
    assert rtl_bf == gold_bf

    # 2. Verify polyphase channelizer bit-exactness (2 frames of 4 samples)
    pc_lines = re.findall(r"PC_OUT:(-?\d+),(-?\d+),(-?\d+),(-?\d+)", sim.stdout)
    assert len(pc_lines) == 2
    gold_pc = golden.golden_polyphase_4ch([(100, 50)] * 8)
    for idx, line in enumerate(pc_lines):
        rtl_c0 = (int(line[0]), int(line[1]))
        rtl_c1 = (int(line[2]), int(line[3]))
        assert rtl_c0 == gold_pc[idx][0]
        assert rtl_c1 == gold_pc[idx][1]

    # 3. Verify CA-CFAR bit-exactness (including target spike detection at bin 6)
    cfar_lines = re.findall(r"(?<!OS)CFAR_OUT:(\d+),(\d+),([01])", sim.stdout)
    powers = [1000 if i == 6 else 100 for i in range(15)]
    gold_cfar = golden.golden_ca_cfar(powers, alpha_q4=48, n_guard=2, n_train=4)
    assert len(cfar_lines) == len(gold_cfar)
    for (rcut, rnsum, rdet), (gcut, gnsum, gdet) in zip(cfar_lines, gold_cfar, strict=True):
        assert int(rcut) == gcut
        assert int(rnsum) == gnsum
        assert bool(int(rdet)) is gdet
    assert any(det for _, _, det in gold_cfar)

    # 4. Verify OS-CFAR bit-exactness under interfering target masking (bin 2=5000, bin 6=1000)
    os_lines = re.findall(r"OSCFAR_OUT:(\d+),(\d+),([01])", sim.stdout)
    powers_masked = [5000 if i == 2 else (1000 if i == 6 else 100) for i in range(15)]
    gold_os = golden.golden_os_cfar(powers_masked, alpha_q4=48, os_rank=5, n_guard=2, n_train=4)
    assert len(os_lines) == len(gold_os)
    for (rcut, rnsum, rdet), (gcut, gnsum, gdet) in zip(os_lines, gold_os, strict=True):
        assert int(rcut) == gcut
        assert int(rnsum) == gnsum
        assert bool(int(rdet)) is gdet
    # CA-CFAR would mask bin 6 here (sum=5700, 3*5700/8=2137 > 1000), whereas OS-CFAR detects it!
    gold_ca_masked = golden.golden_ca_cfar(powers_masked, alpha_q4=48, n_guard=2, n_train=4)
    assert gold_ca_masked[0][2] is False
    assert gold_os[0][2] is True


def test_s2_latency_budget_separation_and_totals():
    budget = json.loads((STAGE_DIR / "latency_budget.json").read_text(encoding="utf-8"))
    fpga = budget["fpga_fabric_deterministic_latency"]
    sys_ms = budget["system_end_to_end_latency_breakdown_ms"]

    # Deterministic FPGA cycles @ 250 MHz (4 ns/cycle)
    calc_us = (
        fpga["rf_adc_cdc_fifo_ns"]
        + fpga["beamformer_256ch_ns"]
        + fpga["polyphase_channelizer_ns"]
        + fpga["qtnsd_correlator_4096pt_us"] * 1000.0
        + fpga["cfar_detector_window_ns"]
        + fpga["ekf_tracker_if_ns"]
    ) / 1000.0
    assert fpga["total_fpga_pipeline_us"] == calc_us
    assert fpga["total_fpga_pipeline_ms"] < 0.1  # Sub-100 us PL fabric latency

    # System end-to-end breakdown clearly distinguishes FPGA vs photonic bus transport
    total = (
        sys_ms["beam_steering_slew_ms"]
        + sys_ms["two_way_rf_propagation_50km_ms"]
        + sys_ms["optical_nv_readout_and_adc_ms"]
        + sys_ms["fpga_rfsoc_dsp_and_qtnsd_ms"]
        + sys_ms["ekf_multi_target_track_association_ms"]
        + sys_ms["bell_iff_verification_ms"]
        + sys_ms["photonic_fire_control_bus_transport_ms"]
    )
    assert abs(total - sys_ms["total_modeled_fire_control_lock_ms"]) < 1e-6
    assert sys_ms["total_modeled_fire_control_lock_ms"] < sys_ms["operational_threshold_ms"]
