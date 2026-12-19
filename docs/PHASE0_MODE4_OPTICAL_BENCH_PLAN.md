# QEMWS v2.1 — Phase-0 Mode 4 Optical Benchtop Demonstration Plan (20 m Lab Corridor)

**Budget Cap:** `<= INR 8,50,000` (~`$10,200`) | **Planned Total:** **`INR 7,95,000`** (`$9,540`, `INR 55,000` contingency margin)  
**Source BOM:** [`hardware/08_v2_fluorescence_lens/phase0_mode4_optical_bench_bom.csv`](../hardware/08_v2_fluorescence_lens/phase0_mode4_optical_bench_bom.csv)  
**Target Facility:** Indian University Photonics Lab / DRDO (IRDE / LASTEC / LRDE) 20 m Enclosed Optical Corridor  
**Objective:** Empirically validate the core Mode 4 physics assumptions before committing to the full `$177.3k` flight-pod optics procurement — advancing Mode 4 from **TRL 4 (analytical/simulation)** toward **TRL 5 (relevant-environment benchtop validation)**.

---

## 1. Experiment Scope & Limitations (Honest Baseline)

This sub-`INR 8.5L` benchtop rig directly tests **four** foundational Mode 4 physical mechanisms at `2–20 m` range:
1. **RAM vs. Bare-Metal Stokes-Shifted Fluorescence Contrast (Channel 4A):** Measure real UV-excited (`355 nm` / `405 nm` alignment) fluorescence spectra and Band-1 (`435/40 nm`) vs. Band-2 (`525/50 nm`) intensity ratios on actual ferrite-epoxy RAM proxy coatings versus bare Al/Ti plates — replacing the assumed analytical yields (`eff_yield_band1 = 1.647 × 10⁻⁴` vs `5.616 × 10⁻⁶`) with measured coupon fluorimetry!
2. **Range-Gated Background Rejection:** Compare gated trigger acquisition (`DET10A2` nanosecond photodiode sync) against ungated ambient fluorescent/solar-lamp illumination to measure real background suppression ratio (target `>= 25 dB` on benchtop CMOS trigger; Timepix3 flight TDC reaches `+52–58 dB`).
3. **Rb-85 Vapor Cell Thermal Stability & 780 nm D2 Lock (Channel 4B):** Confirm heated Rb-85 vapor cell (`80.0 ± 2.0 °C`) stability and saturated-absorption `780 nm` D2 fluorescence readout readiness.
4. **Planform Classification Check (Channel 4C):** Capture 2-band fluorescence silhouettes of `1:20` scale `F-35A`, `Rafale`, and `Tejas Mk2` models (`20 m` corridor scales roughly to `400 m` flight equivalent for a `15 m` full-size jet) and pass frames into `aircraft_fluorescence_matcher.py`.

*Explicit limitation:* A sub-`INR 8.5L` kit uses a `50 µJ` `355 nm` microchip laser + `IMX174` global-shutter CMOS camera rather than the flight `500 mJ` Nd:YAG + MCP-coupled `Timepix3` (`1.56 ns` TDC), and therefore validates **normalized material fluorescence yields, spectral band ratios, and alignment/control workflows** — not the full `16 km` flight link budget.

---

## 2. Corridor Optical Layout (20 m Enclosed Test Lane)

```text
[Bench A: Tx/Rx Optics Table (z = 0 m)]                               [Bench B: Target Mount (z = 2–20 m)]
  355 nm Pulsed Laser ─► Beam Expander ─► 45° Dichroic (380 nm LP) ──►  1:20 Scale Model (F-35A/Rafale/Tejas)
                                              │  (Stokes fluorescence)    on Black Flocked Beam-Trap Backdrop
                                              ▼
                                 50 mm F/1.8 UV-FS Objective
                                              ▼
                               Filter Wheel (B1: 435 nm / B2: 525 nm)
                                              ▼
                               IMX174 CMOS Camera (Sync-In ◄─ DET10A2 PD)

[Side Table: Channel 4B Rb-85 Reference Arm]
  780 nm DBR Laser ─► 75 mm Heated Rb-85 Cell (80 ± 2 °C) ─► Si Photodiode / Scope (D2 Absorption Lock)
```

---

## 3. Step-by-Step Alignment Procedure

1. **Mechanical Base & Stray-Light Enclosure:** Anchor the `600 × 900 mm` breadboard (`HO-BB-6090-KIT`) to a vibration-isolated bench at `z = 0 m`. Place the matte-black flocked beam trap immediately behind Bench B at `z = 20 m` to capture all transmitted/specular UV energy.
2. **Co-Axial Alignment (`405 nm` CW Diode):** Energize ONLY the low-power `405 nm` alignment diode (`L405P20`, Class 3R/3B) at minimum power. Align its beam center using two iris diaphragms separated by `300 mm` on Bench A so it strikes the center of a white target card at `z = 20 m`.
3. **Dichroic & Receiver Co-Registration:** Mount the `380 nm` longpass dichroic (`DMLP425`) at `45°` (`±0.2°`). Confirm returning visible light from the illuminated target card passes straight through the `50 mm F/1.8` UV-FS objective onto the center pixel region of the `IMX174` camera. Focus sharply at `z = 20 m` using a printed USAF-1951 resolution chart.
4. **Filter Wheel & OD4 Blocking Check:** Install Band-1 (`435/40 nm`) and Band-2 (`525/50 nm`) filters plus a UV-blocking glass plate. Record a dark frame (laser off) and a specular-reflection baseline against a bare mirror/Al plate with the `355 nm` laser attenuated to verify zero elastic `355 nm` leakage through the filters.
5. **Pulse-Sync Timing Calibration:** Tap `< 1%` of the `355 nm` Tx beam via an uncoated wedged glass pickoff onto the `DET10A2` photodiode. Route the TTL-shaped trigger into `NUCLEO-H743ZI2` to delay the camera exposure strobe by `t_delay = 2R / c` (`133.4 ns` at `20 m` + camera trigger latency calibration).
6. **Rb-85 Vapor Cell Warm-Up:** Heat `GC19075-RB` slowly (`<= 3 °C/min`) to `80.0 °C` using the PID controller (`TC200`). Verify stability within `±2.0 °C` over `15 minutes` before sweeping the `780 nm` DBR laser across the Rb-85 `D2` (`F=3 → F'`) hyperfine transition.

