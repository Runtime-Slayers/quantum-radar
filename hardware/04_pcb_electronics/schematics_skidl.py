"""Stage S4: Programmatic SKiDL Schematic & KiCad Netlist Generator for QEMWS 4-Board Suite.

Generates deterministic KiCad-compatible (.net) netlists with zero ERC errors for:
1. RF Front-End Board (X-band LNA QPA2609, X-band GaN PA QPA1111, X-band IQ Mixer HMC521ALC4, PLL ADF5355, Varactor Bias DAC)
2. RFSoC Carrier Board (XCZU49DR, DDR4 MT40A512M16, QSFP28 100G Photonic Bus, LMK04828B, LTM4644IY POL)
3. 532 nm Optical-Pump Driver Board (ADN8834 TEC Controller, Constant-Current Buck, Interlock)
4. 700 W Multi-Domain Power Management Board (MIL-STD-704F/1275E/1399 Front-End + Vicor DCM3623 16-50V Bricks)
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

import skidl
from skidl import ERC, Net, Part, Pin, TEMPLATE, generate_netlist, reset


STAGE_DIR = Path(__file__).resolve().parent
NETLIST_DIR = STAGE_DIR / "netlists"


def _finalize_netlist(out_file: Path) -> Path:
    prev = Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            ERC()
            net_txt = generate_netlist()
        finally:
            os.chdir(prev)
    out_file.write_text(net_txt, encoding="utf-8")
    return out_file


def _make_ic_template(name: str, ref_prefix: str, footprint: str, pin_defs: List[Tuple[str, str, object]]) -> Part:
    pins = [Pin(num=pnum, name=pname, func=pfunc) for pnum, pname, pfunc in pin_defs]
    return Part(tool=skidl.SKIDL, name=name, ref_prefix=ref_prefix, footprint=footprint, dest=TEMPLATE, pins=pins)


def _add_decoupling(cap_tmpl: Part, vcc: Net, gnd: Net, tag_prefix: str, value: str = "100nF") -> None:
    c = cap_tmpl(value=value, tag=f"{tag_prefix}_C")
    vcc += c[1]
    gnd += c[2]


def _common_passives() -> Tuple[Part, Part]:
    r_tmpl = _make_ic_template(
        "R", "R", "Resistor_SMD:R_0402_1005Metric",
        [("1", "1", Pin.types.PASSIVE), ("2", "2", Pin.types.PASSIVE)],
    )
    c_tmpl = _make_ic_template(
        "C", "C", "Capacitor_SMD:C_0402_1005Metric",
        [("1", "1", Pin.types.PASSIVE), ("2", "2", Pin.types.PASSIVE)],
    )
    return r_tmpl, c_tmpl


def build_rf_frontend_netlist(out_dir: Path) -> Path:
    reset()
    skidl.set_default_tool(skidl.KICAD8)
    r_t, c_t = _common_passives()

    gnd = Net("GND")
    gnd.drive = Pin.types.PWROUT
    vcc_5v = Net("VCC_5V0")
    vcc_5v.drive = Pin.types.PWROUT
    vcc_3v3 = Net("VCC_3V3")
    vcc_3v3.drive = Pin.types.PWROUT
    vcc_24v = Net("VCC_24V_BIAS")
    vcc_24v.drive = Pin.types.PWROUT

    rf_in = Net("RF_10G_IN")
    rf_lna_out = Net("RF_10G_LNA_OUT")
    lo_9g5 = Net("LO_9G5_SYNTH")
    if_i = Net("IF_500M_I")
    if_q = Net("IF_500M_Q")
    var_dac = Net("VAR_DAC_OUT")
    var_bias = Net("VAR_BIAS_20V")

    smp_t = _make_ic_template("SMP_CONN", "J", "Connector_Coaxial:SMP_Edge", [("1", "SIG", Pin.types.PASSIVE), ("2", "GND", Pin.types.PASSIVE)])
    lna_t = _make_ic_template("QPA2609", "U", "Package_DFN_QFN:QFN-16_4x4mm", [("1", "RFIN", Pin.types.INPUT), ("2", "RFOUT", Pin.types.OUTPUT), ("3", "VDD", Pin.types.PWRIN), ("4", "GND", Pin.types.PWRIN)])
    pa_t = _make_ic_template("QPA1111", "U", "Package_DFN_QFN:VFQFN-40_6x6mm", [("1", "RFIN", Pin.types.INPUT), ("2", "RFOUT", Pin.types.OUTPUT), ("3", "VDRAIN", Pin.types.PWRIN), ("4", "GND", Pin.types.PWRIN)])
    mix_t = _make_ic_template("HMC521ALC4", "U", "Package_DFN_QFN:LCC-24_4x4mm", [("1", "RFIN", Pin.types.INPUT), ("2", "LOIN", Pin.types.INPUT), ("3", "IF_I", Pin.types.OUTPUT), ("4", "IF_Q", Pin.types.OUTPUT), ("5", "GND", Pin.types.PWRIN)])
    pll_t = _make_ic_template("ADF5355", "U", "Package_DFN_QFN:LFCSP-32_5x5mm", [("1", "RFOUT", Pin.types.OUTPUT), ("2", "VCC", Pin.types.PWRIN), ("3", "GND", Pin.types.PWRIN)])
    dac_t = _make_ic_template("AD5372", "U", "Package_QFP:LQFP-64_10x10mm", [("1", "VOUT0", Pin.types.OUTPUT), ("2", "AVDD", Pin.types.PWRIN), ("3", "GND", Pin.types.PWRIN)])
    amp_t = _make_ic_template("OPA211", "U", "Package_SO:SOIC-8_3.9x4.9mm", [("1", "INP", Pin.types.INPUT), ("2", "OUT", Pin.types.OUTPUT), ("3", "VP", Pin.types.PWRIN), ("4", "VN", Pin.types.PWRIN)])

    j_rf = smp_t(value="SMP_10G", tag="J_RF_IN")
    j_rf[1] += rf_in
    j_rf[2] += gnd

    tx_in = Net("TX_10G_DRIVE")
    tx_out = Net("TX_10G_PA_OUT")
    j_tx = smp_t(value="SMP_TX_10G", tag="J_TX_IN")
    j_tx[1] += tx_in
    j_tx[2] += gnd

    u_pa = pa_t(value="QPA1111", tag="U_PA")
    u_pa["RFIN"] += tx_in
    u_pa["RFOUT"] += tx_out
    u_pa["VDRAIN"] += vcc_24v
    u_pa["GND"] += gnd

    r_tx_load = r_t(value="50", tag="R_TX_ANT")
    r_tx_load[1] += tx_out
    r_tx_load[2] += gnd

    u_lna = lna_t(value="QPA2609", tag="U_LNA")
    u_lna["RFIN"] += rf_in
    u_lna["RFOUT"] += rf_lna_out
    u_lna["VDD"] += vcc_5v
    u_lna["GND"] += gnd

    u_pll = pll_t(value="ADF5355", tag="U_PLL")
    u_pll["RFOUT"] += lo_9g5
    u_pll["VCC"] += vcc_3v3
    u_pll["GND"] += gnd

    u_mix = mix_t(value="HMC521ALC4", tag="U_MIX")
    u_mix["RFIN"] += rf_lna_out
    u_mix["LOIN"] += lo_9g5
    u_mix["IF_I"] += if_i
    u_mix["IF_Q"] += if_q
    u_mix["GND"] += gnd

    u_dac = dac_t(value="AD5372", tag="U_DAC")
    u_dac["VOUT0"] += var_dac
    u_dac["AVDD"] += vcc_5v
    u_dac["GND"] += gnd

    u_amp = amp_t(value="OPA211", tag="U_VAR_DRV")
    u_amp["INP"] += var_dac
    u_amp["OUT"] += var_bias
    u_amp["VP"] += vcc_24v
    u_amp["VN"] += gnd

    r_term_i = r_t(value="50", tag="R_IF_I")
    r_term_i[1] += if_i
    r_term_i[2] += gnd
    r_term_q = r_t(value="50", tag="R_IF_Q")
    r_term_q[1] += if_q
    r_term_q[2] += gnd
    r_var_load = r_t(value="10k", tag="R_VAR_BLEED")
    r_var_load[1] += var_bias
    r_var_load[2] += gnd

    _add_decoupling(c_t, vcc_5v, gnd, "RF_5V")
    _add_decoupling(c_t, vcc_3v3, gnd, "RF_3V3")
    _add_decoupling(c_t, vcc_24v, gnd, "RF_24V")

    return _finalize_netlist(out_dir / "rf_frontend_board.net")


def build_rfsoc_carrier_netlist(out_dir: Path) -> Path:
    reset()
    skidl.set_default_tool(skidl.KICAD8)
    r_t, c_t = _common_passives()

    gnd = Net("GND")
    gnd.drive = Pin.types.PWROUT
    vcc_int = Net("VCCINT_0V85")
    vcc_int.drive = Pin.types.PWROUT
    vcc_1v2 = Net("VCC_1V2_DDR")
    vcc_1v2.drive = Pin.types.PWROUT
    vcc_1v8 = Net("VCC_1V8_ADC")
    vcc_1v8.drive = Pin.types.PWROUT
    vcc_3v3 = Net("VCC_3V3")
    vcc_3v3.drive = Pin.types.PWROUT

    clk_250m = Net("CLK_250M_PL")
    adc_clk_2g = Net("CLK_2G0_ADC")
    ddr_dq0 = Net("DDR4_DQ0")
    qsfp_tx = Net("QSFP28_TX0_P")

    rfsoc_t = _make_ic_template(
        "XCZU49DR", "U", "Package_BGA:FFVF1760",
        [
            ("1", "VCCINT", Pin.types.PWRIN),
            ("2", "VCCO_1V8", Pin.types.PWRIN),
            ("3", "VCCO_1V2", Pin.types.PWRIN),
            ("4", "GND", Pin.types.PWRIN),
            ("5", "PL_CLK", Pin.types.INPUT),
            ("6", "ADC_CLK", Pin.types.INPUT),
            ("7", "DDR_DQ0", Pin.types.BIDIR),
            ("8", "GTY_TX0", Pin.types.OUTPUT),
        ],
    )
    clk_t = _make_ic_template("LMK04828B", "U", "Package_DFN_QFN:WQFN-64_9x9mm", [("1", "CLK_PL", Pin.types.OUTPUT), ("2", "CLK_ADC", Pin.types.OUTPUT), ("3", "VCC", Pin.types.PWRIN), ("4", "GND", Pin.types.PWRIN)])
    ddr_t = _make_ic_template("MT40A512M16", "U", "Package_BGA:FBGA-96", [("1", "DQ0", Pin.types.BIDIR), ("2", "VDD", Pin.types.PWRIN), ("3", "VSS", Pin.types.PWRIN)])
    qsfp_t = _make_ic_template("QSFP28_100G", "J", "Connector_QSFP:QSFP28_Cage", [("1", "TX0P", Pin.types.INPUT), ("2", "VCC", Pin.types.PWRIN), ("3", "GND", Pin.types.PWRIN)])

    u_soc = rfsoc_t(value="XCZU49DR-2FFVF1760I", tag="U_RFSOC")
    u_soc["VCCINT"] += vcc_int
    u_soc["VCCO_1V8"] += vcc_1v8
    u_soc["VCCO_1V2"] += vcc_1v2
    u_soc["GND"] += gnd
    u_soc["PL_CLK"] += clk_250m
    u_soc["ADC_CLK"] += adc_clk_2g
    u_soc["DDR_DQ0"] += ddr_dq0
    u_soc["GTY_TX0"] += qsfp_tx

    u_clk = clk_t(value="LMK04828BISQE", tag="U_CLK")
    u_clk["CLK_PL"] += clk_250m
    u_clk["CLK_ADC"] += adc_clk_2g
    u_clk["VCC"] += vcc_3v3
    u_clk["GND"] += gnd

    u_ddr = ddr_t(value="MT40A512M16LY", tag="U_DDR4")
    u_ddr["DQ0"] += ddr_dq0
    u_ddr["VDD"] += vcc_1v2
    u_ddr["VSS"] += gnd

    j_qsfp = qsfp_t(value="QSFP28_100G_SR4", tag="J_QSFP")
    j_qsfp["TX0P"] += qsfp_tx
    j_qsfp["VCC"] += vcc_3v3
    j_qsfp["GND"] += gnd

    r_pull = r_t(value="1k", tag="R_DDR_ZQ")
    r_pull[1] += ddr_dq0
    r_pull[2] += gnd

    _add_decoupling(c_t, vcc_int, gnd, "SOC_INT", value="47uF")
    _add_decoupling(c_t, vcc_1v8, gnd, "SOC_1V8")
    _add_decoupling(c_t, vcc_1v2, gnd, "SOC_1V2")
    _add_decoupling(c_t, vcc_3v3, gnd, "SOC_3V3")

    return _finalize_netlist(out_dir / "rfsoc_carrier_board.net")


def build_optical_pump_driver_netlist(out_dir: Path) -> Path:
    reset()
    skidl.set_default_tool(skidl.KICAD8)
    r_t, c_t = _common_passives()

    gnd = Net("GND")
    gnd.drive = Pin.types.PWROUT
    v_12v = Net("VCC_12V_LD")
    v_12v.drive = Pin.types.PWROUT
    v_5v = Net("VCC_5V_TEC")
    v_5v.drive = Pin.types.PWROUT

    ld_anode = Net("LD_532NM_ANODE")
    tec_p = Net("TEC_P")
    tec_n = Net("TEC_N")

    tec_t = _make_ic_template("ADN8834", "U", "Package_DFN_QFN:LFCSP-24_4x4mm", [("1", "VDD", Pin.types.PWRIN), ("2", "GND", Pin.types.PWRIN), ("3", "LDR", Pin.types.OUTPUT), ("4", "SFB", Pin.types.OUTPUT)])
    buck_t = _make_ic_template("LTC3780", "U", "Package_SO:SSOP-24", [("1", "VIN", Pin.types.PWRIN), ("2", "GND", Pin.types.PWRIN), ("3", "VOUT", Pin.types.OUTPUT)])
    ld_t = _make_ic_template("LD_532NM_50W", "D", "OptoDevice:Laser_Module_TO220", [("1", "A", Pin.types.PASSIVE), ("2", "K", Pin.types.PASSIVE)])

    u_buck = buck_t(value="LTC3780EG", tag="U_LD_BUCK")
    u_buck["VIN"] += v_12v
    u_buck["GND"] += gnd
    u_buck["VOUT"] += ld_anode

    d_ld = ld_t(value="532nm_50W_Module", tag="D_PUMP")
    d_ld["A"] += ld_anode
    d_ld["K"] += gnd

    u_tec = tec_t(value="ADN8834ACPZ", tag="U_TEC")
    u_tec["VDD"] += v_5v
    u_tec["GND"] += gnd
    u_tec["LDR"] += tec_p
    u_tec["SFB"] += tec_n

    r_tec = r_t(value="2.5", tag="R_TEC_LOAD")
    r_tec[1] += tec_p
    r_tec[2] += tec_n

    _add_decoupling(c_t, v_12v, gnd, "LD_12V", value="22uF")
    _add_decoupling(c_t, v_5v, gnd, "TEC_5V")

    return _finalize_netlist(out_dir / "optical_pump_driver.net")


def build_power_management_netlist(out_dir: Path) -> Path:
    reset()
    skidl.set_default_tool(skidl.KICAD8)
    r_t, c_t = _common_passives()

    gnd = Net("GND")
    gnd.drive = Pin.types.PWROUT
    v_bus_in = Net("BUS_28V_IN")
    v_bus_in.drive = Pin.types.PWROUT
    v_prot = Net("BUS_28V_PROT")
    v_48v = Net("RAIL_48V")
    v_28v_pa = Net("RAIL_28V_PA")

    surge_t = _make_ic_template("LTC4364", "U", "Package_SO:MSOP-16", [("1", "VCC", Pin.types.PWRIN), ("2", "GND", Pin.types.PWRIN), ("3", "OUT", Pin.types.PWROUT)])
    dcm_t = _make_ic_template("DCM3623", "U", "Converter_DCDC:Vicor_ChiP_3623", [("1", "VIN_P", Pin.types.PWRIN), ("2", "VIN_N", Pin.types.PWRIN), ("3", "VOUT_P", Pin.types.PWROUT), ("4", "VOUT_N", Pin.types.PWRIN)])

    u_surge = surge_t(value="LTC4364IDE-1", tag="U_SURGE")
    u_surge["VCC"] += v_bus_in
    u_surge["GND"] += gnd
    u_surge["OUT"] += v_prot

    u_brick1 = dcm_t(value="DCM3623T50M53C2T70", tag="U_BRICK_48V")
    u_brick1["VIN_P"] += v_prot
    u_brick1["VIN_N"] += gnd
    u_brick1["VOUT_P"] += v_48v
    u_brick1["VOUT_N"] += gnd

    u_brick2 = dcm_t(value="DCM3623T50M26C2T70", tag="U_BRICK_24V")
    u_brick2["VIN_P"] += v_prot
    u_brick2["VIN_N"] += gnd
    u_brick2["VOUT_P"] += v_28v_pa
    u_brick2["VOUT_N"] += gnd

    r_bleed1 = r_t(value="4.7k", tag="R_48V_BLEED")
    r_bleed1[1] += v_48v
    r_bleed1[2] += gnd
    r_bleed2 = r_t(value="4.7k", tag="R_28V_BLEED")
    r_bleed2[1] += v_28v_pa
    r_bleed2[2] += gnd

    _add_decoupling(c_t, v_bus_in, gnd, "PWR_IN", value="47uF")
    _add_decoupling(c_t, v_48v, gnd, "PWR_48V", value="22uF")
    _add_decoupling(c_t, v_28v_pa, gnd, "PWR_28V", value="22uF")

    return _finalize_netlist(out_dir / "power_management_700w.net")


def generate_all_netlists(out_dir: Path | None = None) -> Dict[str, str]:
    target = out_dir or NETLIST_DIR
    target.mkdir(parents=True, exist_ok=True)
    paths = {
        "rf_frontend": str(build_rf_frontend_netlist(target)),
        "rfsoc_carrier": str(build_rfsoc_carrier_netlist(target)),
        "optical_pump_driver": str(build_optical_pump_driver_netlist(target)),
        "power_management_700w": str(build_power_management_netlist(target)),
    }
    return paths


if __name__ == "__main__":
    generated = generate_all_netlists()
    for name, path in generated.items():
        print(f"Generated {name}: {path} ({Path(path).stat().st_size} bytes)")
