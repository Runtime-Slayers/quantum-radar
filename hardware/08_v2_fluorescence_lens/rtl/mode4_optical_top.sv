// QEMWS v2.1 (Track B, WP 5A) — Mode 4 Optical Readout Top-Level Wrapper (XCZU49DR PL)
// Connects:
//   timepix3_rx_unpacker (tpx_aclk domain)
//     -> axi_stream_cdc_fifo (reused v1.0 dual-clock Gray-coded async FIFO)
//     -> fluorescence_centroid_moments (dsp_aclk 250 MHz domain)
//     -> 352-bit AXI4-Stream descriptor bus (feeds XCZU49DR ARM PS CAD matcher)

`timescale 1ns/1ps

module mode4_optical_top #(
  parameter int CDC_DEPTH = 16
) (
  // Timepix3 optical sensor clock domain
  input  logic         tpx_aclk,
  input  logic         tpx_aresetn,

  // PL DSP / ARM PS AXI-DMA clock domain (250 MHz target)
  input  logic         dsp_aclk,
  input  logic         dsp_aresetn,

  // Runtime configuration
  input  logic         cfg_gate_en,
  input  logic [13:0]  cfg_toa_min,
  input  logic [13:0]  cfg_toa_max,
  input  logic         cfg_use_tot,

  // Raw 48-bit Timepix3 pixel packet stream (tpx_aclk domain)
  input  logic [47:0]  s_axis_tpx_tdata,
  input  logic         s_axis_tpx_tvalid,
  output logic         s_axis_tpx_tready,
  input  logic         s_axis_tpx_tlast,

  // Output 352-bit frame moment descriptor stream (dsp_aclk domain)
  output logic [351:0] m_axis_desc_tdata,
  output logic         m_axis_desc_tvalid,
  input  logic         m_axis_desc_tready,
  output logic         m_axis_desc_tlast,

  // Telemetry / status flags
  output logic [31:0]  stat_accepted_cnt,
  output logic [31:0]  stat_rejected_cnt,
  output logic [15:0]  stat_frame_cnt,
  output logic         stat_fifo_almost_full,
  output logic         stat_fifo_almost_empty
);

  // Unpacker -> CDC FIFO wires (tpx_aclk domain)
  logic [31:0] unp_tdata;
  logic [0:0]  unp_tuser;
  logic        unp_tvalid;
  logic        unp_tready;
  logic        unp_tlast;

  // CDC FIFO -> Moments wires (dsp_aclk domain)
  logic [31:0] cdc_tdata;
  logic [0:0]  cdc_tuser;
  logic        cdc_tvalid;
  logic        cdc_tready;
  logic        cdc_tlast;

  timepix3_rx_unpacker u_unpacker (
    .aclk              (tpx_aclk),
    .aresetn           (tpx_aresetn),
    .cfg_gate_en       (cfg_gate_en),
    .cfg_toa_min       (cfg_toa_min),
    .cfg_toa_max       (cfg_toa_max),
    .s_axis_tdata      (s_axis_tpx_tdata),
    .s_axis_tvalid     (s_axis_tpx_tvalid),
    .s_axis_tready     (s_axis_tpx_tready),
    .s_axis_tlast      (s_axis_tpx_tlast),
    .m_axis_tdata      (unp_tdata),
    .m_axis_tuser      (unp_tuser),
    .m_axis_tvalid     (unp_tvalid),
    .m_axis_tready     (unp_tready),
    .m_axis_tlast      (unp_tlast),
    .stat_accepted_cnt (stat_accepted_cnt),
    .stat_rejected_cnt (stat_rejected_cnt),
    .stat_frame_cnt    (stat_frame_cnt)
  );

  // Reuse v1.0 dual-clock Gray-coded AXI4-Stream CDC async FIFO
  axi_stream_cdc_fifo #(
    .TDATA_WIDTH (32),
    .DEPTH       (CDC_DEPTH),
    .TUSER_WIDTH (1)
  ) u_cdc_fifo (
    .s_axis_aclk         (tpx_aclk),
    .s_axis_aresetn      (tpx_aresetn),
    .s_axis_tdata        (unp_tdata),
    .s_axis_tuser        (unp_tuser),
    .s_axis_tvalid       (unp_tvalid),
    .s_axis_tready       (unp_tready),
    .s_axis_tlast        (unp_tlast),
    .m_axis_aclk         (dsp_aclk),
    .m_axis_aresetn      (dsp_aresetn),
    .m_axis_tdata        (cdc_tdata),
    .m_axis_tuser        (cdc_tuser),
    .m_axis_tvalid       (cdc_tvalid),
    .m_axis_tready       (cdc_tready),
    .m_axis_tlast        (cdc_tlast),
    .s_axis_almost_full  (stat_fifo_almost_full),
    .m_axis_almost_empty (stat_fifo_almost_empty)
  );

  // 2-FF CDC synchronizer for cfg_use_tot into dsp_aclk domain
  logic cfg_use_tot_s1;
  logic cfg_use_tot_dsp;

  always_ff @(posedge dsp_aclk or negedge dsp_aresetn) begin
    if (!dsp_aresetn) begin
      cfg_use_tot_s1  <= 1'b0;
      cfg_use_tot_dsp <= 1'b0;
    end else begin
      cfg_use_tot_s1  <= cfg_use_tot;
      cfg_use_tot_dsp <= cfg_use_tot_s1;
    end
  end

  fluorescence_centroid_moments u_moments (
    .aclk               (dsp_aclk),
    .aresetn            (dsp_aresetn),
    .cfg_use_tot        (cfg_use_tot_dsp),
    .s_axis_tdata       (cdc_tdata),
    .s_axis_tuser       (cdc_tuser),
    .s_axis_tvalid      (cdc_tvalid),
    .s_axis_tready      (cdc_tready),
    .s_axis_tlast       (cdc_tlast),
    .m_axis_desc_tdata  (m_axis_desc_tdata),
    .m_axis_desc_tvalid (m_axis_desc_tvalid),
    .m_axis_desc_tready (m_axis_desc_tready),
    .m_axis_desc_tlast  (m_axis_desc_tlast)
  );

endmodule
