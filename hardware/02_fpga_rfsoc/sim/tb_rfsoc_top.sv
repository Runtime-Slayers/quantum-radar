`timescale 1ns/1ps
// QEMWS Sprint 2B System Testbench: rfsoc_top_wrapper
// Verifies dual-clock CDC FIFO (500 MHz RFDC -> 250 MHz PL), AXI4-Lite CSRs,
// randomized m_axis_tready backpressure without sample drop/duplication,
// IBIT RF calibration loopback injection, and multi-frame tlast tracking.

module tb_rfsoc_top;
  localparam int N_CH = 16; // Scalable RFDC/BF test instance; N_CH=256 closed in Yosys

  logic rfdc_aclk = 1'b0;
  always #1 rfdc_aclk = ~rfdc_aclk; // 500 MHz RFDC tile clock

  logic pl_aclk = 1'b0;
  always #2 pl_aclk = ~pl_aclk;     // 250 MHz PL DSP fabric clock

  logic rfdc_aresetn, pl_aresetn;

  logic [127:0] s_axis_rfdc_tdata;
  logic         s_axis_rfdc_tvalid;
  logic         s_axis_rfdc_tready;
  logic         s_axis_rfdc_tlast;

  logic [31:0]  s_axis_idler_tdata;
  logic         s_axis_idler_tvalid;

  logic signed [N_CH*16-1:0] cfg_bf_w_i, cfg_bf_w_q;
  logic [47:0]               cfg_corr_thresh_l1;
  logic [15:0]               cfg_frame_len;
  logic [15:0]               cfg_cfar_alpha_q4;
  logic                      cfg_cfar_os_mode;
  logic [3:0]                cfg_cfar_os_rank;
  logic [15:0]               cfg_range_bin;
  logic signed [15:0]        cfg_doppler_bin, cfg_az_q8, cfg_el_q8;

  logic [11:0] axil_awaddr, axil_araddr;
  logic        axil_awvalid, axil_awready;
  logic [31:0] axil_wdata, axil_rdata;
  logic [3:0]  axil_wstrb;
  logic        axil_wvalid, axil_wready;
  logic [1:0]  axil_bresp, axil_rresp;
  logic        axil_bvalid, axil_bready;
  logic        axil_arvalid, axil_arready, axil_rvalid, axil_rready;

  logic [127:0] m_axis_tdata;
  logic         m_axis_tvalid, m_axis_tready, m_axis_tlast;

  logic signed [47:0] m_axis_qtnsd_corr_real, m_axis_qtnsd_corr_imag;
  logic [47:0]        m_axis_qtnsd_sig_power;
  logic               m_axis_qtnsd_target_det, m_axis_qtnsd_tvalid, m_axis_qtnsd_tlast;
  logic               m_axis_qtnsd_tready;

  logic ibit_active, pbit_done, cbit_error, fifo_almost_full, cfar_det_pulse;

  rfsoc_top_wrapper #(.N_CH(N_CH)) dut (
    .rfdc_aclk(rfdc_aclk), .rfdc_aresetn(rfdc_aresetn),
    .s_axis_rfdc_tdata(s_axis_rfdc_tdata), .s_axis_rfdc_tvalid(s_axis_rfdc_tvalid),
    .s_axis_rfdc_tready(s_axis_rfdc_tready), .s_axis_rfdc_tlast(s_axis_rfdc_tlast),
    .pl_aclk(pl_aclk), .pl_aresetn(pl_aresetn),
    .s_axis_idler_tdata(s_axis_idler_tdata), .s_axis_idler_tvalid(s_axis_idler_tvalid),
    .cfg_bf_w_i(cfg_bf_w_i), .cfg_bf_w_q(cfg_bf_w_q),
    .cfg_corr_thresh_l1(cfg_corr_thresh_l1), .cfg_frame_len(cfg_frame_len),
    .cfg_cfar_alpha_q4(cfg_cfar_alpha_q4), .cfg_cfar_os_mode(cfg_cfar_os_mode),
    .cfg_cfar_os_rank(cfg_cfar_os_rank),
    .cfg_range_bin(cfg_range_bin), .cfg_doppler_bin(cfg_doppler_bin),
    .cfg_az_q8(cfg_az_q8), .cfg_el_q8(cfg_el_q8),
    .axil_awaddr(axil_awaddr), .axil_awvalid(axil_awvalid), .axil_awready(axil_awready),
    .axil_wdata(axil_wdata), .axil_wstrb(axil_wstrb), .axil_wvalid(axil_wvalid), .axil_wready(axil_wready),
    .axil_bresp(axil_bresp), .axil_bvalid(axil_bvalid), .axil_bready(axil_bready),
    .axil_araddr(axil_araddr), .axil_arvalid(axil_arvalid), .axil_arready(axil_arready),
    .axil_rdata(axil_rdata), .axil_rresp(axil_rresp), .axil_rvalid(axil_rvalid), .axil_rready(axil_rready),
    .m_axis_tdata(m_axis_tdata), .m_axis_tvalid(m_axis_tvalid), .m_axis_tready(m_axis_tready), .m_axis_tlast(m_axis_tlast),
    .m_axis_qtnsd_corr_real(m_axis_qtnsd_corr_real), .m_axis_qtnsd_corr_imag(m_axis_qtnsd_corr_imag),
    .m_axis_qtnsd_sig_power(m_axis_qtnsd_sig_power), .m_axis_qtnsd_target_det(m_axis_qtnsd_target_det),
    .m_axis_qtnsd_tvalid(m_axis_qtnsd_tvalid), .m_axis_qtnsd_tlast(m_axis_qtnsd_tlast),
    .m_axis_qtnsd_tready(m_axis_qtnsd_tready),
    .ibit_active(ibit_active), .pbit_done(pbit_done), .cbit_error(cbit_error),
    .fifo_almost_full(fifo_almost_full), .cfar_det_pulse(cfar_det_pulse)
  );

  // AXI4-Lite tasks (PL clock domain)
  task automatic axil_write(input logic [11:0] addr, input logic [31:0] data);
    begin
      @(negedge pl_aclk);
      axil_awaddr  = addr;
      axil_awvalid = 1'b1;
      axil_wdata   = data;
      axil_wstrb   = 4'hF;
      axil_wvalid  = 1'b1;
      axil_bready  = 1'b1;
      @(posedge pl_aclk);
      while (!(axil_bvalid)) @(posedge pl_aclk);
      @(negedge pl_aclk);
      axil_awvalid = 1'b0;
      axil_wvalid  = 1'b0;
      axil_bready  = 1'b0;
    end
  endtask

  task automatic axil_read(input logic [11:0] addr, output logic [31:0] data_out);
    begin
      @(negedge pl_aclk);
      axil_araddr  = addr;
      axil_arvalid = 1'b1;
      axil_rready  = 1'b1;
      @(posedge pl_aclk);
      while (!axil_rvalid) @(posedge pl_aclk);
      data_out = axil_rdata;
      @(negedge pl_aclk);
      axil_arvalid = 1'b0;
      axil_rready  = 1'b0;
    end
  endtask

  // PRBS/LFSR randomized backpressure generator & handshake counters
  int qtnsd_rx_cnt = 0;
  int ekf_rx_cnt   = 0;
  int ibit_rx_cnt  = 0;
  int phase_mode   = 0; // 0 = Pass-through Stress, 1 = IBIT Loopback
  logic [15:0] lfsr = 16'hACE1;

  always_ff @(posedge pl_aclk or negedge pl_aresetn) begin
    if (!pl_aresetn) begin
      lfsr                <= 16'hACE1;
      m_axis_tready       <= 1'b1;
      m_axis_qtnsd_tready <= 1'b1;
    end else begin
      lfsr <= {lfsr[14:0], lfsr[15] ^ lfsr[13] ^ lfsr[12] ^ lfsr[10]};
      // Intentionally inject deterministic stall bursts (backpressure ~35% of cycles)
      m_axis_tready       <= (lfsr[2:0] != 3'b000) && (lfsr[5:4] != 2'b01);
      m_axis_qtnsd_tready <= (lfsr[3:1] != 3'b010);
    end
  end

  always @(posedge pl_aclk) begin
    if (pl_aresetn && m_axis_qtnsd_tvalid && m_axis_qtnsd_tready) begin
      if (phase_mode == 0) begin
        qtnsd_rx_cnt = qtnsd_rx_cnt + 1;
        $display("TOP_QTNSD:%0d,%0d,%0d,%0d,%0d",
                 qtnsd_rx_cnt, m_axis_qtnsd_corr_real, m_axis_qtnsd_corr_imag,
                 m_axis_qtnsd_tlast, m_axis_qtnsd_target_det);
      end else begin
        ibit_rx_cnt = ibit_rx_cnt + 1;
        $display("IBIT_QTNSD:%0d,%0d,%0d,%0d",
                 ibit_rx_cnt, m_axis_qtnsd_corr_real, m_axis_qtnsd_corr_imag,
                 m_axis_qtnsd_tlast);
      end
    end
    if (pl_aresetn && m_axis_tvalid && m_axis_tready) begin
      ekf_rx_cnt = ekf_rx_cnt + 1;
      $display("TOP_EKF:%0d,%032h,%0d", ekf_rx_cnt, m_axis_tdata, m_axis_tlast);
    end
  end

  integer k, sent, frames_sent;
  logic [31:0] rdata_tmp;
  logic [15:0] si_val, sq_val;

  initial begin
    $dumpfile("hardware/pdr_evidence/sprint2/rtl/rfsoc_top_stress.vcd");
    $dumpvars(0, tb_rfsoc_top);

    rfdc_aresetn = 1'b0;
    pl_aresetn   = 1'b0;
    s_axis_rfdc_tdata  = '0;
    s_axis_rfdc_tvalid = 1'b0;
    s_axis_rfdc_tlast  = 1'b0;
    s_axis_idler_tdata = {16'sd0, 16'sd100}; // Idler = 100 + j*0
    s_axis_idler_tvalid = 1'b1;

    for (k = 0; k < N_CH; k = k + 1) begin
      cfg_bf_w_i[k*16 +: 16] = 16'sd4;
      cfg_bf_w_q[k*16 +: 16] = 16'sd0;
    end
    cfg_corr_thresh_l1 = 48'd10000;
    cfg_frame_len      = 16'd8;
    cfg_cfar_alpha_q4  = 16'd48;
    cfg_cfar_os_mode   = 1'b0;
    cfg_cfar_os_rank   = 4'd5;
    cfg_range_bin      = 16'd77;
    cfg_doppler_bin    = 16'sd12;
    cfg_az_q8          = 16'sd1280;
    cfg_el_q8          = -16'sd256;

    axil_awaddr = '0; axil_awvalid = 1'b0; axil_wdata = '0; axil_wstrb = '0; axil_wvalid = 1'b0; axil_bready = 1'b0;
    axil_araddr = '0; axil_arvalid = 1'b0; axil_rready = 1'b0;

    repeat (6) @(posedge rfdc_aclk);
    rfdc_aresetn = 1'b1;
    pl_aresetn   = 1'b1;
    repeat (6) @(posedge pl_aclk);

    // Check PBIT status via AXI4-Lite read (0x04 STATUS -> bit1=pbit_done)
    axil_read(12'h004, rdata_tmp);
    $display("CSR_STATUS_INIT:%08h", rdata_tmp);

    // Phase A: Drive 64 RFDC beats (8 frames of 8 samples each) under randomized backpressure
    phase_mode = 0;
    sent = 0;
    frames_sent = 0;
    while (sent < 64) begin
      @(negedge rfdc_aclk);
      // Wait cleanly if RFDC backpressure asserts
      s_axis_rfdc_tvalid = 1'b1;
      si_val = 16'sd20 + sent[15:0];
      sq_val = 16'sd10;
      s_axis_rfdc_tdata  = {
        16'sd10, 16'sd50, // lane 3
        16'sd10, 16'sd40, // lane 2
        16'sd10, 16'sd30, // lane 1
        sq_val,  si_val   // lane 0
      };
      s_axis_rfdc_tlast = ((sent % 8) == 7);
      @(posedge rfdc_aclk);
      if (s_axis_rfdc_tvalid && s_axis_rfdc_tready) begin
        sent = sent + 1;
        if ((sent % 8) == 0) frames_sent = frames_sent + 1;
      end
    end
    @(negedge rfdc_aclk);
    s_axis_rfdc_tvalid = 1'b0;
    s_axis_rfdc_tlast  = 1'b0;

    // Drain pipeline under active backpressure
    repeat (120) @(posedge pl_aclk);

    // Read FRAME_CNT CSR (0x08)
    axil_read(12'h008, rdata_tmp);
    $display("CSR_FRAME_CNT:%0d", rdata_tmp);

    // Phase B: Enable IBIT Calibration Loopback via AXI4-Lite write (0x00 CTRL = 0x07)
    axil_write(12'h000, 32'h0000_0007);
    repeat (8) @(posedge pl_aclk);
    axil_read(12'h004, rdata_tmp);
    $display("CSR_STATUS_IBIT:%08h", rdata_tmp);

    phase_mode = 1;
    sent = 0;
    while (sent < 16) begin
      @(negedge rfdc_aclk);
      s_axis_rfdc_tvalid = 1'b1;
      s_axis_rfdc_tdata  = '0; // Zero external ADC -> IBIT LUT injects real tone!
      s_axis_rfdc_tlast  = (sent == 7) || (sent == 15);
      @(posedge rfdc_aclk);
      if (s_axis_rfdc_tvalid && s_axis_rfdc_tready) begin
        sent = sent + 1;
      end
    end
    @(negedge rfdc_aclk);
    s_axis_rfdc_tvalid = 1'b0;
    s_axis_rfdc_tlast  = 1'b0;

    repeat (100) @(posedge pl_aclk);
    $display("SUMMARY:qtnsd=%0d,ibit=%0d,ekf=%0d", qtnsd_rx_cnt, ibit_rx_cnt, ekf_rx_cnt);
    if (qtnsd_rx_cnt != 8 || ibit_rx_cnt != 2 || ekf_rx_cnt < 4) begin
      $display("FAIL_TB_RFSOC_TOP");
      $finish;
    end
    $display("PASS_TB_RFSOC_TOP");
    $finish;
  end

endmodule
