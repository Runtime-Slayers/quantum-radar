# Stage S0: Honest Quantum Microwave Source Trade-Off Matrix (Path A vs Path B)

## 1. Fundamental Physics Constraints (Non-Negotiable)
- **No-Signaling Compliance**: Local target boundary interaction ($\Phi_S$) acts strictly on the outgoing signal mode $S$. Because $\text{Tr}_S[(\Phi_S \otimes \mathcal{I}_I)\rho_{SI}] = \text{Tr}_S(\rho_{SI}) = \rho_I$, **zero information can be extracted from the local idler alone**. All detection requires joint signal-idler correlation (OPA / Phase-Conjugate Receiver / QTNSD correlator) on returning signal photons subject to two-way $R^4$ path loss.
- **Thermal Noise Floor ($10\text{ GHz}, 300\text{ K}$)**: Exact Bose–Einstein occupancy $N_B = 624.21\text{ photons/mode}$.
- **Quantum Illumination Advantage**: $+6.02\text{ dB}$ ($4\times$) error-exponent gain ($\xi_{\text{QCB}} \approx \kappa N_S / N_B$ vs. $\xi_{\text{class}} \approx \kappa N_S / (4N_B)$) holds in the $N_B \gg 1, N_S \ll 1$ regime when joint phase-sensitive measurement is performed.
- **Hybrid Cued Architecture**: Because room-temperature Diamond-NV microwave pair flux is $\sim 0.93\text{ nW}$ ($1.4 \times 10^{11}\text{ pairs/s} \times h \cdot 10\text{ GHz}$), **pure quantum illumination cannot close a 50 km radar link alone**. QEMWS pairs a **TRL 6–8 100 W avg / 400 W peak X-band GaN AESA** (256 elements, $28.5\text{ dBi}$) for long-range search/track with **TRL 3–4 quantum-correlated illumination/discrimination** for LPI cued target verification and electronic-countermeasure resilience.

## 2. Path A vs Path B Comparison Matrix

| Metric | Path A: Room-Temp 300 K Diamond-NV (Selected for Pod) | Path B: Compact Closed-Cycle Cryocooler + JPA/TWPA |
|---|---|---|
| Operating Temp | $300\text{ K}$ (ambient / liquid-cooled cold plate) | $4.0\text{ K}$ pulse-tube + $50\text{ mK}$ ADR stage |
| Tuning / Bias | $D = 2.87\text{ GHz}$, $B_0 = 0.2544\text{ T}$ SmCo + Helmholtz trim | Superconducting Josephson junction flux bias |
| Optical / Cryo Pump | $532\text{ nm}$ diode ($50\text{ W}$ opt / $140\text{ W}$ elec) | Stirling/pulse-tube compressor ($450\text{ W}$ elec) |
| Cavity Thermal Photons $N_B$ | $624.21$ photons/mode | $4.0 \times 10^{-5}$ photons/mode |
| Cooldown / Readiness | Instantaneous ($< 5\text{ s}$ laser/PLL lock) | $\sim 30\text{ min}$ cold-start |
| Front-End Mass Delta | $+4.2\text{ kg}$ (SmCo/mu-metal + optical bench) | $+27.0\text{ kg}$ (exceeds $72\text{ kg}$ pod margin) |
| Subsystem TRL | RF/FPGA: **TRL 6–8**; NV-MW quantum link: **TRL 3–4** | Cryocooler: **TRL 7**; 10 GHz JPA/TWPA+ADR: **TRL 3** |
| Platform Suitability | Tactical Fighter Pod, AEW&C, Land 8×8, Naval Mast, Sub Mast | Fixed ground station or large surface combatant deckhouse only |
