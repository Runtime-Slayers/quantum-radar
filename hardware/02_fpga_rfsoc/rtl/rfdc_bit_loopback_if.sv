// QEMWS Sprint 2B: RFDC AXI4-Stream Front-End + AXI4-Lite CSR + PBIT/CBIT/IBIT Loopback MUX
// Supports deterministic Built-In Test (IBIT) RF calibration vector injection with full
// AXI4-Stream tvalid/tready backpressure and 2-FF CSR synchronization from pl_aclk to rfdc_aclk.

module rfdc_bit_loopback_if #(
  parameter int TDATA_WIDTH     = 128, // 4 parallel 16b I + 16b Q lanes per beat
  parameter int AXIL_ADDR_WIDTH = 12,
  parameter int AXIL_DATA_WIDTH = 32
) (
  // RFDC AXI4-Stream Slave & Master (rfdc_aclk domain)
  input  logic                       rfdc_aclk,
  input  logic                       rfdc_aresetn,
  input  logic [TDATA_WIDTH-1:0]     rfdc_s_axis_tdata,
  input  logic                       rfdc_s_axis_tvalid,
  output logic                       rfdc_s_axis_tready,
  input  logic                       rfdc_s_axis_tlast,

  output logic [TDATA_WIDTH-1:0]     rfdc_m_axis_tdata,
  output logic                       rfdc_m_axis_tvalid,
  input  logic                       rfdc_m_axis_tready,
  output logic                       rfdc_m_axis_tlast,

  // AXI4-Lite Control/Status Register Slave (pl_aclk domain)
  input  logic                       axil_aclk,
  input  logic                       axil_aresetn,
  input  logic [AXIL_ADDR_WIDTH-1:0] axil_awaddr,
  input  logic                       axil_awvalid,
  output logic                       axil_awready,
  input  logic [AXIL_DATA_WIDTH-1:0] axil_wdata,
  input  logic [AXIL_DATA_WIDTH/8-1:0] axil_wstrb,
  input  logic                       axil_wvalid,
  output logic                       axil_wready,
  output logic [1:0]                 axil_bresp,
  output logic                       axil_bvalid,
  input  logic                       axil_bready,
  input  logic [AXIL_ADDR_WIDTH-1:0] axil_araddr,
  input  logic                       axil_arvalid,
  output logic                       axil_arready,
  output logic [AXIL_DATA_WIDTH-1:0] axil_rdata,
  output logic [1:0]                 axil_rresp,
  output logic                       axil_rvalid,
  input  logic                       axil_rready,

  // System status telemetry
  input  logic                       fifo_almost_full,
  output logic                       ibit_active,
  output logic                       pbit_done,
  output logic                       cbit_error
);

  localparam int N_LANES = TDATA_WIDTH / 32;

  // Register file (axil_aclk domain)
  logic [31:0] csr_ctrl;           // 0x00: [0]=ibit_en, [1]=pbit_run, [2]=cbit_en, [7:4]=cal_ch_idx
  logic [31:0] csr_cal_phase_gain; // 0x0C: [15:0]=phase, [31:16]=gain_q15
  logic [31:0] csr_ibit_tone_cfg;  // 0x10: [3:0]=phase_step, [31:16]=tone_amp_q15

  // Write channel simple handshake (captures aw & w independently or simultaneously)
  logic        aw_seen, w_seen;
  logic [3:0]  aw_idx_latched;
  logic [31:0] w_latched;
  logic [3:0]  wstrb_latched;

  assign axil_awready = (~aw_seen) & (~axil_bvalid);
  assign axil_wready  = (~w_seen)  & (~axil_bvalid);
  assign axil_bresp   = 2'b00; // OKAY

  always_ff @(posedge axil_aclk or negedge axil_aresetn) begin
    if (!axil_aresetn) begin
      aw_seen            <= 1'b0;
      w_seen             <= 1'b0;
      aw_idx_latched     <= '0;
      w_latched          <= '0;
      wstrb_latched      <= '0;
      axil_bvalid        <= 1'b0;
      csr_ctrl           <= 32'h0000_0002; // PBIT completes at power-up
      csr_cal_phase_gain <= 32'h4000_0000; // unity Q1.14 gain = 16384
      csr_ibit_tone_cfg  <= 32'h0400_0001; // amp=1024, step=1
    end else begin
      if (axil_awvalid && axil_awready) begin
        aw_seen        <= 1'b1;
        aw_idx_latched <= axil_awaddr[5:2];
      end
      if (axil_wvalid && axil_wready) begin
        w_seen        <= 1'b1;
        w_latched     <= axil_wdata;
        wstrb_latched <= axil_wstrb;
      end

      if ((aw_seen || (axil_awvalid && axil_awready)) &&
          (w_seen  || (axil_wvalid  && axil_wready))) begin
        logic [3:0]  wr_idx;
        logic [31:0] wr_data;
        logic [3:0]  wr_strb;
        wr_idx  = aw_seen ? aw_idx_latched : axil_awaddr[5:2];
        wr_data = w_seen  ? w_latched      : axil_wdata;
        wr_strb = w_seen  ? wstrb_latched  : axil_wstrb;

        case (wr_idx)
          4'h0: if (wr_strb != 4'b0) csr_ctrl <= wr_data;
          4'h3: if (wr_strb != 4'b0) csr_cal_phase_gain <= wr_data;
          4'h4: if (wr_strb != 4'b0) csr_ibit_tone_cfg <= wr_data;
          default: ;
        endcase
        aw_seen     <= 1'b0;
        w_seen      <= 1'b0;
        axil_bvalid <= 1'b1;
      end else if (axil_bvalid && axil_bready) begin
        axil_bvalid <= 1'b0;
      end
    end
  end

  // Cross rfdc_aclk status telemetry -> axil_aclk
  logic [31:0] rfdc_frame_cnt;
  logic        rfdc_ibit_active_r, rfdc_cbit_err_r;
  logic        pbit_done_s1, pbit_done_r;
  logic        ibit_s1, cbit_s1, ovf_s1, ovf_s2;

  always_ff @(posedge axil_aclk or negedge axil_aresetn) begin
    if (!axil_aresetn) begin
      pbit_done_s1 <= 1'b0;
      pbit_done_r  <= 1'b0;
      ibit_s1      <= 1'b0;
      ibit_active  <= 1'b0;
      cbit_s1      <= 1'b0;
      cbit_error   <= 1'b0;
      ovf_s1       <= 1'b0;
      ovf_s2       <= 1'b0;
    end else begin
      pbit_done_s1 <= csr_ctrl[1];
      pbit_done_r  <= pbit_done_s1;
      ibit_s1      <= rfdc_ibit_active_r;
      ibit_active  <= ibit_s1;
      cbit_s1      <= rfdc_cbit_err_r;
      cbit_error   <= cbit_s1;
      ovf_s1       <= fifo_almost_full;
      ovf_s2       <= ovf_s1;
    end
  end
  assign pbit_done = pbit_done_r;

  // Read channel
  assign axil_arready = ~axil_rvalid;
  assign axil_rresp   = 2'b00;

  always_ff @(posedge axil_aclk or negedge axil_aresetn) begin
    if (!axil_aresetn) begin
      axil_rvalid <= 1'b0;
      axil_rdata  <= '0;
    end else begin
      if (axil_arvalid && axil_arready) begin
        axil_rvalid <= 1'b1;
        case (axil_araddr[5:2])
          4'h0: axil_rdata <= csr_ctrl;
          4'h1: axil_rdata <= {28'd0, ovf_s2, cbit_error, pbit_done, ibit_active};
          4'h2: axil_rdata <= rfdc_frame_cnt;
          4'h3: axil_rdata <= csr_cal_phase_gain;
          4'h4: axil_rdata <= csr_ibit_tone_cfg;
          default: axil_rdata <= 32'h5145_4D57; // "QEMW" ID signature
        endcase
      end else if (axil_rvalid && axil_rready) begin
        axil_rvalid <= 1'b0;
      end
    end
  end

  // Synchronize CSR control bits into rfdc_aclk domain (2-FF CDC)
  logic [1:0]  ctrl_s1, ctrl_s2; // {cbit_en, ibit_en}
  logic [19:0] tone_s1, tone_s2; // {tone_amp_q15[15:0], tone_step[3:0]}
  always_ff @(posedge rfdc_aclk or negedge rfdc_aresetn) begin
    if (!rfdc_aresetn) begin
      ctrl_s1 <= 2'b00;
      ctrl_s2 <= 2'b00;
      tone_s1 <= 20'h0400_1;
      tone_s2 <= 20'h0400_1;
    end else begin
      ctrl_s1 <= {csr_ctrl[2], csr_ctrl[0]};
      ctrl_s2 <= ctrl_s1;
      tone_s1 <= {csr_ibit_tone_cfg[31:16], csr_ibit_tone_cfg[3:0]};
      tone_s2 <= tone_s1;
    end
  end

  wire               ibit_en   = ctrl_s2[0];
  wire               cbit_en   = ctrl_s2[1];
  wire [3:0]         tone_step = tone_s2[3:0];
  wire signed [15:0] tone_amp  = $signed(tone_s2[19:4]);

  wire _unused_ok = &{1'b0, axil_awaddr[11:6], axil_awaddr[1:0], axil_araddr[11:6], axil_araddr[1:0]};

  // Deterministic 16-point quadrature IBIT LUT (Q1.14 unit circle approximation)
  function automatic logic signed [15:0] lut_cos(input logic [3:0] ph);
    case (ph)
      4'd0:  lut_cos = 16'sd1024;
      4'd1:  lut_cos = 16'sd946;
      4'd2:  lut_cos = 16'sd724;
      4'd3:  lut_cos = 16'sd392;
      4'd4:  lut_cos = 16'sd0;
      4'd5:  lut_cos = -16'sd392;
      4'd6:  lut_cos = -16'sd724;
      4'd7:  lut_cos = -16'sd946;
      4'd8:  lut_cos = -16'sd1024;
      4'd9:  lut_cos = -16'sd946;
      4'd10: lut_cos = -16'sd724;
      4'd11: lut_cos = -16'sd392;
      4'd12: lut_cos = 16'sd0;
      4'd13: lut_cos = 16'sd392;
      4'd14: lut_cos = 16'sd724;
      4'd15: lut_cos = 16'sd946;
    endcase
  endfunction

  function automatic logic signed [15:0] lut_sin(input logic [3:0] ph);
    lut_sin = lut_cos(ph - 4'd4);
  endfunction

  // Zero-bubble AXI4-Stream skid / registered passthrough + IBIT calibration MUX
  wire pipe_advance = (~rfdc_m_axis_tvalid) | rfdc_m_axis_tready;
  assign rfdc_s_axis_tready = pipe_advance;

  logic [3:0] tone_phase;
  integer ln;

  always_ff @(posedge rfdc_aclk or negedge rfdc_aresetn) begin
    if (!rfdc_aresetn) begin
      rfdc_m_axis_tvalid <= 1'b0;
      rfdc_m_axis_tdata  <= '0;
      rfdc_m_axis_tlast  <= 1'b0;
      rfdc_frame_cnt     <= '0;
      rfdc_ibit_active_r <= 1'b0;
      rfdc_cbit_err_r    <= 1'b0;
      tone_phase         <= 4'd0;
    end else begin
      rfdc_ibit_active_r <= ibit_en;
      if (pipe_advance) begin
        rfdc_m_axis_tvalid <= rfdc_s_axis_tvalid;
        rfdc_m_axis_tlast  <= rfdc_s_axis_tlast;
        if (rfdc_s_axis_tvalid) begin
          if (rfdc_s_axis_tlast) begin
            rfdc_frame_cnt <= rfdc_frame_cnt + 32'd1;
          end
          if (ibit_en) begin
            logic signed [15:0] ib_i, ib_q;
            ib_i = lut_cos(tone_phase) + (tone_amp >>> 4);
            ib_q = lut_sin(tone_phase);
            for (ln = 0; ln < N_LANES; ln = ln + 1) begin
              rfdc_m_axis_tdata[ln*32 +: 16]      <= ib_i;
              rfdc_m_axis_tdata[ln*32 + 16 +: 16] <= ib_q;
            end
            tone_phase <= tone_phase + tone_step;
          end else begin
            rfdc_m_axis_tdata <= rfdc_s_axis_tdata;
          end

          // Continuous BIT sanity: flag all-ones saturated ADC clip when CBIT enabled
          if (cbit_en && (rfdc_s_axis_tdata[15:0] == 16'h7FFF)) begin
            rfdc_cbit_err_r <= 1'b1;
          end else if (!cbit_en) begin
            rfdc_cbit_err_r <= 1'b0;
          end
        end
      end
    end
  end

endmodule
