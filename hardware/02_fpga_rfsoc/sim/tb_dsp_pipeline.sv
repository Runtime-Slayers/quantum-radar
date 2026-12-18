`timescale 1ns/1ps
module tb_dsp_pipeline;
  logic clk = 1'b0;
  always #2 clk = ~clk; // 250 MHz

  logic rst_n;

  // 1. Beamformer (16-ch instance for fast bit-exact test + 256-ch linted separately)
  localparam int N_CH = 16;
  logic bf_in_valid, bf_out_valid;
  logic signed [N_CH*16-1:0] bf_in_i, bf_in_q, bf_w_i, bf_w_q;
  logic signed [39:0] bf_out_i, bf_out_q;

  beamformer_256ch #(.N_CH(N_CH)) u_bf (
    .clk(clk), .rst_n(rst_n), .in_valid(bf_in_valid),
    .in_i(bf_in_i), .in_q(bf_in_q), .w_i(bf_w_i), .w_q(bf_w_q),
    .out_valid(bf_out_valid), .out_i(bf_out_i), .out_q(bf_out_q)
  );

  // 2. Polyphase Channelizer
  logic pc_in_valid, pc_out_valid;
  logic signed [15:0] pc_in_i, pc_in_q;
  logic signed [35:0] ch0_i, ch0_q, ch1_i, ch1_q, ch2_i, ch2_q, ch3_i, ch3_q;

  polyphase_channelizer u_pc (
    .clk(clk), .rst_n(rst_n), .in_valid(pc_in_valid),
    .in_i(pc_in_i), .in_q(pc_in_q), .out_valid(pc_out_valid),
    .ch0_i(ch0_i), .ch0_q(ch0_q), .ch1_i(ch1_i), .ch1_q(ch1_q),
    .ch2_i(ch2_i), .ch2_q(ch2_q), .ch3_i(ch3_i), .ch3_q(ch3_q)
  );

  // 3. CFAR Detector (CA-CFAR & OS-CFAR) + EKF Tracker Interface
  logic cfar_in_valid, cfar_out_valid, cfar_det, cfar_os_mode;
  logic [31:0] cfar_in_pwr, cfar_cut_pwr;
  logic [39:0] cfar_noise_sum;

  cfar_detector u_cfar (
    .clk(clk), .rst_n(rst_n), .in_valid(cfar_in_valid),
    .in_power(cfar_in_pwr), .cfg_alpha_q4(16'd48),
    .cfg_os_mode(cfar_os_mode), .cfg_os_rank(4'd5),
    .out_valid(cfar_out_valid), .det_flag(cfar_det),
    .cut_power(cfar_cut_pwr), .noise_sum_out(cfar_noise_sum)
  );

  logic [127:0] ekf_tdata;
  logic ekf_tvalid, ekf_tlast;
  ekf_tracker_if u_ekf (
    .clk(clk), .rst_n(rst_n),
    .det_valid(cfar_out_valid), .cfar_det(cfar_det), .qtnsd_det(1'b1),
    .range_bin(16'd42), .doppler_bin(16'sd7),
    .az_q8(16'sd2560), .el_q8(-16'sd512), .snr_q16(32'd1048576),
    .m_axis_tdata(ekf_tdata), .m_axis_tvalid(ekf_tvalid), .m_axis_tlast(ekf_tlast),
    .m_axis_tready(1'b1)
  );

  integer i;
  initial begin
    rst_n = 1'b0;
    bf_in_valid = 1'b0;
    pc_in_valid = 1'b0;
    cfar_in_valid = 1'b0;
    cfar_os_mode = 1'b0;
    bf_in_i = '0; bf_in_q = '0; bf_w_i = '0; bf_w_q = '0;
    pc_in_i = '0; pc_in_q = '0; cfar_in_pwr = '0;
    repeat (3) @(posedge clk);
    rst_n = 1'b1;

    // Drive Beamformer: ch k has x = (10+k) + j*(2), w = 3 + j*1
    @(negedge clk);
    for (i = 0; i < N_CH; i = i + 1) begin
      bf_in_i[i*16 +: 16] = 16'sd10 + i[15:0];
      bf_in_q[i*16 +: 16] = 16'sd2;
      bf_w_i[i*16 +: 16]  = 16'sd3;
      bf_w_q[i*16 +: 16]  = 16'sd1;
    end
    bf_in_valid = 1'b1;
    @(posedge clk);
    @(negedge clk);
    bf_in_valid = 1'b0;
    wait (bf_out_valid === 1'b1);
    @(posedge clk);
    $display("BF_OUT:%0d,%0d", bf_out_i, bf_out_q);

    // Drive Polyphase Channelizer: 8 DC samples = 100 + j*50
    for (i = 0; i < 8; i = i + 1) begin
      @(negedge clk);
      pc_in_valid = 1'b1;
      pc_in_i = 16'sd100;
      pc_in_q = 16'sd50;
      @(posedge clk);
      if (pc_out_valid) begin
        $display("PC_OUT:%0d,%0d,%0d,%0d", ch0_i, ch0_q, ch1_i, ch1_q);
      end
    end
    @(negedge clk);
    pc_in_valid = 1'b0;
    repeat (2) begin
      @(posedge clk);
      if (pc_out_valid) begin
        $display("PC_OUT:%0d,%0d,%0d,%0d", ch0_i, ch0_q, ch1_i, ch1_q);
      end
    end

    // Drive CA-CFAR: 15 range bins with noise=100 and spike=1000 at bin 6
    cfar_os_mode = 1'b0;
    for (i = 0; i < 15; i = i + 1) begin
      @(negedge clk);
      cfar_in_valid = 1'b1;
      cfar_in_pwr = (i == 6) ? 32'd1000 : 32'd100;
      @(posedge clk);
      if (cfar_out_valid) begin
        $display("CFAR_OUT:%0d,%0d,%0d", cfar_cut_pwr, cfar_noise_sum, cfar_det);
      end
    end
    @(negedge clk);
    cfar_in_valid = 1'b0;
    repeat (9) begin
      @(posedge clk);
      if (cfar_out_valid) begin
        $display("CFAR_OUT:%0d,%0d,%0d", cfar_cut_pwr, cfar_noise_sum, cfar_det);
      end
      if (ekf_tvalid) begin
        $display("EKF_PKT:%032h", ekf_tdata);
      end
    end

    // Reset CFAR & test OS-CFAR with strong interferer (5000 at bin 2) masking bin 6 (1000) in CA-CFAR
    @(negedge clk);
    rst_n = 1'b0;
    cfar_os_mode = 1'b1;
    repeat (2) @(posedge clk);
    rst_n = 1'b1;
    for (i = 0; i < 15; i = i + 1) begin
      @(negedge clk);
      cfar_in_valid = 1'b1;
      cfar_in_pwr = (i == 2) ? 32'd5000 : ((i == 6) ? 32'd1000 : 32'd100);
      @(posedge clk);
      if (cfar_out_valid) begin
        $display("OSCFAR_OUT:%0d,%0d,%0d", cfar_cut_pwr, cfar_noise_sum, cfar_det);
      end
    end
    @(negedge clk);
    cfar_in_valid = 1'b0;
    repeat (9) begin
      @(posedge clk);
      if (cfar_out_valid) begin
        $display("OSCFAR_OUT:%0d,%0d,%0d", cfar_cut_pwr, cfar_noise_sum, cfar_det);
      end
    end

    $display("PASS_TB_DSP");
    $finish;
  end
endmodule
