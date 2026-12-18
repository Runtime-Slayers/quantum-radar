// QEMWS Stage S1: Synthesizable QTNSD Joint Signal-Idler Correlator & Matched-Filter ASIC Core
// Target PDK: SkyWater sky130A / GlobalFoundries gf180mcuD via OpenLane2
// Interface: AXI4-Stream input (signal_I, signal_Q, idler_I, idler_Q) -> AXI4-Stream correlation & detection

module qtnsd_correlator #(
  parameter int DATA_W = qtnsd_pkg::DATA_W,
  parameter int ACC_W  = qtnsd_pkg::ACC_W
) (
  input  logic                      clk,
  input  logic                      rst_n,

  // Configuration registers: 48-bit L1 correlation magnitude threshold and CPI frame length
  input  logic [ACC_W-1:0]          cfg_corr_thresh_l1,
  input  logic [15:0]               cfg_frame_len,

  // AXI4-Stream Slave: packed {idler_q[15:0], idler_i[15:0], sig_q[15:0], sig_i[15:0]}
  input  logic [4*DATA_W-1:0]       s_axis_tdata,
  input  logic                      s_axis_tvalid,
  input  logic                      s_axis_tlast,
  output logic                      s_axis_tready,

  // AXI4-Stream Master correlation outputs
  output logic signed [ACC_W-1:0]   m_axis_corr_real,
  output logic signed [ACC_W-1:0]   m_axis_corr_imag,
  output logic [ACC_W-1:0]          m_axis_sig_power,
  output logic                      m_axis_target_det,
  output logic                      m_axis_tvalid,
  output logic                      m_axis_tlast,
  input  logic                      m_axis_tready
);

  // Backpressure stall signal
  logic pipe_en;
  assign pipe_en       = (~m_axis_tvalid) | m_axis_tready;
  assign s_axis_tready = pipe_en;

  // Unpack input sample (Q1.15 signed)
  logic signed [DATA_W-1:0] sig_i_in, sig_q_in, idl_i_in, idl_q_in;
  assign sig_i_in = $signed(s_axis_tdata[1*DATA_W-1 : 0*DATA_W]);
  assign sig_q_in = $signed(s_axis_tdata[2*DATA_W-1 : 1*DATA_W]);
  assign idl_i_in = $signed(s_axis_tdata[3*DATA_W-1 : 2*DATA_W]);
  assign idl_q_in = $signed(s_axis_tdata[4*DATA_W-1 : 3*DATA_W]);

  // -------------------------------------------------------------------------
  // Stage 1: Registered Complex Conjugate Multiply S * conj(I) & |S|^2
  // -------------------------------------------------------------------------
  logic                       st1_valid;
  logic                       st1_last;
  logic signed [2*DATA_W-1:0] p_si_ii, p_sq_iq, p_sq_ii, p_si_iq;
  logic signed [2*DATA_W-1:0] p_si_sq, p_sq_sq;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      st1_valid <= 1'b0;
      st1_last  <= 1'b0;
      p_si_ii   <= '0;
      p_sq_iq   <= '0;
      p_sq_ii   <= '0;
      p_si_iq   <= '0;
      p_si_sq   <= '0;
      p_sq_sq   <= '0;
    end else if (pipe_en) begin
      st1_valid <= s_axis_tvalid;
      st1_last  <= s_axis_tvalid & s_axis_tlast;
      if (s_axis_tvalid) begin
        p_si_ii <= sig_i_in * idl_i_in;
        p_sq_iq <= sig_q_in * idl_q_in;
        p_sq_ii <= sig_q_in * idl_i_in;
        p_si_iq <= sig_i_in * idl_q_in;
        p_si_sq <= sig_i_in * sig_i_in;
        p_sq_sq <= sig_q_in * sig_q_in;
      end
    end
  end

  // -------------------------------------------------------------------------
  // Stage 2: Sum/Diff Partial Products
  // -------------------------------------------------------------------------
  logic                      st2_valid;
  logic                      st2_last;
  logic signed [2*DATA_W:0]  st2_re, st2_im;
  logic [2*DATA_W:0]         st2_pwr;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      st2_valid <= 1'b0;
      st2_last  <= 1'b0;
      st2_re    <= '0;
      st2_im    <= '0;
      st2_pwr   <= '0;
    end else if (pipe_en) begin
      st2_valid <= st1_valid;
      st2_last  <= st1_last;
      if (st1_valid) begin
        st2_re  <= $signed({p_si_ii[2*DATA_W-1], p_si_ii}) + $signed({p_sq_iq[2*DATA_W-1], p_sq_iq});
        st2_im  <= $signed({p_sq_ii[2*DATA_W-1], p_sq_ii}) - $signed({p_si_iq[2*DATA_W-1], p_si_iq});
        st2_pwr <= $unsigned({1'b0, p_si_sq}) + $unsigned({1'b0, p_sq_sq});
      end
    end
  end

  // -------------------------------------------------------------------------
  // Stage 3: Coherent Frame Accumulator Register (cuts 27-level path to ~13 levels)
  // -------------------------------------------------------------------------
  logic signed [ACC_W-1:0] acc_re, acc_im;
  logic [ACC_W-1:0]        acc_pwr;
  logic [15:0]             sample_cnt;

  logic signed [ACC_W-1:0] next_acc_re, next_acc_im;
  logic [ACC_W-1:0]        next_acc_pwr;
  logic                    frame_done;

  logic                    st3_valid;
  logic signed [ACC_W-1:0] st3_re, st3_im;
  logic [ACC_W-1:0]        st3_pwr;

  assign next_acc_re  = acc_re + {{(ACC_W-(2*DATA_W+1)){st2_re[2*DATA_W]}}, st2_re};
  assign next_acc_im  = acc_im + {{(ACC_W-(2*DATA_W+1)){st2_im[2*DATA_W]}}, st2_im};
  assign next_acc_pwr = acc_pwr + {{(ACC_W-(2*DATA_W+1)){1'b0}}, st2_pwr};
  assign frame_done   = st2_valid && (st2_last || ((cfg_frame_len != 16'd0) && ((sample_cnt + 16'd1) >= cfg_frame_len)));

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      acc_re     <= '0;
      acc_im     <= '0;
      acc_pwr    <= '0;
      sample_cnt <= '0;
      st3_valid  <= 1'b0;
      st3_re     <= '0;
      st3_im     <= '0;
      st3_pwr    <= '0;
    end else if (pipe_en) begin
      st3_valid <= 1'b0;
      if (st2_valid) begin
        if (frame_done) begin
          st3_valid  <= 1'b1;
          st3_re     <= next_acc_re;
          st3_im     <= next_acc_im;
          st3_pwr    <= next_acc_pwr;
          acc_re     <= '0;
          acc_im     <= '0;
          acc_pwr    <= '0;
          sample_cnt <= '0;
        end else begin
          acc_re     <= next_acc_re;
          acc_im     <= next_acc_im;
          acc_pwr    <= next_acc_pwr;
          sample_cnt <= sample_cnt + 16'd1;
        end
      end
    end
  end

  // -------------------------------------------------------------------------
  // Stage 4: Registered L1 Magnitude Threshold & AXI4-Stream Frame Output
  // -------------------------------------------------------------------------
  logic [ACC_W-1:0] abs_re, abs_im, corr_l1_mag;
  assign abs_re      = st3_re[ACC_W-1] ? $unsigned(-st3_re) : $unsigned(st3_re);
  assign abs_im      = st3_im[ACC_W-1] ? $unsigned(-st3_im) : $unsigned(st3_im);
  assign corr_l1_mag = abs_re + abs_im;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      m_axis_corr_real  <= '0;
      m_axis_corr_imag  <= '0;
      m_axis_sig_power  <= '0;
      m_axis_target_det <= 1'b0;
      m_axis_tvalid     <= 1'b0;
      m_axis_tlast      <= 1'b0;
    end else if (pipe_en) begin
      m_axis_tvalid <= st3_valid;
      m_axis_tlast  <= st3_valid;
      if (st3_valid) begin
        m_axis_corr_real  <= st3_re;
        m_axis_corr_imag  <= st3_im;
        m_axis_sig_power  <= st3_pwr;
        m_axis_target_det <= (corr_l1_mag >= cfg_corr_thresh_l1);
      end
    end
  end

endmodule
