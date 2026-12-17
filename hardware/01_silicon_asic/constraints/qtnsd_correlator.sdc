# QEMWS Stage S1: QTNSD Correlator ASIC Timing Constraints (100 MHz Sky130 / 250 MHz Nominal)
create_clock -name clk -period 10.000 [get_ports {clk}]
set_clock_uncertainty 0.250 [get_clocks {clk}]
set_input_delay  -clock clk -max 2.000 [all_inputs]
set_input_delay  -clock clk -min 0.500 [all_inputs]
set_output_delay -clock clk -max 2.000 [all_outputs]
set_output_delay -clock clk -min 0.500 [all_outputs]
set_false_path -from [get_ports {rst_n}]
