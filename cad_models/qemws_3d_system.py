"""QEMWS Complete 3D CAD System Entrypoint (OpenCASCADE B-Rep Powered).

Upgrades the legacy primitive mesh builder to delegate directly to the
parametric manifold OpenCASCADE B-Rep generator in ``cad_models.qemws_brep_cad``,
while preserving ``QEMWSCompleteCADSystem`` for script compatibility.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

from cad_models.qemws_brep_cad import (
    CAD_OUTPUT_DIR,
    PodParams,
    TELParams,
    UnitCellParams,
    NavalMastParams,
    generate_all_brep_cad,
)


class QEMWSCompleteCADSystem:
    """High-level interface to generate all QEMWS B-Rep CAD assemblies and exports."""

    def __init__(self, output_dir: Path | str = CAD_OUTPUT_DIR):
        self.output_dir = Path(output_dir)
        self.pod_params = PodParams()
        self.unit_cell_params = UnitCellParams()
        self.tel_params = TELParams()
        self.naval_params = NavalMastParams()
        self.manifest: Dict[str, dict] = {}

    def export_all_formats(self) -> Dict[str, dict]:
        """Generate STEP, GLB, watertight STL, OBJ/MTL, SVG drawings, and PNG renders."""
        self.manifest = generate_all_brep_cad(self.output_dir)
        return self.manifest


def main() -> None:
    print("=" * 72)
    print("  QEMWS COMPLETE 3D B-REP CAD SYSTEM (OpenCASCADE / build123d)")
    print("=" * 72)
    cad = QEMWSCompleteCADSystem()
    manifest = cad.export_all_formats()
    print("\nSummary:")
    for key, info in manifest.items():
        print(
            f"  - {key}: {info['parts_count']} parts, "
            f"{info['watertight_parts']}/{info['parts_count']} watertight, "
            f"STEP {info['step_kb']} KB, GLB {info['glb_kb']} KB"
        )


if __name__ == "__main__":
    main()
