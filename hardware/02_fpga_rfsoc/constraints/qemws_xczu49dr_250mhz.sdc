# QEMWS Sprint 2B Timing Constraints — Xilinx Zynq UltraScale+ XCZU49DR-2FFVF1760I
# Target: 250.0 MHz PL DSP Fabric Clock + 500.0 MHz RFDC Tile Clock (Asynchronous CDC)

create_clock -name rfdc_aclk -period 2.000 [get_ports rfdc_aclk]
create_clock -name pl_aclk   -period 4.000 [get_ports pl_aclk]

# Asynchronous clock groups across Gray-coded axi_stream_cdc_fifo
set_clock_groups -asynchronous -group [get_clocks rfdc_aclk] -group [get_clocks pl_aclk]

# Clock uncertainty (MMCM jitter + OCV margin @ -2 speed grade)
set_clock_uncertainty 0.150 [get_clocks pl_aclk]
set_clock_uncertainty 0.120 [get_clocks rfdc_aclk]

# I/O budget
set_input_delay  -clock pl_aclk   0.500 [get_ports {cfg_* axil_* s_axis_idler_*}]
set_output_delay -clock pl_aclk   0.500 [get_ports {m_axis_* ibit_active pbit_done cbit_error cfar_det_pulse}]
set_input_delay  -clock rfdc_aclk 0.350 [get_ports {s_axis_rfdc_*}]
set_output_delay -clock rfdc_aclk 0.350 [get_ports {s_axis_rfdc_tready fifo_almost_full}]

set_false_path -from [get_ports {rfdc_aresetn pl_aresetn}]
