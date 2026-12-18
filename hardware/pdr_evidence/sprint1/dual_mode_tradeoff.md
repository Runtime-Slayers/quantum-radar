# QEMWS Sprint 1C — Dual-Mode Physics Lock & Operating Envelope

- **No-Signaling Invariance Verified**: `||Tr_S(rho_SI(eta)) - rho_I(0)||_F <= 2.585e-26`
- **1:16 Wilkinson Corporate Feed Reconciliation**: `L_feed = 3.42 dB`, TX EIRP drops `52.3255 -> 48.9055 dBW`, RX NF rises `2.6652 -> 6.1292 dB` (`T_sys = 1049.37 K`)
- **QCB Crossover ($\eta_I = 0.25$ / `-6.02 dB`)**: LMR-400 coax fails beyond **`7.87 m`**; SMF-28e EO/OE (`9.0 dB` fixed loss) **never** exceeds crossover; Cryo cavity/spin memory ($T_2 = 10\text{ ms}$) maintains QCB gain past **`1560.28 km`**.
- **Rydberg Passive EW (1–40 GHz)**: `E_min = 1.477 nV_rms/cm/sqrt(Hz)`, HPM survivability margin **`+58.42 dB`** (`10^6 V/m` vs `1.2e3 V/m` GaAs LNA).

## Honest 3-Mode Mission Operating Envelope

| Mode | TRL | Range / Envelope | Target / Emitter Scope | Primary Tactical Role | Engineering Constraint |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **Mode 1: Classical 16x16 GaN AESA + LPI/Noise Waveform** | TRL 7-8 | 0.5 km - 150 km | sigma >= 1e-4 m^2 (with 10 ms CPI) | Tactical search, STAP clutter cancellation, fire-control track | 1:16 RO4350B feed incurs 3.42 dB TX loss and 6.1292 dB RX NF; vulnerable to HPM without limiter. |
| **Mode 2: Broadband Passive Rydberg-Atom EW / ESM Cueing** | TRL 5-6 | 1 km - 400+ km (R^2 one-way ESM) | Emitter-dependent (passive 1-40 GHz) | Brassboard/relevant-environment ESM cueing & HPM-immune front-end (requires TRL 7 qualification before deployment) | Sensitivity 1.477 nV_rms/cm/sqrt(Hz) (NF eq 29.2 dB) limits passive range vs cooled LNA on ultra-quiet LPI emitters. |
| **Mode 3: Microwave Quantum Illumination Coincidence (Path A / Path B)** | TRL 3-4 | Coax bench <= 7.9 m; Cryo memory <= 1.5-100 km (N_S << 1) | Low-reflectivity eta << 1 in N_B = 625 thermal photons | +4.5 to +6.0 dB QCB error-exponent gain & entanglement/noise-code DRFM spoofing rejection | Strictly obeys No-Signaling; EO/OE fiber (9 dB loss) cannot sustain QCB crossover; requires cryo spin/cavity memory above 10 m. |

## Idler Storage Efficiency & QCB Error-Exponent Budget

| Range $R$ | Delay $\tau$ ($\mu$s) | Coax $\eta_I$ | Coax QCB (dB) | Fiber $\eta_I$ | Fiber QCB (dB) | Cryo QMem $\eta_I$ | Cryo QCB (dB) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 m | 0.0667 | 1.718e-01 | -1.63 | 0.1258 | -2.98 | 0.7079 | +4.52 |
| 100 m | 0.6671 | 2.239e-08 | -70.48 | 0.1251 | -3.01 | 0.7079 | +4.52 |
| 1,000 m | 6.6713 | 1.000e-12 | -113.98 | 0.1182 | -3.25 | 0.7075 | +4.52 |
| 10,000 m | 66.7128 | 1.000e-12 | -113.98 | 0.0672 | -5.70 | 0.7032 | +4.49 |
| 100,000 m | 667.1282 | 1.000e-12 | -113.98 | 0.0002 | -30.23 | 0.6623 | +4.23 |
