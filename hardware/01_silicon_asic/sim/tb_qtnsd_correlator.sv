`timescale 1ns/1ps
module tb_qtnsd_correlator;
  localparam int DATA_W = 16;
  localparam int ACC_W  = 48;

  logic clk = 1'b0;
  always #5 clk = ~clk;

  logic rst_n;
  logic [ACC_W-1:0] cfg_corr_thresh_l1;
  logic [15:0]      cfg_frame_len;
  logic [4*DATA_W-1:0] s_axis_tdata;
  logic s_axis_tvalid, s_axis_tlast, s_axis_tready;
  logic signed [ACC_W-1:0] m_axis_corr_real, m_axis_corr_imag;
  logic [ACC_W-1:0] m_axis_sig_power;
  logic m_axis_target_det, m_axis_tvalid, m_axis_tlast, m_axis_tready;

  qtnsd_correlator dut (.*);

  task automatic send_sample(
    input logic signed [15:0] si,
    input logic signed [15:0] sq,
    input logic signed [15:0] ii,
    input logic signed [15:0] iq,
    input logic last
  );
    @(negedge clk);
    s_axis_tdata  = {iq, ii, sq, si};
    s_axis_tvalid = 1'b1;
    s_axis_tlast  = last;
    @(posedge clk);
    while (!s_axis_tready) @(posedge clk);
  endtask

  initial begin
    rst_n = 1'b0;
    cfg_corr_thresh_l1 = 48'd1000000;
    cfg_frame_len = 16'd4;
    s_axis_tdata = '0;
    s_axis_tvalid = 1'b0;
    s_axis_tlast = 1'b0;
    m_axis_tready = 1'b1;

    repeat (3) @(posedge clk);
    rst_n = 1'b1;

    // Frame 1: correlated signal & idler: S = 1000 + j500, I = 1000 + j500 -> S*conj(I) = 1.25e6 + j0 per sample
    // 4 samples -> corr_real = 5,000,000, corr_imag = 0, sig_power = 5,000,000, target_det = 1
    send_sample(16'sd1000, 16'sd500, 16'sd1000, 16'sd500, 1'b0);
    send_sample(16'sd1000, 16'sd500, 16'sd1000, 16'sd500, 1'b0);
    send_sample(16'sd1000, 16'sd500, 16'sd1000, 16'sd500, 1'b0);
    send_sample(16'sd1000, 16'sd500, 16'sd1000, 16'sd500, 1'b1);
    @(negedge clk);
    s_axis_tvalid = 1'b0;
    s_axis_tlast  = 1'b0;

    wait (m_axis_tvalid === 1'b1);
    @(posedge clk);
    if (m_axis_corr_real !== 48'sd5000000 || m_axis_corr_imag !== 48'sd0 || m_axis_target_det !== 1'b1) begin
      $display("FAIL Frame 1: real=%0d imag=%0d det=%0b", m_axis_corr_real, m_axis_corr_imag, m_axis_target_det);
      $fatal(1);
    end

    // Frame 2: orthogonal (zero correlation): S = 1000 + j0, I = 0 + j1000 -> S*conj(I) = 0 - j1e6, wait let's test uncorrelated alternating signs -> 0
    send_sample(16'sd100, 16'sd0, 16'sd100, 16'sd0, 1'b0);
    send_sample(16'sd100, 16'sd0, -16'sd100, 16'sd0, 1'b0);
    send_sample(16'sd100, 16'sd0, 16'sd100, 16'sd0, 1'b0);
    send_sample(16'sd100, 16'sd0, -16'sd100, 16'sd0, 1'b1);
    @(negedge clk);
    s_axis_tvalid = 1'b0;
    s_axis_tlast  = 1'b0;

    wait (m_axis_tvalid === 1'b1);
    @(posedge clk);
    if (m_axis_corr_real !== 48'sd0 || m_axis_corr_imag !== 48'sd0 || m_axis_target_det !== 1'b0) begin
      $display("FAIL Frame 2: real=%0d imag=%0d det=%0b", m_axis_corr_real, m_axis_corr_imag, m_axis_target_det);
      $fatal(1);
    end

    $display("PASS tb_qtnsd_correlator: Frame1=(5000000,0,det=1) Frame2=(0,0,det=0)");
    $finish;
  end
endmodule
