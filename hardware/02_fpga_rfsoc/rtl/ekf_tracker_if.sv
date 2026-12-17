// QEMWS Stage S2: Fixed-Point EKF Tracker Interface & Photonic Fire-Control Packetizer
// Packs validated CFAR + QTNSD detections into 128-bit AXI4-Stream fire-control frames.

module ekf_tracker_if (
  input  logic         clk,
  input  logic         rst_n,
  input  logic         det_valid,
  input  logic         cfar_det,
  input  logic         qtnsd_det,
  input  logic [15:0]  range_bin,
  input  logic signed [15:0] doppler_bin,
  input  logic signed [15:0] az_q8,
  input  logic signed [15:0] el_q8,
  input  logic [31:0]  snr_q16,

  output logic [127:0] m_axis_tdata,
  output logic         m_axis_tvalid,
  output logic         m_axis_tlast,
  input  logic         m_axis_tready
);

  logic pipe_en;
  assign pipe_en = (~m_axis_tvalid) | m_axis_tready;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      m_axis_tdata  <= '0;
      m_axis_tvalid <= 1'b0;
      m_axis_tlast  <= 1'b0;
    end else if (pipe_en) begin
      m_axis_tvalid <= 1'b0;
      m_axis_tlast  <= 1'b0;
      if (det_valid && (cfar_det || qtnsd_det)) begin
        m_axis_tdata  <= {
          16'h514D,          // [127:112] Magic header "QM"
          14'd0,
          qtnsd_det,         // [97] Quantum QTNSD flag
          cfar_det,          // [96] Classical CFAR flag
          snr_q16,           // [95:64] Detection SNR
          el_q8,             // [63:48] Elevation deg (Q8.8)
          az_q8,             // [47:32] Azimuth deg (Q8.8)
          doppler_bin,       // [31:16] Doppler bin
          range_bin          // [15:0]  Range gate bin
        };
        m_axis_tvalid <= 1'b1;
        m_axis_tlast  <= 1'b1;
      end
    end
  end

endmodule
