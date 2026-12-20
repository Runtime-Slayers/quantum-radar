// QEMWS v2.1 (Track B, WP 5A) — Timepix3 48-Bit Pixel Packet RX Unpacker & ToF Range-Gate Filter
// Decodes 48-bit Timepix3 pixel event packets over AXI4-Stream:
//   [47]    band_id  : 0 = Band-1 (RAM ~432 nm), 1 = Band-2 (Exhaust plume ~522 nm)
//   [46:37] tot      : 10-bit Time-over-Threshold (energy/intensity proxy)
//   [36:23] toa      : 14-bit Time-of-Arrival (1.56 ns TDC bin, 0..16383 -> 25.56 us)
//   [22:15] y        : 8-bit sensor row (0..255)
//   [14:7]  x        : 8-bit sensor column (0..255)
//   [6:0]   reserved : packet sync/padding
//
// Applies programmable ToF range-gate window [cfg_toa_min, cfg_toa_max] to reject
// daytime solar background photons in hardware before CDC crossing.
// Non-last rejected photons are dropped to conserve CDC FIFO bandwidth.
// If a tlast packet is rejected, a zeroed sentinel beat (tuser=1'b0, tlast=1'b1)
// is emitted so downstream frame accumulators never deadlock.

`timescale 1ns/1ps

module timepix3_rx_unpacker (
  input  logic        aclk,
  input  logic        aresetn,

  // Programmable ToF range-gate window (1.56 ns/bin) & per-frame weighting mode
  input  logic        cfg_gate_en,
  input  logic [13:0] cfg_toa_min,
  input  logic [13:0] cfg_toa_max,
  input  logic        cfg_use_tot,

  // AXI4-Stream Slave: raw 48-bit Timepix3 packets
  input  logic [47:0] s_axis_tdata,
  input  logic        s_axis_tvalid,
  output logic        s_axis_tready,
  input  logic        s_axis_tlast,

  // AXI4-Stream Master: unpacked pixel stream {5'd0, band_id, tot[9:0], y[7:0], x[7:0]}
  // m_axis_tuser[0]: 1 = accepted pixel, 0 = end-of-frame sentinel for rejected tlast
  // m_axis_tuser[1]: frame-start latched cfg_use_tot carried through CDC FIFO per beat
  output logic [31:0] m_axis_tdata,
  output logic [1:0]  m_axis_tuser,
  output logic        m_axis_tvalid,
  input  logic        m_axis_tready,
  output logic        m_axis_tlast,

  // Telemetry counters (aclk domain)
  output logic [31:0] stat_accepted_cnt,
  output logic [31:0] stat_rejected_cnt,
  output logic [15:0] stat_frame_cnt
);

  // Unpack incoming 48-bit packet fields combinationally
  wire        pkt_band_id = s_axis_tdata[47];
  wire [9:0]  pkt_tot     = s_axis_tdata[46:37];
  wire [13:0] pkt_toa     = s_axis_tdata[36:23];
  wire [7:0]  pkt_y       = s_axis_tdata[22:15];
  wire [7:0]  pkt_x       = s_axis_tdata[14:7];

  // Inclusive range-gate check with 14-bit circular ToF wrap-around support
  // (when cfg_toa_min > cfg_toa_max, gate wraps across 16383 -> 0); bypass when cfg_gate_en == 1'b0.
  wire gate_normal_match = (pkt_toa >= cfg_toa_min) & (pkt_toa <= cfg_toa_max);
  wire gate_wrap_match   = (pkt_toa >= cfg_toa_min) | (pkt_toa <= cfg_toa_max);
  wire in_gate_window    = (~cfg_gate_en) | ((cfg_toa_min <= cfg_toa_max) ? gate_normal_match : gate_wrap_match);

  // Accept input whenever output register is empty or consumer is ready
  wire out_can_accept = (~m_axis_tvalid) | m_axis_tready;
  assign s_axis_tready = out_can_accept;

  wire in_fire     = s_axis_tvalid & s_axis_tready;
  wire emit_beat   = in_fire & (in_gate_window | s_axis_tlast);

  // Latch cfg_use_tot at sensor-frame start so queued frames carry their own mode through CDC FIFO
  logic in_frame;
  logic latched_use_tot;
  wire  beat_use_tot = in_frame ? latched_use_tot : cfg_use_tot;

  // Suppress unused bit lint warning cleanly for reserved[6:0]
  wire _unused_ok = &{1'b0, s_axis_tdata[6:0], 1'b0};

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      in_frame          <= 1'b0;
      latched_use_tot   <= 1'b0;
      m_axis_tdata      <= 32'd0;
      m_axis_tuser      <= 2'b00;
      m_axis_tvalid     <= 1'b0;
      m_axis_tlast      <= 1'b0;
      stat_accepted_cnt <= 32'd0;
      stat_rejected_cnt <= 32'd0;
      stat_frame_cnt    <= 16'd0;
    end else begin
      if (in_fire) begin
        if (s_axis_tlast) begin
          in_frame <= 1'b0;
        end else if (!in_frame) begin
          in_frame        <= 1'b1;
          latched_use_tot <= cfg_use_tot;
        end
        if (in_gate_window) begin
          stat_accepted_cnt <= stat_accepted_cnt + 32'd1;
        end else begin
          stat_rejected_cnt <= stat_rejected_cnt + 32'd1;
        end
        if (s_axis_tlast) begin
          stat_frame_cnt <= stat_frame_cnt + 16'd1;
        end
      end

      if (emit_beat) begin
        if (in_gate_window) begin
          m_axis_tdata <= {5'd0, pkt_band_id, pkt_tot, pkt_y, pkt_x};
          m_axis_tuser <= {beat_use_tot, 1'b1};
        end else begin
          // Deadlock-free end-of-frame marker for rejected tlast packet
          m_axis_tdata <= 32'd0;
          m_axis_tuser <= {beat_use_tot, 1'b0};
        end
        m_axis_tvalid <= 1'b1;
        m_axis_tlast  <= s_axis_tlast;
      end else if (m_axis_tready) begin
        m_axis_tvalid <= 1'b0;
        m_axis_tlast  <= 1'b0;
      end
    end
  end

endmodule
