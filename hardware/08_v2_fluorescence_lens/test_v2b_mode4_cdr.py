"""QEMWS v2.1 (Track B, WP 5D) — Mode 4 Hardware-to-CDR Closure Verification Suite.

Verifies all mandatory gates against RAW solver artifacts (zero hardcoded mocks):
1. WP 5A (RTL): Verilator 0 warnings, 6-frame Icarus Verilog testbench 0 mismatches,
   frame-end latency < 0.05 ms @ 250 MHz, flattened Yosys comb_loop_free=True,
   combined XCZU49DR headroom (< 35% LUT, < 30% DSP48E2, < 10% BRAM36), WNS > 0 ns.
2. WP 5B (BOM): 100% row-level math integrity & ITAR-free/Indian alternate coverage on
   flight Mode 4 BOM; Phase-0 lab benchtop kit <= INR 8,50,000 (~$10,200).
3. WP 5C (CalculiX FEA): Directly parses raw .inp/.dat/.frd solver outputs AND summary JSON
   to verify quadratic C3D10 elements (zero C3D4 shear locking in structural deck),
   Timepix3 T_max <= 45.0 C, Rb-85 cell 80 +/- 2 C, Invar-36 defocus <= 0.5*DoF,
   f1 >= 120 Hz, CaF2 max principal tensile sigma_1 SF >= 3.0 vs 36 MPa,
   9g aircraft maneuver boresight tip/tilt < 50 urad (< 1 Timepix3 73.33 urad IFOV pixel).
4. WP 5D (Unified RVTM): All 15 requirements (RTM-01..15) present and passing.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MODE4_DIR = Path(__file__).resolve().parent
CDR_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "v2b_mode4_cdr"
RTL_DIR = CDR_DIR / "rtl"
CCX_DIR = CDR_DIR / "calculix"


def test_wp5a_mode4_rtl_closure_and_headroom() -> None:
    json_path = RTL_DIR / "mode4_rtl_closure.json"
    vcd_path = RTL_DIR / "mode4_optical_top.vcd"
    png_path = RTL_DIR / "mode4_rtl_waveforms.png"
    for p in (json_path, vcd_path, png_path):
        assert p.exists(), f"Missing WP 5A artifact: {p}"
        assert p.stat().st_size > 1000, f"Empty/tiny WP 5A artifact: {p}"

    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data.get("evidence_run_id"), "Missing evidence_run_id tying RTL evidence triplet together"
    hashes = data.get("artifacts_sha256", {})
    for fname, fpath in (("mode4_optical_top.vcd", vcd_path), ("mode4_rtl_waveforms.png", png_path)):
        assert fname in hashes, f"Missing SHA-256 entry for {fname} in mode4_rtl_closure.json"
        actual_sha = hashlib.sha256(fpath.read_bytes()).hexdigest()
        assert actual_sha == hashes[fname], f"Stale/mismatched {fname}: disk SHA-256 != JSON snapshot"

    assert data["verilator_lint"]["total_warnings"] == 0
    assert data["zero_floating_point_cores"] is True

    sim = data["simulation"]
    assert sim["frames_verified"] >= 7
    assert sim["bit_exact_mismatches"] == 0
    assert sim["cdc_fifo_almost_full_exercised"] is True
    assert sim["upstream_tready_stall_exercised"] is True
    assert sim["max_frame_end_latency_ms"] < 0.05

    # Independently check raw Mode 4 SV sources for zero floating-point types/cores
    for sv in (MODE4_DIR / "rtl").glob("*.sv"):
        src = re.sub(r"//.*", "", sv.read_text(encoding="utf-8"))
        assert re.search(r"\b(real|shortreal|realtime)\b", src) is None, f"Floating-point type in {sv.name}"

    # Verify flattened top-level Yosys output (non-zero real primitives & no loops)
    top_res = data["mode4_top_resources"]
    assert top_res["lut"] > 0 and top_res["ff"] > 0 and top_res["dsp48e2"] > 0
    for mod in data["yosys_synthesis_modules"]:
        assert mod["comb_loop_free"] is True, f"Comb loop in {mod['top']}"
        assert mod["timing"]["wns_ns"] > 0.0, f"Timing failure in {mod['top']}"

    comb = data["combined_xczu49dr_utilization"]
    assert comb["lut_pct"] < 35.0
    assert comb["dsp48e2_pct"] < 30.0
    assert comb["bram36_pct"] < 10.0
    assert data["gates"]["all_gates_pass"] is True


def test_wp5b_flight_bom_itar_free_and_phase0_budget() -> None:
    flight_csv = MODE4_DIR / "bom_mode4_optics.csv"
    phase0_csv = MODE4_DIR / "phase0_mode4_optical_bench_bom.csv"
    plan_md = REPO_ROOT / "docs" / "PHASE0_MODE4_OPTICAL_BENCH_PLAN.md"
    for p in (flight_csv, phase0_csv, plan_md):
        assert p.exists(), f"Missing WP 5B artifact: {p}"

    required_cols = {
        "ref_des", "subsystem", "part_description", "manufacturer", "mpn", "qty",
        "unit_cost_usd", "extended_cost_usd", "power_budget_w", "unit_mass_kg",
        "extended_mass_kg", "export_control_class", "itar_free_or_indian_alternate_mpn",
        "alternate_vendor_source", "lifecycle_status", "lead_time_weeks",
    }
    with flight_csv.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 15
    assert required_cols.issubset(set(rows[0].keys()))

    # Verify required optical hardware coverage & 100% ITAR-free alternate coverage
    joined_desc = " ".join(r["part_description"].lower() + " " + r["mpn"].lower() for r in rows)
    for keyword in ("355 nm", "caf2", "dichroic", "band-1", "band-2", "rb-85", "780 nm", "480 nm", "timepix3", "tec", "ti-6al-4v"):
        assert keyword in joined_desc, f"Missing required optical item '{keyword}' in flight BOM"

    for r in rows:
        qty = float(r["qty"])
        assert math.isclose(qty * float(r["unit_cost_usd"]), float(r["extended_cost_usd"]), abs_tol=0.05)
        assert math.isclose(qty * float(r["unit_mass_kg"]), float(r["extended_mass_kg"]), abs_tol=1e-3)
        assert len(r["itar_free_or_indian_alternate_mpn"].strip()) >= 5
        assert len(r["alternate_vendor_source"].strip()) >= 5

    # Verify Phase-0 lab kit total <= INR 8,50,000
    with phase0_csv.open(encoding="utf-8", newline="") as f:
        p0_rows = list(csv.DictReader(f))
    assert len(p0_rows) >= 8
    total_inr = 0.0
    for r in p0_rows:
        qty = float(r["qty"])
        ext = float(r["extended_cost_inr"])
        assert math.isclose(qty * float(r["unit_cost_inr"]), ext, abs_tol=1.0)
        total_inr += ext
    assert total_inr <= 850000.0, f"Phase-0 BOM exceeds INR 8.5L cap: {total_inr}"


def test_wp5c_calculix_raw_decks_and_physics_gates() -> None:
    summary_path = CCX_DIR / "calculix_mode4_fea_summary.json"
    png_path = CCX_DIR / "calculix_mode4_thermal_structural_contours.png"
    assert summary_path.exists(), "Missing calculix_mode4_fea_summary.json"
    assert png_path.exists() and png_path.stat().st_size > 20000

    # Verify raw CalculiX solver output artifacts exist for ALL 3 jobs
    for job in ("mode4_thermal_dualzone_p55c", "mode4_modal_c3d10", "mode4_shock_vib_9g_c3d10"):
        for ext in (".inp", ".dat", ".frd", ".sta", ".cvg"):
            fp = CCX_DIR / f"{job}{ext}"
            assert fp.exists(), f"Missing raw CalculiX output: {fp}"
        assert (CCX_DIR / f"{job}.frd").stat().st_size > 50000

    # Directly verify quadratic C3D10 & explicit Rb-85 mount in BOTH structural decks (ZERO C3D4!)
    for inp_name in ("mode4_modal_c3d10.inp", "mode4_shock_vib_9g_c3d10.inp"):
        txt = (CCX_DIR / inp_name).read_text(encoding="utf-8")
        assert "TYPE=C3D10" in txt, f"Missing TYPE=C3D10 in {inp_name}"
        assert "TYPE=C3D4" not in txt, f"Forbidden C3D4 element found in {inp_name}"
        assert "ELSET=E_RB_MOUNT" in txt, f"Missing explicit Rb-85 mount E_RB_MOUNT in {inp_name}"

    data = json.loads(summary_path.read_text(encoding="utf-8"))
    th = data["thermal_dualzone"]
    st = data["structural_mil810h"]

    # Independently audit raw thermal .inp integrated *DFLUX powers & ZERO interior interface leaks
    th_inp = (CCX_DIR / "mode4_thermal_dualzone_p55c.inp").read_text(encoding="utf-8")
    th_nodes: dict[int, tuple[float, float, float]] = {}
    th_tets: dict[int, list[int]] = {}
    el_groups: dict[str, list[int]] = {}
    dflux_rows: list[tuple[int, int, float]] = []
    film_rows: list[tuple[int, int, float, float]] = []
    cur_mode = None
    cur_elset = None
    for ln in th_inp.splitlines():
        s = ln.strip()
        if s.startswith("*NODE FILE"):
            cur_mode = None
            continue
        if s.startswith("*NODE"):
            cur_mode = "NODE"
            continue
        if s.startswith("*ELEMENT"):
            cur_mode = "ELEM"
            m_es = re.search(r"ELSET=(\w+)", s)
            cur_elset = m_es.group(1) if m_es else None
            if cur_elset:
                el_groups.setdefault(cur_elset, [])
            continue
        if s.startswith("*DFLUX"):
            cur_mode = "DFLUX"
            continue
        if s.startswith("*FILM"):
            cur_mode = "FILM"
            continue
        if s.startswith("*"):
            cur_mode = None
            continue
        if cur_mode == "NODE":
            p = s.split(",")
            th_nodes[int(p[0])] = (float(p[1]), float(p[2]), float(p[3]))
        elif cur_mode == "ELEM":
            p = [int(x) for x in s.split(",")]
            th_tets[p[0]] = p[1:]
            if cur_elset:
                el_groups[cur_elset].append(p[0])
        elif cur_mode == "DFLUX":
            p = s.split(",")
            dflux_rows.append((int(p[0]), int(p[1].strip()[1:]), float(p[2])))
        elif cur_mode == "FILM":
            p = s.split(",")
            film_rows.append((int(p[0]), int(p[1].strip()[1:]), float(p[2]), float(p[3])))

    ccx_f = [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)]

    def _farea_and_zs(eid: int, fid: int) -> tuple[float, float, float]:
        c = th_tets[eid]
        i, j, k = ccx_f[fid - 1]
        ax, ay, az = th_nodes[c[i]]
        bx, by, bz = th_nodes[c[j]]
        dx, dy, dz = th_nodes[c[k]]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = dx - ax, dy - ay, dz - az
        cx, cy, cz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        return 0.5 * math.sqrt(cx * cx + cy * cy + cz * cz), min(az, bz, dz), max(az, bz, dz)

    # Zero *DFLUX on horizontal z=0.030 or z=0.052 internal contact interfaces
    total_dflux_w = 0.0
    for eid, fid, q in dflux_rows:
        area, zmin, zmax = _farea_and_zs(eid, fid)
        total_dflux_w += area * q
        assert not (abs(zmin - 0.030) < 1e-4 and abs(zmax - 0.030) < 1e-4), "Interior PEEK/oven *DFLUX leak!"
        assert not (abs(zmin - 0.052) < 1e-4 and abs(zmax - 0.052) < 1e-4), "Interior oven/Rb *DFLUX leak!"

    exp_tot_w = (
        th["heat_loads_w"]["uv_laser_355nm_w"]
        + th["heat_loads_w"]["timepix3_tec_total_w"]
        + th["heat_loads_w"]["rb85_oven_pid_steady_state_w"]
    )
    assert math.isclose(total_dflux_w, exp_tot_w, abs_tol=0.05), (
        f"Raw thermal .inp power {total_dflux_w:.3f} W != summary {exp_tot_w:.3f} W"
    )
    # Zero magic 20 C cold sink on pod liquid loop (all cold-plate film BCs >= 32 C)
    assert all(ts >= 32.0 for _, _, ts, _ in film_rows), "Unphysical cold-plate sink < 32 C found in thermal deck"

    # Cross-check raw thermal .frd NDTEMP directly against summary JSON
    t_raw: dict[int, float] = {}
    in_nt = False
    for ln in (CCX_DIR / "mode4_thermal_dualzone_p55c.frd").read_text(encoding="utf-8", errors="ignore").splitlines():
        if ln.startswith(" -4  NDTEMP"):
            in_nt = True
            continue
        if in_nt and ln.startswith(" -3"):
            break
        if in_nt and ln.startswith(" -1"):
            t_raw[int(ln[3:13])] = float(ln[13:25].strip())
    tpx_nodes = {n for eid in el_groups["E_TPX"] for n in th_tets[eid]}
    rb_nodes = {n for eid in el_groups["E_RB"] for n in th_tets[eid]}
    raw_tpx_max = max(t_raw[n] for n in tpx_nodes)
    raw_rb_min = min(t_raw[n] for n in rb_nodes)
    raw_rb_max = max(t_raw[n] for n in rb_nodes)
    assert math.isclose(raw_tpx_max, th["temperatures_c"]["timepix3_sensor_max_c"], abs_tol=0.05)
    assert math.isclose(raw_rb_min, th["temperatures_c"]["rb85_cell_min_c"], abs_tol=0.05)
    assert math.isclose(raw_rb_max, th["temperatures_c"]["rb85_cell_max_c"], abs_tol=0.05)

    # Cross-check raw modal .dat first frequency against summary JSON
    mod_dat = (CCX_DIR / "mode4_modal_c3d10.dat").read_text(encoding="utf-8")
    m_f1 = re.search(r"\n\s*1\s+[0-9.E+\-]+\s+[0-9.E+\-]+\s+([0-9.E+\-]+)", mod_dat)
    assert m_f1 is not None, "Could not parse mode 1 from mode4_modal_c3d10.dat"
    raw_f1_hz = float(m_f1.group(1))

    # Cross-check raw structural .frd has 7 COMPLETE STRESS and 7 COMPLETE DISP blocks covering all inp nodes
    st_inp_nodes: set[int] = set()
    in_st_node = False
    for ln in (CCX_DIR / "mode4_shock_vib_9g_c3d10.inp").read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if s.startswith("*NODE FILE"):
            in_st_node = False
            continue
        if s.startswith("*NODE"):
            in_st_node = True
            continue
        if s.startswith("*"):
            in_st_node = False
            continue
        if in_st_node and s:
            st_inp_nodes.add(int(s.split(",")[0]))
    assert len(st_inp_nodes) == st["node_count"], (
        f"Structural .inp node count {len(st_inp_nodes)} != summary {st['node_count']}"
    )

    stress_blocks: list[tuple[set[int], bool]] = []
    disp_blocks: list[tuple[set[int], bool]] = []
    cur_list: list[tuple[set[int], bool]] | None = None
    cur_nodes: set[int] = set()
    for ln in (CCX_DIR / "mode4_shock_vib_9g_c3d10.frd").read_text(encoding="utf-8", errors="ignore").splitlines():
        if ln.startswith(" -4  STRESS"):
            cur_list = stress_blocks
            cur_nodes = set()
            continue
        if ln.startswith(" -4  DISP"):
            cur_list = disp_blocks
            cur_nodes = set()
            continue
        if cur_list is not None:
            if ln.startswith(" -1"):
                cur_nodes.add(int(ln[3:13]))
            elif ln.startswith(" -3"):
                cur_list.append((cur_nodes, True))
                cur_list = None
    if cur_list is not None:
        cur_list.append((cur_nodes, False))

    assert len(stress_blocks) == 7, f"Expected 7 STRESS blocks in structural .frd, got {len(stress_blocks)}"
    assert len(disp_blocks) == 7, f"Expected 7 DISP blocks in structural .frd, got {len(disp_blocks)}"
    for idx, (b_nodes, terminated) in enumerate(stress_blocks, 1):
        assert terminated, f"STRESS step {idx} truncated (missing -3 terminator)"
        assert b_nodes == st_inp_nodes, (
            f"STRESS step {idx} node coverage mismatch: got {len(b_nodes)}, expected {len(st_inp_nodes)}"
        )
    for idx, (b_nodes, terminated) in enumerate(disp_blocks, 1):
        assert terminated, f"DISP step {idx} truncated (missing -3 terminator)"
        assert b_nodes == st_inp_nodes, (
            f"DISP step {idx} node coverage mismatch: got {len(b_nodes)}, expected {len(st_inp_nodes)}"
        )

    assert math.isclose(raw_f1_hz, st["f1_hz"], abs_tol=0.1)
    assert st["element_type"] == "C3D10"
    assert th["temperatures_c"]["timepix3_sensor_max_c"] <= 45.0
    assert 78.0 <= th["temperatures_c"]["rb85_cell_min_c"] <= 82.0
    assert 78.0 <= th["temperatures_c"]["rb85_cell_max_c"] <= 82.0
    assert th["thermo_elastic_defocus"]["athermal_within_half_dof_pixel"] is True
    assert st["f1_hz"] >= 120.0
    assert st["worst_caf2_sf_vs_36mpa"] >= 3.0
    assert st["load_case_9g_maneuver"]["boresight_worst_urad"] < 50.0
    assert st["load_case_9g_maneuver"]["boresight_worst_urad"] < 73.333
    assert data["gates"]["all_gates_pass"] is True


def test_wp5d_unified_rvtm_15_of_15() -> None:
    rvtm_path = CDR_DIR / "unified_rvtm_v2.json"
    assert rvtm_path.exists(), "Missing unified_rvtm_v2.json"
    rvtm = json.loads(rvtm_path.read_text(encoding="utf-8"))
    assert rvtm["total_requirements"] == 15
    assert rvtm["passed_requirements"] == 15
    assert rvtm["all_passed"] is True
    ids = [r["req_id"] for r in rvtm["requirements"]]
    assert ids == [f"RTM-{i:02d}" for i in range(1, 16)]
    for req in rvtm["requirements"]:
        assert req["pass"] is True
        art = REPO_ROOT / req["artifact"]
        assert art.exists(), f"Missing RVTM artifact for {req['req_id']}: {req['artifact']}"
        _reconcile_rvtm_artifact(req["req_id"], art)


def _reconcile_rvtm_artifact(req_id: str, art: Path) -> None:
    """Independently verify live pass/gate state inside the artifact cited by each RVTM row."""
    if art.suffix == ".csv":
        with art.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) == 25, f"{req_id}: expected 25 BOM rows in {art.name}"
        assert math.isclose(sum(float(r["power_budget_w"]) for r in rows), 700.0, abs_tol=1e-6)
        assert math.isclose(sum(float(r["extended_mass_kg"]) for r in rows), 72.0, abs_tol=1e-3)
        return

    payload = json.loads(art.read_text(encoding="utf-8"))
    if req_id == "RTM-01":
        assert payload["no_signaling_verified"] is True
        assert payload["no_signaling_max_frob_delta"] < 1e-12
    elif req_id == "RTM-02":
        assert payload["all_assemblies_zero_collision_and_closed"] is True
        assert payload["total_open_shells"] == 0 and payload["total_colliding_pairs"] == 0
        assert payload["assemblies_audited"] == 7
    elif req_id == "RTM-03":
        assert math.isclose(payload["submarine_window_thickness_mm"], 25.16, abs_tol=1e-3)
        assert len(payload["assemblies"]) == 7
    elif req_id == "RTM-04":
        assert payload["passivity_violations"] == 0 and payload["passivity_max_singular_value"] <= 1.0
    elif req_id == "RTM-05":
        assert payload["pass"] is True and payload["passivity_violations"] == 0
    elif req_id == "RTM-06":
        util = payload["xczu49dr_256ch_utilization"]
        for k in ("lut_pct", "ff_pct", "dsp48e2_pct", "bram36_pct", "uram_pct"):
            assert util[k] < 70.0, f"{req_id}: {k}={util[k]} >= 70%"
        assert all(payload["gates"].values()), f"{req_id}: failing gate in {payload['gates']}"
    elif req_id == "RTM-07":
        assert payload["all_drc_clean"] is True
    elif req_id == "RTM-08":
        assert payload["all_passed"] is True
    elif req_id == "RTM-09":
        assert payload["pass"] is True
    elif req_id == "RTM-10":
        assert payload["all_passed"] is True
    elif req_id == "RTM-12":
        assert payload["no_signaling_compliance"]["requires_physical_returning_photons"] is True
        assert payload["scaling_and_contrast_checks"]["all_regimes_monotonic_decreasing"] is True
        ryd = json.loads((REPO_ROOT / "hardware/pdr_evidence/v2_fluorescence_lens/rydberg_lens_fluorescence.json").read_text(encoding="utf-8"))
        assert ryd["no_signaling_compliance"]["max_density_matrix_trace_error"] < 1e-12
        assert ryd["autler_townes_results"]["fluorescence_shift_delta_rho22"] > 0.0
    elif req_id == "RTM-13":
        assert payload["gates"]["all_gates_pass"] is True
        cad_audit = json.loads((REPO_ROOT / "hardware/pdr_evidence/v2_fluorescence_lens/v2_cad_collision_audit.json").read_text(encoding="utf-8"))
        assert cad_audit["pass"] is True and cad_audit["open_shells"] == 0 and cad_audit["colliding_pairs_count"] == 0
    elif req_id == "RTM-14":
        assert payload["gates"]["all_gates_pass"] is True
    elif req_id == "RTM-15":
        assert payload["gates"]["all_gates_pass"] is True
