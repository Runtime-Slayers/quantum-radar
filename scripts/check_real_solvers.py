#!/usr/bin/env python3
"""NO-MOCK POLICY Solver Preflight Checker for QEMWS Sprints 2-4.

Verifies that real open-source EDA, EM, FEA, SPICE, HDL, and CAD binaries/packages
(openEMS/CSXCAD, CalculiX ccx, KiCad CLI, Verilator, Yosys, Icarus Verilog, ngspice,
Gmsh, build123d, QuTiP, SciPy, pytest, ruff) are installed and executable—not mocked.
"""

from __future__ import annotations

import argparse
import importlib
import json
import shutil
import subprocess
import sys
from typing import Dict, List, Tuple


REQUIRED_BINARIES: List[Tuple[str, List[str], str]] = [
    ("openEMS", ["openEMS", "--help"], "3D FDTD Electromagnetic Solver (Sprint 2)"),
    ("ccx", ["ccx", "-v"], "CalculiX CrunchiX 3D Structural/Thermal FEA (Sprint 4)"),
    ("kicad-cli", ["kicad-cli", "--version"], "KiCad PCB & Schematic CLI (Sprint 3)"),
    ("verilator", ["verilator", "--version"], "SystemVerilog RTL Linter/Simulator"),
    ("yosys", ["yosys", "-V"], "RTL Logic Synthesis"),
    ("iverilog", ["iverilog", "-V"], "IEEE-1364 / SV Simulator"),
    ("ngspice", ["ngspice", "-v"], "Analog/RF SPICE Simulator"),
    ("gmsh", ["gmsh", "--version"], "3D Tetrahedral Finite-Element Mesher"),
]

REQUIRED_PYTHON_MODULES: List[Tuple[str, str]] = [
    ("CSXCAD", "openEMS CSXCAD Geometry Binding"),
    ("openEMS", "openEMS Python FDTD Binding"),
    ("build123d", "OpenCASCADE Parametric B-Rep CAD"),
    ("skrf", "scikit-rf Microwave Network Analysis"),
    ("qutip", "Quantum Optics / Lindblad Solver"),
    ("scipy", "Numerical Linear Algebra / Sparse Solvers"),
    ("pytest", "Deterministic Verification Runner"),
    ("ruff", "Static Code Linter"),
]


def _probe_binary(name: str, cmd: List[str]) -> Dict[str, object]:
    exe = shutil.which(name)
    if not exe:
        return {"found": False, "path": None, "version_line": ""}
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        out = (proc.stdout + "\n" + proc.stderr).strip().splitlines()
        first_line = out[0].strip() if out else ""
        # ccx -v exits 0 or 201 depending on build; openEMS --help prints usage and exits 0/1
        return {
            "found": True,
            "path": exe,
            "returncode": proc.returncode,
            "version_line": first_line[:160],
        }
    except Exception as exc:
        return {"found": False, "path": exe, "error": str(exc)}


def _probe_module(mod_name: str) -> Dict[str, object]:
    try:
        mod = importlib.import_module(mod_name)
        ver = getattr(mod, "__version__", "installed")
        return {"found": True, "version": str(ver)}
    except Exception as exc:
        return {"found": False, "error": str(exc)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify real open-source EDA/EM/FEA solvers (NO-MOCK POLICY).")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any Sprint 2-4 solver is missing.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON summary.")
    args = parser.parse_args()

    bin_results = {name: {** _probe_binary(name, cmd), "role": desc} for name, cmd, desc in REQUIRED_BINARIES}
    py_results = {name: {**_probe_module(name), "role": desc} for name, desc in REQUIRED_PYTHON_MODULES}

    missing_bins = [k for k, v in bin_results.items() if not v.get("found")]
    missing_mods = [k for k, v in py_results.items() if not v.get("found")]
    report = {
        "policy": "NO_MOCK_REAL_SOLVER_GATE",
        "binaries": bin_results,
        "python_modules": py_results,
        "missing_binaries": missing_bins,
        "missing_python_modules": missing_mods,
        "all_present": (len(missing_bins) == 0 and len(missing_mods) == 0),
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("=== QEMWS NO-MOCK REAL-SOLVER PREFLIGHT ===")
        for name, info in bin_results.items():
            tag = "OK     " if info.get("found") else "MISSING"
            detail = info.get("version_line") or info.get("path") or info.get("role")
            print(f"  [{tag}] {name:12s} :: {detail}")
        print("--- Python Solver Packages ---")
        for name, info in py_results.items():
            tag = "OK     " if info.get("found") else "MISSING"
            detail = info.get("version") or info.get("error")
            print(f"  [{tag}] {name:12s} :: {detail}")

    if args.strict and not report["all_present"]:
        print(f"[FAIL] Strict no-mock solver check failed: missing_bins={missing_bins}, missing_mods={missing_mods}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
