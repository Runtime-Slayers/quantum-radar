# Contributing to QEMWS Quantum Radar

Thank you for contributing to the **Quantum Electromagnetic Metamaterial Warfare System (QEMWS)** research & CAD repository.

## Development Setup

```bash
git clone https://github.com/Runtime-Slayers/quantum-radar.git
cd quantum-radar
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

pip install -e ".[cad,dev]"
```

## Verification Checks

Before opening a pull request, verify all suites pass without regressions:

```bash
# 1. Core unit & integration tests (quantum, metamaterial, tracking, CAD geometry)
pytest tests/test_quantum.py tests/test_metamaterial.py tests/test_tracking.py tests/test_integration.py tests/test_cad_models.py -v

# 2. Full system infrastructure, 68-scenario validation, and latency benchmark
python tests/test_full_infrastructure.py
python tests/test_expanded_scenarios.py
python tests/benchmark_latency.py
```

## Updating Parametric B-Rep CAD Models

All production CAD assemblies live in `cad_models/qemws_brep_cad.py` using parametric `build123d` OpenCASCADE solids (units: mm):

```bash
python cad_models/qemws_brep_cad.py
```

When modifying CAD geometry:
1. Keep parts watertight and verify `watertight_parts == parts_count` and volume agreement (`< 1%`) in `cad_output/cad_manifest.json`.
2. Visually inspect the rendered PNGs in `cad_output/renders/` to confirm zero floating parts or wall penetrations.
3. Re-run `pytest tests/test_cad_models.py`.

## Updating Publication Figures

If you modify figure scripts or latency tables, keep `docs/manuscript.tex`, `docs/SUPPLEMENTARY_INFORMATION.md`, and `scripts/generate_publication_figures.py` synchronized and regenerate figures cleanly:

```bash
python scripts/generate_publication_figures.py
```
