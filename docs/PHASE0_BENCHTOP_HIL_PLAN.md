# QEMWS Phase-0 Benchtop Hardware-in-the-Loop (HIL) Demonstrator Plan

**Target Budget:** ₹6,11,000 INR (~$7,331 USD, strictly under the ₹8 Lakh DRDO CARS / Academic-TD lab cap)
**Build Timeframe:** 30 Calendar Days
**Objective:** Empirically validate QEMWS DRFM anti-spoofing, correlated-noise / pseudo-quantum waveform authentication, 2D OS-CFAR detection, and IMM-EKF tracking on live X-band (10.0 GHz) radiated RF hardware before committing to multi-lot 12-layer Rogers RO4350B / XCZU49DR OpenVPX fabrication.

---

## 1. Closed-Loop Benchtop Architecture

```
+---------------------------+        +-----------------------------+
| Host Workstation (Python) |  USB3  | USRP B210 Dual-Coherent SDR |
| - QEMWS EKF / IMM Tracker |<------>| TX0: Correlated Reference   |
| - 2D OS-CFAR & STAP       |        | TX1: Local Idler / LO Ref   |
+---------------------------+        | RX0: Target Echo + Jammer   |
                                     +------+---------------+------+
                                            | IF (2.4 GHz)  | LO/Ref
                                     +------v---------------+------+
                                     | ADI HMC521ALC4 + ADF5355    |
                                     | Up/Downconverter (10.0 GHz) |
                                     +------+---------------+------+
                                            | 10 GHz X-Band |
             +------------------------------v---------------+------------------------------+
             |  TX WR-90 15 dBi Horn  ---> [2–5 m Indoor Anechoic / Corner Reflector] --->  |
             +------------------------------^----------------------------------------------+
                                            |
                                     +------+----------------------+
                                     | BladeRF 2.0 DRFM Spoofer    |
                                     | Coherent RGPO/VGPO Re-Tx    |
                                     +-----------------------------+
```

---

## 2. Two-Phase 30-Day Execution Protocol

| Week | Milestone | Quantitative Exit Criteria |
| :--- | :--- | :--- |
| **Week 1** | Subsystem Procurement & Bench Assembly (`P0-01..P0-09`) | Phase-locked 10.0 GHz LO stability (< 1 Hz offset via 10 MHz GPSDO/PPS), VLM-83+ limiter verified safe to +30 dBm CW |
| **Week 2** | Open-Air Anechoic Trihedral Test + BladeRF DRFM Injection | Real-time baseband IQ capture streamed cleanly into `hardware/00_physics_budget/ew_clutter_simulator.py` DSP chain (`0` dropped IQ samples) |
| **Week 3** | Correlated-Noise Auth + 2D OS-CFAR + IMM-EKF Validation | Demonstrate **> 95% DRFM false-target rejection** when BladeRF replays lagged LFM pulse vs per-pulse chaotic/entangled seed |
| **Week 4** | NV-Diamond ODMR Bench Verification + DRDO Witness Demo | Measure 2.87 GHz -> 10.0 GHz continuous ODMR Zeeman shift under permanent magnet pair (`0.254 T`) with Element Six `DNV-B1` crystal |

---

## 3. Bill of Materials Summary (`phase0_benchtop_hil_bom.csv`)

- **Total Capital Cost:** **₹6,11,000 INR** (**\$7,331.00 USD** @ ₹83.35/USD) across **9 completely ITAR-free COTS/Indian subsystems**.
- Zero USML Category XI / ITAR export bottlenecks; immediately orderable by IIT / IISc / DRDO-CARS university partners.
- Directly feeds Phase-1 OpenVPX transition without rewriting QEMWS signal-processing kernels.
