## Summary

<!-- Describe what this pull request changes and why. -->

## Change Category

- [ ] Quantum simulation / observer-effect discrimination (`qemws_core/`, `simulation/`)
- [ ] OpenCASCADE B-Rep CAD or viewer (`cad_models/`, `cad_output/`)
- [ ] Tactical platform simulations or publication figures (`cad_simulations/`, `scripts/`)
- [ ] Tests, lint, CI, or documentation (`tests/`, `docs/`, `README.md`, `.github/`)

## Verification Checklist

- [ ] Targeted `ruff check` passes with zero errors:
  ```bash
  ruff check --select E9,F63,F7,F82 .
  ruff check --select E,F,B --ignore E501,E402,E741 cad_models cad_simulations scripts/generate_publication_figures.py run_demo.py defensenet_integration simulation/validation.py tests/test_cad_models.py tests/test_system_regressions.py tests/test_platform_classification.py tests/benchmark_latency.py
  ```
- [ ] `pytest -v` passes with zero failures or skipped regressions.
- [ ] Headless scripts (`MPLBACKEND=Agg`) run cleanly without opening blocking GUI windows.
- [ ] If CAD geometry changed: `python cad_models/qemws_brep_cad.py` confirms 100% watertight B-Rep solids, `< 1%` mesh volume delta, and `qemws_cad_viewer.html` renders cleanly in both WebGL1 and `?webgl=0` 2D fallback mode.
