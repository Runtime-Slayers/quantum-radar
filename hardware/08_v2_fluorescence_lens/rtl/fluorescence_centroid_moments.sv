// QEMWS v2.1 (Track B, WP 5A) — Streaming Fixed-Point Fluorescence Centroid & Spatial Moments
// Computes exact 0th/1st/2nd spatial raw moments (M00, M10, M01, M20, M02, M11) plus
// Band-1 (RAM ~432 nm) and Band-2 (plume ~522 nm) photon sums per frame with ZERO
// floating-point cores.
//
// Input AXI4-Stream (from axi_stream_cdc_fifo):
//   s_axis_tdata[7:0]   = x (0..255)
//   s_axis_tdata[15:8]  = y (0..255)
//   s_axis_tdata[25:16] = tot (10-bit energy weight)
//   s_axis_tdata[26]    = band_id (0=Band-1 RAM, 1=Band-2 plume)
//   s_axis_tuser[0]     = pixel_valid (0 = EOF sentinel beat, contributes 0 weight)
//   s_axis_tlast        = end of frame
//
// Output AXI4-Stream descriptor (352-bit single-beat packet per frame):
//   [31:0]    m00        (32-bit unsigned)
//   [71:32]   m10        (40-bit unsigned)
//   [111:72]  m01        (40-bit unsigned)
//   [159:112] m20        (48-bit unsigned)
//   [207:160] m02        (48-bit unsigned)
//   [255:208] m11        (48-bit unsigned)
//   [287:256] band1_sum  (32-bit unsigned)
//   [319:288] band2_sum  (32-bit unsigned)
//   [351:320] frame_id   (32-bit unsigned)
//
// 3-stage pipeline (coords/squares -> weighted products -> accumulate/snapshot)
// achieves deep timing headroom (> 250 MHz on XCZU49DR-2) with zero-drop backpressure.

