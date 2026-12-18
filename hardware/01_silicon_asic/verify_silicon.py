"""Stage S1 Deterministic Verifier: Verilator, Yosys, Icarus Verilog, OpenLane2 & ngspice-47."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List


STAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = STAGE_DIR.parent.parent

OSS_CAD_BIN = Path.home() / ".apio" / "packages" / "oss-cad-suite" / "bin"
OSS_VERILATOR_ROOT = Path.home() / ".apio" / "packages" / "oss-cad-suite" / "share" / "verilator"
SCOOP_SHIMS = Path.home() / "scoop" / "shims"


def _find_bin(candidates: List[str]) -> str:
    extra = os.pathsep.join(str(p) for p in (OSS_CAD_BIN, SCOOP_SHIMS) if p.exists())
    path_env = f"{os.environ.get('PATH', '')}{os.pathsep}{extra}"
    for cand in candidates:
        hit = shutil.which(cand, path=path_env)
        if hit:
            return hit
    raise FileNotFoundError(f"Required EDA tool not found among {candidates}")


def _parse_spice_scalar(stdout: str, name: str) -> float:
    pattern = rf"^\s*{re.escape(name)}\s*=\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)"
    matches = re.findall(pattern, stdout, flags=re.MULTILINE)
    if not matches:
        raise ValueError(f"SPICE scalar '{name}' not found in ngspice output:\n{stdout[-800:]}")
    return float(matches[-1])


def run_verilator_lint() -> Dict[str, Any]:
    verilator = _find_bin(["verilator_bin.exe", "verilator_bin", "verilator"])
    env = os.environ.copy()
    if OSS_VERILATOR_ROOT.exists() and "VERILATOR_ROOT" not in env:
        env["VERILATOR_ROOT"] = str(OSS_VERILATOR_ROOT)

    cmd = [
        verilator,
        "--lint-only",
        "-Wall",
        "--top-module",
        "qtnsd_correlator",
        str(STAGE_DIR / "rtl" / "qtnsd_pkg.sv"),
        str(STAGE_DIR / "rtl" / "qtnsd_correlator.sv"),
    ]
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Verilator lint failed:\n{proc.stdout}\n{proc.stderr}")
    return {"tool": verilator, "returncode": proc.returncode}


def run_yosys_synth() -> Dict[str, Any]:
    yosys = _find_bin(["yosys.exe", "yosys"])
    script = (
        f"read_verilog -sv {STAGE_DIR.as_posix()}/rtl/qtnsd_pkg.sv "
        f"{STAGE_DIR.as_posix()}/rtl/qtnsd_correlator.sv; "
        "synth -top qtnsd_correlator; stat"
    )
    proc = subprocess.run([yosys, "-p", script], cwd=str(REPO_ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Yosys synth failed:\n{proc.stdout}\n{proc.stderr}")
    cells_matches = re.findall(r"(\d+)\s+cells", proc.stdout)
    cell_count = max((int(c) for c in cells_matches), default=0)
    if cell_count <= 0:
        raise RuntimeError(f"Unexpected Yosys cell count ({cell_count}) in:\n{proc.stdout[-800:]}")
    return {"tool": yosys, "cells": cell_count}


def run_iverilog_tb() -> Dict[str, Any]:
    iverilog = _find_bin(["iverilog.exe", "iverilog"])
    vvp = _find_bin(["vvp.exe", "vvp"])
    with tempfile.TemporaryDirectory() as tmp:
        vvp_file = Path(tmp) / "tb_qtnsd.vvp"
        comp = subprocess.run(
            [
                iverilog,
                "-g2012",
                "-o",
                str(vvp_file),
                str(STAGE_DIR / "rtl" / "qtnsd_pkg.sv"),
                str(STAGE_DIR / "rtl" / "qtnsd_correlator.sv"),
                str(STAGE_DIR / "sim" / "tb_qtnsd_correlator.sv"),
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        if comp.returncode != 0:
            raise RuntimeError(f"iverilog compile failed:\n{comp.stdout}\n{comp.stderr}")
        sim = subprocess.run([vvp, str(vvp_file)], cwd=str(REPO_ROOT), capture_output=True, text=True)
        if sim.returncode != 0 or "PASS tb_qtnsd_correlator" not in sim.stdout:
            raise RuntimeError(f"vvp simulation failed:\n{sim.stdout}\n{sim.stderr}")
    return {"tool": iverilog, "output": sim.stdout.strip()}


def run_ngspice_suite() -> Dict[str, Any]:
    ngspice = _find_bin(["ngspice_con.exe", "ngspice_con", "ngspice.exe", "ngspice"])

    # 1. X-band LNA
    p_lna = subprocess.run([ngspice, "-b", str(STAGE_DIR / "spice" / "xband_lna.cir")], capture_output=True, text=True)
    if p_lna.returncode != 0:
        raise RuntimeError(f"ngspice LNA failed:\n{p_lna.stdout}\n{p_lna.stderr}")
    s21_10g = _parse_spice_scalar(p_lna.stdout, "s21_10g")
    s11_10g = _parse_spice_scalar(p_lna.stdout, "s11_10g")
    nf_10g = _parse_spice_scalar(p_lna.stdout, "nf_10g")
    iip3_dbm = _parse_spice_scalar(p_lna.stdout, "iip3_dbm")
    # Derive OIP3 from matched-port gain because ngspice FFT amplitude scaling varies by version.
    oip3_dbm = iip3_dbm + s21_10g
    assert s21_10g >= 20.0, f"LNA S21 too low: {s21_10g} dB"
    assert s11_10g <= -10.0, f"LNA S11 too high: {s11_10g} dB"
    assert 0.3 <= nf_10g <= 1.8, f"LNA NF out of spec: {nf_10g} dB"
    assert iip3_dbm >= -25.0, f"LNA IIP3 too low: {iip3_dbm} dBm"
    assert oip3_dbm >= 0.0, f"LNA OIP3 too low: {oip3_dbm} dBm"

    # 2. Gilbert IQ Mixer
    p_mix = subprocess.run([ngspice, "-b", str(STAGE_DIR / "spice" / "iq_mixer.cir")], capture_output=True, text=True)
    if p_mix.returncode != 0:
        raise RuntimeError(f"ngspice Mixer failed:\n{p_mix.stdout}\n{p_mix.stderr}")
    conv_gain_db = _parse_spice_scalar(p_mix.stdout, "conv_gain_db")
    lo_rf_rej_db = _parse_spice_scalar(p_mix.stdout, "lo_rf_rej_db")
    assert conv_gain_db > 5.0, f"Mixer conversion gain too low: {conv_gain_db} dB"
    assert lo_rf_rej_db > 25.0, f"Mixer RF/LO isolation too low: {lo_rf_rej_db} dB"

    # 3. Varactor Bias Driver
    p_var = subprocess.run([ngspice, "-b", str(STAGE_DIR / "spice" / "varactor_bias_driver.cir")], capture_output=True, text=True)
    if p_var.returncode != 0:
        raise RuntimeError(f"ngspice Varactor failed:\n{p_var.stdout}\n{p_var.stderr}")
    v_min = _parse_spice_scalar(p_var.stdout, "v_min")
    v_max = _parse_spice_scalar(p_var.stdout, "v_max")
    v_settled = _parse_spice_scalar(p_var.stdout, "v_settled")
    rf_choke_iso_db = _parse_spice_scalar(p_var.stdout, "rf_choke_iso_db")
    assert 0.9 <= v_min <= 1.1, f"Varactor v_min out of range: {v_min}"
    assert 19.5 <= v_max <= 20.5, f"Varactor v_max out of range: {v_max}"
    assert 18.8 <= v_settled <= 19.2, f"Varactor v_settled out of range: {v_settled}"
    assert rf_choke_iso_db >= 25.0, f"Varactor RF choke isolation too low: {rf_choke_iso_db} dB"

    return {
        "tool": ngspice,
        "lna": {
            "s21_db": s21_10g,
            "s11_db": s11_10g,
            "nf_db": nf_10g,
            "iip3_dbm": iip3_dbm,
            "oip3_dbm": oip3_dbm,
        },
        "iq_mixer": {"conv_gain_db": conv_gain_db, "lo_rf_rej_db": lo_rf_rej_db},
        "varactor_bias_driver": {
            "v_min": v_min,
            "v_max": v_max,
            "v_settled": v_settled,
            "rf_choke_iso_10ghz_db": rf_choke_iso_db,
        },
    }


def verify_openlane_config() -> Dict[str, Any]:
    cfg_path = STAGE_DIR / "openlane2" / "config.json"
    sdc_path = STAGE_DIR / "constraints" / "qtnsd_correlator.sdc"
    assert cfg_path.exists() and sdc_path.exists()
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    assert cfg["DESIGN_NAME"] == "qtnsd_correlator"
    assert "pdk::sky130A" in cfg and "pdk::gf180mcuD" in cfg
    assert float(cfg["CLOCK_PERIOD"]) == 10.0
    return {"design_name": cfg["DESIGN_NAME"], "clock_period_ns": cfg["CLOCK_PERIOD"]}


def verify_all() -> Dict[str, Any]:
    results = {
        "stage": "S1_SILICON_ASIC_MMIC",
        "verilator": run_verilator_lint(),
        "yosys": run_yosys_synth(),
        "iverilog": run_iverilog_tb(),
        "openlane2": verify_openlane_config(),
        "ngspice": run_ngspice_suite(),
    }
    out_path = STAGE_DIR / "silicon_metrics.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    summary = verify_all()
    print(json.dumps(summary, indent=2))
