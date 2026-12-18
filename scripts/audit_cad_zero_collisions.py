"""Sprint 1B Gate: OpenCASCADE Boolean Interference & Closed-Shell Audit on All 7 Exported STEP Assemblies."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import build123d as bd
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps


REPO_ROOT = Path(__file__).resolve().parent.parent
STEP_DIR = REPO_ROOT / "cad_output" / "step"
OUT_JSON = REPO_ROOT / "hardware" / "pdr_evidence" / "sprint1" / "cad_zero_collision_audit.json"

EXPECTED_STEPS = (
    "QEMWS_Diamond_Hull_Pod.step",
    "QEMWS_Diamond_Hull_Pod_Cutaway.step",
    "QEMWS_Metamaterial_UnitCell.step",
    "QEMWS_Mobile_8x8_TEL.step",
    "QEMWS_Naval_Mast_Module.step",
    "QEMWS_Submarine_Periscope_Mast.step",
    "QEMWS_AEWC_Conformal_Array.step",
)


def _bbox(sol: bd.Solid) -> Tuple[float, float, float, float, float, float]:
    bb = sol.bounding_box()
    return (bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z)


def _overlaps(b1: Tuple[float, ...], b2: Tuple[float, ...], tol: float = 1e-3) -> bool:
    return not (
        b1[3] <= b2[0] + tol or b2[3] <= b1[0] + tol
        or b1[4] <= b2[1] + tol or b2[4] <= b1[1] + tol
        or b1[5] <= b2[2] + tol or b2[5] <= b1[2] + tol
    )


def _vol_mm3(shape: Any) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return float(props.Mass())


def audit_step_file(step_path: Path) -> Dict[str, Any]:
    """Import a STEP file via build123d/OCCT and audit closed shells + pairwise Boolean collisions."""
    t0 = time.monotonic()
    compound = bd.import_step(str(step_path))
    solids = list(compound.solids())
    shells = list(compound.shells())

    open_shells = 0
    invalid_solids = 0
    for sh in shells:
        if not bool(sh.wrapped.Closed()):
            open_shells += 1
    for sol in solids:
        if not BRepCheck_Analyzer(sol.wrapped).IsValid():
            invalid_solids += 1

    indexed = [(f"{sol.label or 'Solid'}[{i}]", sol.wrapped, _bbox(sol)) for i, sol in enumerate(solids)]
    colliding_pairs: List[Dict[str, Any]] = []
    n = len(indexed)
    for i in range(n):
        ni, si, bi = indexed[i]
        for j in range(i + 1, n):
            nj, sj, bj = indexed[j]
            if not _overlaps(bi, bj):
                continue
            common = BRepAlgoAPI_Common(si, sj)
            common.Build()
            if common.IsDone():
                vol = _vol_mm3(common.Shape())
                if vol > 1e-3:
                    colliding_pairs.append({"part_a": ni, "part_b": nj, "overlap_mm3": round(vol, 4)})

    return {
        "step_file": step_path.name,
        "leaf_solids": n,
        "total_shells": len(shells),
        "open_shells": open_shells,
        "invalid_solids": invalid_solids,
        "colliding_pairs_count": len(colliding_pairs),
        "colliding_pairs": colliding_pairs,
        "elapsed_sec": round(time.monotonic() - t0, 2),
        "pass": open_shells == 0 and len(colliding_pairs) == 0 and n > 0,
    }


def main() -> int:
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    results: List[Dict[str, Any]] = []
    all_pass = True

    for fname in EXPECTED_STEPS:
        fpath = STEP_DIR / fname
        if not fpath.exists():
            raise FileNotFoundError(f"Missing STEP file: {fpath}")
        res = audit_step_file(fpath)
        results.append(res)
        if not res["pass"]:
            all_pass = False
        print(
            f"[AUDIT] {fname}: solids={res['leaf_solids']} open_shells={res['open_shells']} "
            f"invalid_solids={res['invalid_solids']} collisions={res['colliding_pairs_count']} ({res['elapsed_sec']}s)",
            flush=True,
        )

    payload = {
        "sprint": "1B",
        "tool": "OpenCASCADE BRepAlgoAPI_Common + BRepCheck_Analyzer",
        "threshold_overlap_mm3": 1e-3,
        "assemblies_audited": len(results),
        "all_assemblies_zero_collision_and_closed": all_pass,
        "total_open_shells": sum(r["open_shells"] for r in results),
        "total_colliding_pairs": sum(r["colliding_pairs_count"] for r in results),
        "assemblies": results,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
