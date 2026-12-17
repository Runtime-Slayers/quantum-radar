"""QEMWS Hardware Engineering Swarm Orchestrator & Toolchain Verifier.

Provides:
- Cross-platform environment inspection (--check-env) for open-source EDA,
  HDL, SPICE, EM, Quantum, and B-Rep CAD toolchains on Windows & Linux.
- Fable 4-Gate + Reflexion checkpointing in .qemws_swarm_state/swarm_checkpoint.json.
- Stage-by-stage deterministic verifier execution (--verify-stage S0..S7|ALL).
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


REPO_ROOT = Path(__file__).resolve().parent
STATE_DIR = REPO_ROOT / ".qemws_swarm_state"
CHECKPOINT_PATH = STATE_DIR / "swarm_checkpoint.json"

OSS_CAD_BIN = Path.home() / ".apio" / "packages" / "oss-cad-suite" / "bin"
SCOOP_SHIMS = Path.home() / "scoop" / "shims"


def find_executable(candidates: List[str]) -> Optional[str]:
    """Locate an executable on PATH or known local Windows/Linux tool directories."""
    search_dirs = [
        str(OSS_CAD_BIN),
        str(SCOOP_SHIMS),
        r"C:\Program Files\KiCad\9.0\bin",
        r"C:\Program Files\KiCad\8.0\bin",
        "/usr/local/bin",
        "/usr/bin",
    ]
    extra_path = os.pathsep.join(d for d in search_dirs if Path(d).exists())
    combined_path = f"{os.environ.get('PATH', '')}{os.pathsep}{extra_path}"

    for name in candidates:
        found = shutil.which(name, path=combined_path)
        if found:
            return found
    return None


def check_python_package(module_name: str) -> Dict[str, Any]:
    """Check if a Python module is importable and extract its version."""
    try:
        mod = importlib.import_module(module_name)
        ver = getattr(mod, "__version__", "installed")
        return {"installed": True, "version": str(ver)}
    except Exception as exc:
        return {"installed": False, "error": str(exc)}


def collect_environment_report() -> Dict[str, Any]:
    """Audit all CLI tools and Python libraries required for Stages S0-S7."""
    cli_tools = {
        "verilator": find_executable(["verilator_bin.exe", "verilator_bin", "verilator"]),
        "yosys": find_executable(["yosys.exe", "yosys"]),
        "iverilog": find_executable(["iverilog.exe", "iverilog"]),
        "vvp": find_executable(["vvp.exe", "vvp"]),
        "ngspice": find_executable(["ngspice_con.exe", "ngspice_con", "ngspice.exe", "ngspice"]),
        "kicad_cli": find_executable(["kicad-cli.exe", "kicad-cli"]),
        "gmsh_cli": find_executable(["gmsh.exe", "gmsh"]),
        "calculix": find_executable(["ccx.exe", "ccx"]),
        "git": find_executable(["git.exe", "git"]),
    }

    py_packages = {
        "numpy": check_python_package("numpy"),
        "scipy": check_python_package("scipy"),
        "pytest": check_python_package("pytest"),
        "yaml": check_python_package("yaml"),
        "networkx": check_python_package("networkx"),
        "cirq": check_python_package("cirq"),
        "qiskit": check_python_package("qiskit"),
        "qutip": check_python_package("qutip"),
        "skrf": check_python_package("skrf"),
        "skidl": check_python_package("skidl"),
        "cocotb": check_python_package("cocotb"),
        "build123d": check_python_package("build123d"),
        "trimesh": check_python_package("trimesh"),
        "gmsh": check_python_package("gmsh"),
        "pyvista": check_python_package("pyvista"),
        "numba": check_python_package("numba"),
        "openai": check_python_package("openai"),
    }

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "python_executable": sys.executable,
        "python_version": sys.version.split()[0],
        "platform": sys.platform,
        "cli_tools": cli_tools,
        "python_packages": py_packages,
    }


def load_checkpoint() -> Dict[str, Any]:
    """Load swarm checkpoint state or initialize default schema."""
    if CHECKPOINT_PATH.exists():
        return json.loads(CHECKPOINT_PATH.read_text(encoding="utf-8"))
    return {
        "project": "QEMWS-Hardware-Architecture",
        "repo": "Runtime-Slayers/quantum-radar",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "stages": {},
        "reflections": [],
    }


def save_checkpoint(data: Dict[str, Any]) -> None:
    """Persist swarm checkpoint atomically."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    data["updated_utc"] = datetime.now(timezone.utc).isoformat()
    CHECKPOINT_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def record_stage_checkpoint(
    stage_id: str,
    status: str,
    mcts_choice: Optional[str],
    reflection: str,
    verifier_cmd: str,
    verifier_exit_code: int,
) -> None:
    """Update checkpoint JSON after Gate 4 completion."""
    ckpt = load_checkpoint()
    ckpt["stages"][stage_id] = {
        "status": status,
        "mcts_choice": mcts_choice,
        "verifier_cmd": verifier_cmd,
        "verifier_exit_code": verifier_exit_code,
        "completed_utc": datetime.now(timezone.utc).isoformat(),
    }
    if reflection:
        ckpt["reflections"].append(f"[{stage_id}] {reflection}")
    save_checkpoint(ckpt)