---

## 4. Laser Safety Protocol (IEC 60825-1 Class 3B / 4)

- **Classification:** The pulsed `355 nm` UV source (`50 µJ/pulse`, `20 mW` avg) presents **Class 3B/4 ocular & skin hazards** (note: UV-A `355 nm` causes corneal/lenticular photochemical damage without triggering a visible blink reflex!). The `780 nm` DBR laser is **Class 3B** (invisible NIR retinal hazard).
- **Engineering Controls:**
  - Dedicated enclosed `20 m` corridor with **key-lock door interlock** wired directly to the `355 nm` laser enable line (opening the door cuts emission in `< 10 ms`).
  - Illuminated **"DANGER — CLASS 3B/4 UV/NIR LASER IN USE"** warning placard outside all entry doors.
  - Matte-black anodized beam stops (`BD22-UV`) behind every optical split and behind the target stage. Zero specular tools, watches, or jewelry inside the controlled zone.
- **PPE Requirements:** All personnel inside the interlock zone must wear **`OD6+` @ `355 nm / 405 nm / 780 nm` certified laser safety goggles** (`LG14-OD6`) plus nitrile gloves / UV face shield during alignment.
- **NOHD Check:** Nominal Ocular Hazard Distance for the collimated/expanded `355 nm` beam exceeds the `20 m` corridor length unless contained; therefore, the **corridor walls + interlocked blackout curtain** act as the formal Nominal Hazard Zone (NHZ) boundary.

---

## 5. Acceptance Metrics & Phase-0 Exit Gates

| Gate ID | Test Description | Measurement Method | Mandatory Pass Criterion | Target Status |
| :--- | :--- | :--- | :--- | :--- |
| **P0-M4-01** | RAM vs. Bare-Al Band-1 Contrast | `z = 10 m` & `20 m`, `100`-frame average, dark-subtracted | `I_B1(RAM) / I_B1(Al) >= 5.0×` (validates > `5×` contrast floor vs `29.3×` modeled) | Pending lab build |
| **P0-M4-02** | Spectral Band Ratio Separation | Compare `B1 / (B1 + B2)` of RAM proxy vs. doped green/PAH plume surrogate | `Δratio >= 0.30` between RAM and plume proxy | Pending lab build |
| **P0-M4-03** | Elastic `355 nm` Filter Rejection | Bare mirror / Spectralon reference with Band-1/2 filters installed | Leakage `< 0.5%` of RAM fluorescence peak | Pending lab build |
| **P0-M4-04** | Triggered Background Suppression | Ambient LED/daylight floodlamp ON vs. synchronized shortest-gate exposure | `>= 25 dB` suppression vs. 10 ms ungated frame | Pending lab build |
| **P0-M4-05** | Rb-85 Cell Thermal & Optical Lock | 15 min PID log + `780 nm` D2 saturated-absorption trace | `T_cell = 80.0 ± 2.0 °C`; SNR `>= 20 dB` on Rb-85 `D2` dip | Pending lab build |
| **P0-M4-06** | 3-Class Scale Model ID | Feed `50` frames/class (`F-35A`, `Rafale`, `Tejas Mk2`) to `aircraft_fluorescence_matcher.py` | Top-1 accuracy `>= 80%` at `z = 10 m` | Pending lab build |
| **P0-M4-07** | Total Procurement Cost | Sum of `phase0_mode4_optical_bench_bom.csv` | `<= INR 8,50,000` (planned **`INR 7,95,000`**) | **PASS (BOM)** |

---

## 6. Budget Summary (`INR`)

| Item Range | Subsystem Group | Extended Cost (`INR`) | Share |
| :--- | :--- | ---: | ---: |
| `P0M4-01` – `P0M4-03` | `355/405 nm` UV Source, Objective & Filters | `3,65,000` | `45.9%` |
| `P0M4-04` – `P0M4-05` | Gated CMOS Camera & Sync Timing Gen | `1,20,000` | `15.1%` |
| `P0M4-06` – `P0M4-07` | Rb-85 Heated Cell & `780 nm` DBR Reference | `1,93,000` | `24.3%` |
| `P0M4-08` – `P0M4-10` | Scale Targets, Breadboard & IEC 60825-1 PPE | `1,17,000` | `14.7%` |
| **TOTAL** | **Complete Phase-0 Mode 4 Benchtop Kit** | **`7,95,000`** (`$9,540`) | **`100.0%`** (`INR 55,000` under cap) |
