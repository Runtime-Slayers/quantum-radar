// QEMWS Sprint 2B: Integrated XCZU49DR RFSoC Processing Wrapper
// Chain: rfdc_bit_loopback_if (500 MHz) -> axi_stream_cdc_fifo (500->250 MHz)
//        -> polyphase_channelizer + parallel qtnsd_correlator tap
//        -> beamformer_256ch -> pipelined cfar_detector -> ekf_tracker_if -> Output Skid FIFO
// Full AXI4-Stream tvalid/tready backpressure safety (zero sample drops or duplication).

module rfsoc_top_wrapper #(
  parameter int N_CH            = 256, // 256 for XCZU49DR synthesis closure; 16/256 supported in sim
  parameter int AXIL_ADDR_WIDTH = 12,
  parameter int AXIL_DATA_WIDTH = 32
) (
  // RF-ADC / RFDC clock domain (500 MHz)
  input  logic                         rfdc_aclk,
  input  logic                         rfdc_aresetn,
  input  logic [127:0]                 s_axis_rfdc_tdata, // 4 x 32b {Q[15:0], I[15:0]}
  input  logic                         s_axis_rfdc_tvalid,
  output logic                         s_axis_rfdc_tready,
  input  logic                         s_axis_rfdc_tlast,

  // PL DSP fabric clock domain (250 MHz)
  input  logic                         pl_aclk,
  input  logic                         pl_aresetn,

  // Parallel QTNSD Quantum Idler Input (250 MHz PL domain)
  input  logic [31:0]                  s_axis_idler_tdata, // {idler_q[15:0], idler_i[15:0]}
  input  logic                         s_axis_idler_tvalid,

  // Beamforming weights & CFAR/QTNSD runtime config (PL domain)
  input  logic signed [N_CH*16-1:0]    cfg_bf_w_i,
  input  logic signed [N_CH*16-1:0]    cfg_bf_w_q,
  input  logic [47:0]                  cfg_corr_thresh_l1,
  input  logic [15:0]                  cfg_frame_len,
  input  logic [15:0]                  cfg_cfar_alpha_q4,
  input  logic                         cfg_cfar_os_mode,
  input  logic [3:0]                   cfg_cfar_os_rank,
  input  logic [15:0]                  cfg_range_bin,
  input  logic signed [15:0]           cfg_doppler_bin,
  input  logic signed [15:0]           cfg_az_q8,
  input  logic signed [15:0]           cfg_el_q8,

  // AXI4-Lite CSR interface (pl_aclk domain)
  input  logic [AXIL_ADDR_WIDTH-1:0]   axil_awaddr,
  input  logic                         axil_awvalid,
  output logic                         axil_awready,
  input  logic [AXIL_DATA_WIDTH-1:0]   axil_wdata,
  input  logic [AXIL_DATA_WIDTH/8-1:0] axil_wstrb,
  input  logic                         axil_wvalid,
  output logic                         axil_wready,
  output logic [1:0]                   axil_bresp,
  output logic                         axil_bvalid,
  input  logic                         axil_bready,
  input  logic [AXIL_ADDR_WIDTH-1:0]   axil_araddr,
  input  logic                         axil_arvalid,
  output logic                         axil_arready,
  output logic [AXIL_DATA_WIDTH-1:0]   axil_rdata,
  output logic [1:0]                   axil_rresp,
  output logic                         axil_rvalid,
  input  logic                         axil_rready,

  // Downstream EKF Tracker Packet AXI4-Stream Master (250 MHz PL domain)
  output logic [127:0]                 m_axis_tdata,
  output logic                         m_axis_tvalid,
  input  logic                         m_axis_tready,
  output logic                         m_axis_tlast,

  // Downstream QTNSD Correlator Tap AXI4-Stream Master (250 MHz PL domain)
  output logic signed [47:0]           m_axis_qtnsd_corr_real,
  output logic signed [47:0]           m_axis_qtnsd_corr_imag,
  output logic [47:0]                  m_axis_qtnsd_sig_power,
  output logic                         m_axis_qtnsd_target_det,
  output logic                         m_axis_qtnsd_tvalid,
  output logic                         m_axis_qtnsd_tlast,
  input  logic                         m_axis_qtnsd_tready,

  // Built-In Test & Diagnostic Telemetry
  output logic                         ibit_active,
  output logic                         pbit_done,
  output logic                         cbit_error,
  output logic                         fifo_almost_full,
  output logic                         cfar_det_pulse
);

  // -------------------------------------------------------------------------
  // 1. RFDC AXI4-Stream Front-End + AXI4-Lite CSR + IBIT Loopback MUX (500 MHz)
  // -------------------------------------------------------------------------
  logic [127:0] rfdc_mux_tdata;
  logic         rfdc_mux_tvalid;
  logic         rfdc_mux_tready;
  logic         rfdc_mux_tlast;

  rfdc_bit_loopback_if #(
    .TDATA_WIDTH(128),
    .AXIL_ADDR_WIDTH(AXIL_ADDR_WIDTH),
    .AXIL_DATA_WIDTH(AXIL_DATA_WIDTH)
  ) u_rfdc_bit_if (
    .rfdc_aclk(rfdc_aclk),
    .rfdc_aresetn(rfdc_aresetn),
    .rfdc_s_axis_tdata(s_axis_rfdc_tdata),
    .rfdc_s_axis_tvalid(s_axis_rfdc_tvalid),
    .rfdc_s_axis_tready(s_axis_rfdc_tready),
    .rfdc_s_axis_tlast(s_axis_rfdc_tlast),
    .rfdc_m_axis_tdata(rfdc_mux_tdata),
    .rfdc_m_axis_tvalid(rfdc_mux_tvalid),
    .rfdc_m_axis_tready(rfdc_mux_tready),
    .rfdc_m_axis_tlast(rfdc_mux_tlast),
    .axil_aclk(pl_aclk),
    .axil_aresetn(pl_aresetn),
    .axil_awaddr(axil_awaddr),
    .axil_awvalid(axil_awvalid),
    .axil_awready(axil_awready),
    .axil_wdata(axil_wdata),
    .axil_wstrb(axil_wstrb),
    .axil_wvalid(axil_wvalid),
    .axil_wready(axil_wready),
    .axil_bresp(axil_bresp),
    .axil_bvalid(axil_bvalid),
    .axil_bready(axil_bready),
    .axil_araddr(axil_araddr),
    .axil_arvalid(axil_arvalid),
    .axil_arready(axil_arready),
    .axil_rdata(axil_rdata),
    .axil_rresp(axil_rresp),
    .axil_rvalid(axil_rvalid),
    .axil_rready(axil_rready),
    .fifo_almost_full(fifo_almost_full),
    .ibit_active(ibit_active),
    .pbit_done(pbit_done),
    .cbit_error(cbit_error)
  );

  // -------------------------------------------------------------------------
  // 2. Dual-Clock Gray CDC Async FIFO (500 MHz -> 250 MHz PL Domain)
  // -------------------------------------------------------------------------
  logic [127:0] cdc_m_tdata;
  logic [0:0]   cdc_m_tuser_unused;
  logic         cdc_m_tvalid;
  logic         cdc_m_tready;
  logic         cdc_m_tlast;
  logic         cdc_m_almost_empty_unused;

  axi_stream_cdc_fifo #(
    .TDATA_WIDTH(128),
    .DEPTH(16),
    .TUSER_WIDTH(1)
  ) u_cdc_fifo (
    .s_axis_aclk(rfdc_aclk),
    .s_axis_aresetn(rfdc_aresetn),
    .s_axis_tdata(rfdc_mux_tdata),
    .s_axis_tuser(1'b0),
    .s_axis_tvalid(rfdc_mux_tvalid),
    .s_axis_tready(rfdc_mux_tready),
    .s_axis_tlast(rfdc_mux_tlast),
    .m_axis_aclk(pl_aclk),
    .m_axis_aresetn(pl_aresetn),
    .m_axis_tdata(cdc_m_tdata),
    .m_axis_tuser(cdc_m_tuser_unused),
    .m_axis_tvalid(cdc_m_tvalid),
    .m_axis_tready(cdc_m_tready),
    .m_axis_tlast(cdc_m_tlast),
    .s_axis_almost_full(fifo_almost_full),
    .m_axis_almost_empty(cdc_m_almost_empty_unused)
  );

  // Backpressure-safe flow gate: CDC advances only when BOTH QTNSD tap is ready
  // AND downstream 32-entry output skid FIFO has >= 16 free slots (> max DSP in-flight beats).
  logic out_fifo_almost_full;
  logic qtnsd_s_tready;
  wire  dsp_beat_fire = cdc_m_tvalid & cdc_m_tready;
  assign cdc_m_tready = (~out_fifo_almost_full) & qtnsd_s_tready;

  // Unpack lane 0 IQ for Polyphase Channelizer & Parallel QTNSD Correlator
  wire signed [15:0] lane0_i = $signed(cdc_m_tdata[15:0]);
  wire signed [15:0] lane0_q = $signed(cdc_m_tdata[31:16]);

  // -------------------------------------------------------------------------
  // 3. Parallel QTNSD Quantum Illumination Correlator Tap (250 MHz PL Domain)
  // -------------------------------------------------------------------------
  logic [63:0] qtnsd_s_tdata;
  logic [31:0] idler_latched;
  always_ff @(posedge pl_aclk or negedge pl_aresetn) begin
    if (!pl_aresetn) begin
      idler_latched <= '0;
    end else if (s_axis_idler_tvalid) begin
      idler_latched <= s_axis_idler_tdata;
    end
  end
  assign qtnsd_s_tdata = {idler_latched, lane0_q, lane0_i};

  qtnsd_correlator u_qtnsd_tap (
    .clk(pl_aclk),
    .rst_n(pl_aresetn),
    .cfg_corr_thresh_l1(cfg_corr_thresh_l1),
    .cfg_frame_len(cfg_frame_len),
    .s_axis_tdata(qtnsd_s_tdata),
    .s_axis_tvalid(dsp_beat_fire),
    .s_axis_tlast(cdc_m_tlast),
    .s_axis_tready(qtnsd_s_tready),
    .m_axis_corr_real(m_axis_qtnsd_corr_real),
    .m_axis_corr_imag(m_axis_qtnsd_corr_imag),
    .m_axis_sig_power(m_axis_qtnsd_sig_power),
    .m_axis_target_det(m_axis_qtnsd_target_det),
    .m_axis_tvalid(m_axis_qtnsd_tvalid),
    .m_axis_tlast(m_axis_qtnsd_tlast),
    .m_axis_tready(m_axis_qtnsd_tready)
  );

  // -------------------------------------------------------------------------
  // 4. Polyphase Channelizer -> 256-Channel Beamformer -> Pipelined CFAR
  // -------------------------------------------------------------------------
  logic               pc_out_valid;
  logic signed [35:0] ch0_i, ch0_q, ch1_i, ch1_q, ch2_i, ch2_q, ch3_i, ch3_q;

  polyphase_channelizer u_polyphase (
    .clk(pl_aclk),
    .rst_n(pl_aresetn),
    .in_valid(dsp_beat_fire),
    .in_i(lane0_i),
    .in_q(lane0_q),
    .out_valid(pc_out_valid),
    .ch0_i(ch0_i), .ch0_q(ch0_q),
    .ch1_i(ch1_i), .ch1_q(ch1_q),
    .ch2_i(ch2_i), .ch2_q(ch2_q),
    .ch3_i(ch3_i), .ch3_q(ch3_q)
  );

  // Map 4 RFDC lanes & polyphase sub-band 0 onto N_CH beamformer array
  logic signed [N_CH*16-1:0] bf_in_i, bf_in_q;
  genvar g_k;
  generate
    for (g_k = 0; g_k < N_CH; g_k = g_k + 1) begin : gen_bf_map
      localparam int LANE_MOD = g_k % 4;
      // Lane 0 uses scaled channelizer subband 0; lanes 1..3 use direct RFDC lanes
      if (LANE_MOD == 0) begin : gen_l0
        assign bf_in_i[g_k*16 +: 16] = ch0_i[29:14];
        assign bf_in_q[g_k*16 +: 16] = ch0_q[29:14];
      end else begin : gen_lx
        assign bf_in_i[g_k*16 +: 16] = $signed(cdc_m_tdata[LANE_MOD*32 +: 16]);
        assign bf_in_q[g_k*16 +: 16] = $signed(cdc_m_tdata[LANE_MOD*32 + 16 +: 16]);
      end
    end
  endgenerate

  // Latch last polyphase subbands unused in primary beamformer branch cleanly
  wire _unused_pc_and_cdc = &{1'b0, ch0_i[35:30], ch0_i[13:0], ch0_q[35:30], ch0_q[13:0],
                              ch1_i, ch1_q, ch2_i, ch2_q, ch3_i, ch3_q, cdc_m_tdata[31:0],
                              cdc_m_tuser_unused, m_axis_qtnsd_target_det};

  logic               bf_out_valid;
  logic signed [39:0] bf_out_i, bf_out_q;

  beamformer_256ch #(.N_CH(N_CH)) u_beamformer (
    .clk(pl_aclk),
    .rst_n(pl_aresetn),
    .in_valid(pc_out_valid),
    .in_i(bf_in_i),
    .in_q(bf_in_q),
    .w_i(cfg_bf_w_i),
    .w_q(cfg_bf_w_q),
    .out_valid(bf_out_valid),
    .out_i(bf_out_i),
    .out_q(bf_out_q)
  );

  // Registered complex L1 power envelope stage (|I| + |Q| -> 32-bit unsigned power)
  logic        pwr_valid;
  logic [31:0] pwr_mag;
  always_ff @(posedge pl_aclk or negedge pl_aresetn) begin
    if (!pl_aresetn) begin
      pwr_valid <= 1'b0;
      pwr_mag   <= '0;
    end else begin
      pwr_valid <= bf_out_valid;
      if (bf_out_valid) begin
        logic [39:0] abs_i, abs_q;
        logic [40:0] sum_abs;
        abs_i   = bf_out_i[39] ? (~bf_out_i + 40'd1) : bf_out_i;
        abs_q   = bf_out_q[39] ? (~bf_out_q + 40'd1) : bf_out_q;
        sum_abs = {1'b0, abs_i} + {1'b0, abs_q};
        pwr_mag <= (|sum_abs[40:32]) ? 32'hFFFF_FFFF : sum_abs[31:0];
      end
    end
  end

  logic        cfar_out_valid;
  logic        cfar_det;
  logic [31:0] cfar_cut_pwr;
  logic [39:0] cfar_noise_sum;

  cfar_detector u_cfar (
    .clk(pl_aclk),
    .rst_n(pl_aresetn),
    .in_valid(pwr_valid),
    .in_power(pwr_mag),
    .cfg_alpha_q4(cfg_cfar_alpha_q4),
    .cfg_os_mode(cfg_cfar_os_mode),
    .cfg_os_rank(cfg_cfar_os_rank),
    .out_valid(cfar_out_valid),
    .det_flag(cfar_det),
    .cut_power(cfar_cut_pwr),
    .noise_sum_out(cfar_noise_sum)
  );
  assign cfar_det_pulse = cfar_out_valid & cfar_det;
  wire _unused_cfar_aux = &{1'b0, cfar_noise_sum};

  // -------------------------------------------------------------------------
  // 5. EKF Packetizer + Synchronous 32-Entry Backpressure-Safe Output FIFO
  // -------------------------------------------------------------------------
  logic [127:0] ekf_pkt_tdata;
  logic         ekf_pkt_tvalid, ekf_pkt_tlast, ekf_pkt_tready;

  ekf_tracker_if u_ekf_if (
    .clk(pl_aclk),
    .rst_n(pl_aresetn),
    .det_valid(cfar_out_valid),
    .cfar_det(cfar_det),
    .qtnsd_det(m_axis_qtnsd_target_det),
    .range_bin(cfg_range_bin),
    .doppler_bin(cfg_doppler_bin),
    .az_q8(cfg_az_q8),
    .el_q8(cfg_el_q8),
    .snr_q16(cfar_cut_pwr),
    .m_axis_tdata(ekf_pkt_tdata),
    .m_axis_tvalid(ekf_pkt_tvalid),
    .m_axis_tlast(ekf_pkt_tlast),
    .m_axis_tready(ekf_pkt_tready)
  );

  // Synchronous 32-entry output skid FIFO absorbs up to 16 in-flight beats
  logic [128:0] out_mem [0:31];
  logic [5:0]   out_wr_ptr, out_rd_ptr;
  logic [5:0]   out_fill;

  assign out_fill             = out_wr_ptr - out_rd_ptr;
  assign ekf_pkt_tready       = (out_fill < 6'd32);
  assign out_fifo_almost_full = (out_fill >= 6'd16);

  wire out_wr_fire = ekf_pkt_tvalid & ekf_pkt_tready;
  wire out_rd_en   = (out_fill != 6'd0) & (~m_axis_tvalid | m_axis_tready);

  always_ff @(posedge pl_aclk or negedge pl_aresetn) begin
    if (!pl_aresetn) begin
      out_wr_ptr    <= '0;
      out_rd_ptr    <= '0;
      m_axis_tvalid <= 1'b0;
      m_axis_tdata  <= '0;
      m_axis_tlast  <= 1'b0;
    end else begin
      if (out_wr_fire) begin
        out_mem[out_wr_ptr[4:0]] <= {ekf_pkt_tlast, ekf_pkt_tdata};
        out_wr_ptr               <= out_wr_ptr + 6'd1;
      end
      if (out_rd_en) begin
        {m_axis_tlast, m_axis_tdata} <= out_mem[out_rd_ptr[4:0]];
        out_rd_ptr                   <= out_rd_ptr + 6'd1;
        m_axis_tvalid                <= 1'b1;
      end else if (m_axis_tready) begin
        m_axis_tvalid <= 1'b0;
      end
    end
  end

endmodule