STAGE_VERIFIERS: Dict[str, List[str]] = {
    "S0": [sys.executable, "-m", "pytest", "-q", "hardware/00_physics_budget/test_link_budget.py"],
    "S1": [sys.executable, "hardware/01_silicon_asic/verify_silicon.py"],
    "S2": [sys.executable, "-m", "pytest", "-q", "hardware/02_fpga_rfsoc/sim/test_dsp_pipeline.py"],
    "S3": [sys.executable, "-m", "pytest", "-q", "hardware/03_metamaterial_em/test_em_specs.py"],
    "S4": [sys.executable, "-m", "pytest", "-q", "hardware/04_pcb_electronics/test_power_bom.py"],
    "S5": [sys.executable, "-m", "pytest", "-q", "hardware/05_internal_cad_thermal/test_cad_thermal.py"],
    "S6": [sys.executable, "hardware/06_platform_integration/validate_platform_icds.py"],
    "S7": [sys.executable, "hardware/07_system_verification/run_full_hardware_audit.py"],
}


def run_stage_verifier(stage: str) -> int:
    """Execute deterministic verifier for a stage."""
    cmd = STAGE_VERIFIERS[stage]
    print(f"[VERIFY {stage}] Running: {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT))
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="QEMWS Swarm Orchestrator & Env Checker")
    parser.add_argument("--check-env", action="store_true", help="Audit CLI and Python toolchains")
    parser.add_argument("--status", action="store_true", help="Show checkpoint status")
    parser.add_argument("--verify-stage", type=str, help="Run verifier for S0..S7 or ALL")
    args = parser.parse_args()

    if args.check_env or (not args.status and not args.verify_stage):
        report = collect_environment_report()
        print(json.dumps(report, indent=2))
        missing_py = [k for k, v in report["python_packages"].items() if not v["installed"]]
        missing_cli = [k for k, v in report["cli_tools"].items() if not v]
        print(f"\nSummary: Python missing={missing_py}, CLI optional/missing={missing_cli}")
        if missing_py:
            return 1

    if args.status:
        print(json.dumps(load_checkpoint(), indent=2))

    if args.verify_stage:
        targets = list(STAGE_VERIFIERS.keys()) if args.verify_stage.upper() == "ALL" else [args.verify_stage.upper()]
        for st in targets:
            if st not in STAGE_VERIFIERS:
                print(f"Unknown stage: {st}")
                return 2
            rc = run_stage_verifier(st)
            if rc != 0:
                print(f"[FAIL] Stage {st} exited with {rc}")
                return rc
            print(f"[PASS] Stage {st}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
