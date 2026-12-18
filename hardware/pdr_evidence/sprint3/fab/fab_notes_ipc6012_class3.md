# QEMWS 12-Layer SOSA / OpenVPX PCB Fabrication Notes (IPC-6012 Class 3)

1. **Standards Compliance:** Fabricate & inspect strictly to **IPC-6012E Class 3** (Military/Defense high-reliability annular ring >= 0.05 mm external / 0.025 mm internal, minimum plating thickness 25 um copper in barrels).
2. **Hybrid Asymmetric-Symmetrical Stackup (2.318 mm total):**
   - Outer L1–L2 & L11–L12 dielectrics: **Rogers RO4350B 10 mil (0.254 mm)**, er = 3.66, tan_d = 0.0037 (matching Sprint 2/3 EM impedance).
   - Inner digital/power core L2–L11: **Isola FR408HR**, er = 3.68, tan_d = 0.0092, 2.0 oz (0.070 mm) copper on L6/L7 power planes.
3. **Controlled Impedance Coupons:**
   - L1/L12 Single-Ended CPWG RF: **50.0 Ohm +/- 5%** (0.523 mm trace over L2/L11 GND, stitched via fence <= 1.25 mm pitch).
   - L5/L8 Differential Stripline: **100.0 Ohm +/- 7%** (0.125 mm trace / 0.150 mm gap).
4. **Surface Finish & Solder Mask:** **ENIG** (2–5 uin Au over 120–240 uin Ni). Solder-mask keepout (bare copper/ENIG) over L1 X-band Wilkinson & CPWG segments using **Taiyo PSR-4000 LPI**.
5. **Via Plugging:** Thermal & via-in-pad GND/PWR vias filled with non-conductive epoxy and planarized (**IPC-4761 Type VII**).
6. **Mechanical Interface:** VITA 65 / SOSA 3U OpenVPX (160.0 x 100.0 mm +/- 0.13 mm) with 4.5 mm top/bottom unmasked wedge-lock thermal rails (VITA 48.2).