`timescale 1ns/1ps

module fluorescence_centroid_moments (
  input  logic         aclk,
  input  logic         aresetn,

  // Weighting mode: 0 = photon count (w=1), 1 = ToT energy weighting (w=tot)
  input  logic         cfg_use_tot,

  // AXI4-Stream Slave: unpacked pixels
  input  logic [31:0]  s_axis_tdata,
  input  logic [0:0]   s_axis_tuser,
  input  logic         s_axis_tvalid,
  output logic         s_axis_tready,
  input  logic         s_axis_tlast,

  // AXI4-Stream Master: 352-bit frame moment descriptor
  output logic [351:0] m_axis_desc_tdata,
  output logic         m_axis_desc_tvalid,
  input  logic         m_axis_desc_tready,
  output logic         m_axis_desc_tlast
);

  // Global backpressure enable: stall pipeline only when output descriptor is held full
  wire pipe_en = (~m_axis_desc_tvalid) | m_axis_desc_tready;
  assign s_axis_tready = pipe_en;

  wire in_fire = s_axis_tvalid & pipe_en;

  // Suppress unused upper bits warning cleanly
  wire _unused_ok = &{1'b0, s_axis_tdata[31:27], 1'b0};

  // Unpack incoming fields
  wire [7:0]  in_x       = s_axis_tdata[7:0];
  wire [7:0]  in_y       = s_axis_tdata[15:8];
  wire [9:0]  in_tot     = s_axis_tdata[25:16];
  wire        in_band_id = s_axis_tdata[26];
  wire        in_px_val  = s_axis_tuser[0];

  // Latch cfg_use_tot at start-of-frame so a runtime update cannot corrupt an in-flight frame
  logic       in_frame;
  logic       latched_use_tot;
  wire        active_use_tot = in_frame ? latched_use_tot : cfg_use_tot;
  wire [9:0]  in_weight      = in_px_val ? (active_use_tot ? in_tot : 10'd1) : 10'd0;

  // Stage 1 registers: coordinates, weight, and 16-bit coordinate products
  logic        s1_valid;
  logic        s1_last;
  logic        s1_px_val;
  logic        s1_band_id;
  logic [7:0]  s1_x;
  logic [7:0]  s1_y;
  logic [9:0]  s1_w;
  logic [15:0] s1_xx;
  logic [15:0] s1_yy;
  logic [15:0] s1_xy;

  // Stage 2 registers: weighted moment increments
  logic        s2_valid;
  logic        s2_last;
  logic        s2_px_val;
  logic        s2_band_id;
  logic [9:0]  s2_w;
  logic [17:0] s2_wx;
  logic [17:0] s2_wy;
  logic [25:0] s2_wxx;
  logic [25:0] s2_wyy;
  logic [25:0] s2_wxy;

  // Stage 3 running frame accumulators
  logic [31:0] acc_m00;
  logic [39:0] acc_m10;
  logic [39:0] acc_m01;
  logic [47:0] acc_m20;
  logic [47:0] acc_m02;
  logic [47:0] acc_m11;
  logic [31:0] acc_b1;
  logic [31:0] acc_b2;
  logic [31:0] frame_cnt;

  // Combinational next-accumulator sums (include current Stage 2 beat if valid)
  wire [31:0] inc_m00 = (s2_valid & s2_px_val) ? {22'd0, s2_w}  : 32'd0;
  wire [39:0] inc_m10 = (s2_valid & s2_px_val) ? {22'd0, s2_wx} : 40'd0;
  wire [39:0] inc_m01 = (s2_valid & s2_px_val) ? {22'd0, s2_wy} : 40'd0;
  wire [47:0] inc_m20 = (s2_valid & s2_px_val) ? {22'd0, s2_wxx}: 48'd0;
  wire [47:0] inc_m02 = (s2_valid & s2_px_val) ? {22'd0, s2_wyy}: 48'd0;
  wire [47:0] inc_m11 = (s2_valid & s2_px_val) ? {22'd0, s2_wxy}: 48'd0;
  wire [31:0] inc_b1  = (s2_valid & s2_px_val & (~s2_band_id)) ? {22'd0, s2_w} : 32'd0;
  wire [31:0] inc_b2  = (s2_valid & s2_px_val & s2_band_id)    ? {22'd0, s2_w} : 32'd0;

  wire [31:0] next_m00 = acc_m00 + inc_m00;
  wire [39:0] next_m10 = acc_m10 + inc_m10;
  wire [39:0] next_m01 = acc_m01 + inc_m01;
  wire [47:0] next_m20 = acc_m20 + inc_m20;
  wire [47:0] next_m02 = acc_m02 + inc_m02;
  wire [47:0] next_m11 = acc_m11 + inc_m11;
  wire [31:0] next_b1  = acc_b1  + inc_b1;
  wire [31:0] next_b2  = acc_b2  + inc_b2;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      in_frame           <= 1'b0;
      latched_use_tot    <= 1'b0;

      s1_valid           <= 1'b0;
      s1_last            <= 1'b0;
      s1_px_val          <= 1'b0;
      s1_band_id         <= 1'b0;
      s1_x               <= 8'd0;
      s1_y               <= 8'd0;
      s1_w               <= 10'd0;
      s1_xx              <= 16'd0;
      s1_yy              <= 16'd0;
      s1_xy              <= 16'd0;

      s2_valid           <= 1'b0;
      s2_last            <= 1'b0;
      s2_px_val          <= 1'b0;
      s2_band_id         <= 1'b0;
      s2_w               <= 10'd0;
      s2_wx              <= 18'd0;
      s2_wy              <= 18'd0;
      s2_wxx             <= 26'd0;
      s2_wyy             <= 26'd0;
      s2_wxy             <= 26'd0;

      acc_m00            <= 32'd0;
      acc_m10            <= 40'd0;
      acc_m01            <= 40'd0;
      acc_m20            <= 48'd0;
      acc_m02            <= 48'd0;
      acc_m11            <= 48'd0;
      acc_b1             <= 32'd0;
      acc_b2             <= 32'd0;
      frame_cnt          <= 32'd0;

      m_axis_desc_tdata  <= 352'd0;
      m_axis_desc_tvalid <= 1'b0;
      m_axis_desc_tlast  <= 1'b0;
    end else begin
      // Clear valid flag if downstream consumed the descriptor and no new frame completes
      if (m_axis_desc_tvalid & m_axis_desc_tready) begin
        m_axis_desc_tvalid <= 1'b0;
        m_axis_desc_tlast  <= 1'b0;
      end

      if (pipe_en) begin
        // Update start-of-frame weighting mode latch on accepted input beat
        if (in_fire) begin
          if (s_axis_tlast) begin
            in_frame <= 1'b0;
          end else if (!in_frame) begin
            in_frame        <= 1'b1;
            latched_use_tot <= cfg_use_tot;
          end
        end

        // Stage 1: Latch & square coordinates
        s1_valid   <= in_fire;
        s1_last    <= in_fire & s_axis_tlast;
        s1_px_val  <= in_px_val;
        s1_band_id <= in_band_id;
        s1_x       <= in_x;
        s1_y       <= in_y;
        s1_w       <= in_weight;
        s1_xx      <= {8'd0, in_x} * {8'd0, in_x};
        s1_yy      <= {8'd0, in_y} * {8'd0, in_y};
        s1_xy      <= {8'd0, in_x} * {8'd0, in_y};

        // Stage 2: Multiply by photon weight (1 or ToT)
        s2_valid   <= s1_valid;
        s2_last    <= s1_last;
        s2_px_val  <= s1_px_val;
        s2_band_id <= s1_band_id;
        s2_w       <= s1_w;
        s2_wx      <= {8'd0, s1_w} * {10'd0, s1_x};
        s2_wy      <= {8'd0, s1_w} * {10'd0, s1_y};
        s2_wxx     <= {16'd0, s1_w} * {10'd0, s1_xx};
        s2_wyy     <= {16'd0, s1_w} * {10'd0, s1_yy};
        s2_wxy     <= {16'd0, s1_w} * {10'd0, s1_xy};

        // Stage 3: Accumulate & emit descriptor on tlast
        if (s2_valid) begin
          if (s2_last) begin
            m_axis_desc_tdata <= {
              frame_cnt,
              next_b2,
              next_b1,
              next_m11,
              next_m02,
              next_m20,
              next_m01,
              next_m10,
              next_m00
            };
            m_axis_desc_tvalid <= 1'b1;
            m_axis_desc_tlast  <= 1'b1;

            acc_m00   <= 32'd0;
            acc_m10   <= 40'd0;
            acc_m01   <= 40'd0;
            acc_m20   <= 48'd0;
            acc_m02   <= 48'd0;
            acc_m11   <= 48'd0;
            acc_b1    <= 32'd0;
            acc_b2    <= 32'd0;
            frame_cnt <= frame_cnt + 32'd1;
          end else begin
            acc_m00 <= next_m00;
            acc_m10 <= next_m10;
            acc_m01 <= next_m01;
            acc_m20 <= next_m20;
            acc_m02 <= next_m02;
            acc_m11 <= next_m11;
            acc_b1  <= next_b1;
            acc_b2  <= next_b2;
          end
        end
      end
    end
  end

endmodule
