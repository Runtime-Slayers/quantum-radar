// QEMWS Stage S2: 4-Channel Polyphase Channelizer (2-tap per branch FIR + 4-pt DFT)
// Decomposes 250 MSPS complex IQ stream into 4 sub-band channels at 62.5 MSPS each.

module polyphase_channelizer #(
  parameter int DATA_W = 16,
  parameter int COEF_W = 16,
  parameter int OUT_W  = 36
) (
  input  logic                     clk,
  input  logic                     rst_n,
  input  logic                     in_valid,
  input  logic signed [DATA_W-1:0] in_i,
  input  logic signed [DATA_W-1:0] in_q,
  output logic                     out_valid,
  output logic signed [OUT_W-1:0]  ch0_i,
  output logic signed [OUT_W-1:0]  ch0_q,
  output logic signed [OUT_W-1:0]  ch1_i,
  output logic signed [OUT_W-1:0]  ch1_q,
  output logic signed [OUT_W-1:0]  ch2_i,
  output logic signed [OUT_W-1:0]  ch2_q,
  output logic signed [OUT_W-1:0]  ch3_i,
  output logic signed [OUT_W-1:0]  ch3_q
);

  // Symmetric low-pass prototype coefficients (Q1.14 scaled: 8192 = 0.5)
  localparam logic signed [COEF_W-1:0] H0_T0 = 16'sd4096;
  localparam logic signed [COEF_W-1:0] H0_T1 = 16'sd4096;

  logic [1:0] phase_cnt;
  logic signed [DATA_W-1:0] dly_i [0:3];
  logic signed [DATA_W-1:0] dly_q [0:3];
  logic signed [OUT_W-1:0]  fir_i [0:3];
  logic signed [OUT_W-1:0]  fir_q [0:3];
  logic                     dft_fire;

  integer k;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      phase_cnt <= 2'd0;
      dft_fire  <= 1'b0;
      for (k = 0; k < 4; k = k + 1) begin
        dly_i[k] <= '0;
        dly_q[k] <= '0;
        fir_i[k] <= '0;
        fir_q[k] <= '0;
      end
    end else begin
      dft_fire <= 1'b0;
      if (in_valid) begin
        logic signed [DATA_W+COEF_W-1:0] pi_t0, pi_t1, pq_t0, pq_t1;
        pi_t0 = in_i * H0_T0;
        pi_t1 = dly_i[phase_cnt] * H0_T1;
        pq_t0 = in_q * H0_T0;
        pq_t1 = dly_q[phase_cnt] * H0_T1;
        fir_i[phase_cnt] <= {{(OUT_W-DATA_W-COEF_W){pi_t0[DATA_W+COEF_W-1]}}, pi_t0}
                          + {{(OUT_W-DATA_W-COEF_W){pi_t1[DATA_W+COEF_W-1]}}, pi_t1};
        fir_q[phase_cnt] <= {{(OUT_W-DATA_W-COEF_W){pq_t0[DATA_W+COEF_W-1]}}, pq_t0}
                          + {{(OUT_W-DATA_W-COEF_W){pq_t1[DATA_W+COEF_W-1]}}, pq_t1};
        dly_i[phase_cnt] <= in_i;
        dly_q[phase_cnt] <= in_q;

        if (phase_cnt == 2'd3) begin
          phase_cnt <= 2'd0;
          dft_fire  <= 1'b1;
        end else begin
          phase_cnt <= phase_cnt + 2'd1;
        end
      end
    end
  end

  // 4-point DFT butterfly stage: X[k] = sum_{n=0}^3 x[n] * (-j)^(n*k)
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      out_valid <= 1'b0;
      ch0_i <= '0; ch0_q <= '0;
      ch1_i <= '0; ch1_q <= '0;
      ch2_i <= '0; ch2_q <= '0;
      ch3_i <= '0; ch3_q <= '0;
    end else begin
      out_valid <= dft_fire;
      if (dft_fire) begin
        // k = 0: +x0 +x1 +x2 +x3
        ch0_i <= fir_i[0] + fir_i[1] + fir_i[2] + fir_i[3];
        ch0_q <= fir_q[0] + fir_q[1] + fir_q[2] + fir_q[3];
        // k = 1: x0 - j*x1 - x2 + j*x3 -> (i0+q1-i2-q3) + j*(q0-i1-q2+i3)
        ch1_i <= fir_i[0] + fir_q[1] - fir_i[2] - fir_q[3];
        ch1_q <= fir_q[0] - fir_i[1] - fir_q[2] + fir_i[3];
        // k = 2: x0 - x1 + x2 - x3
        ch2_i <= fir_i[0] - fir_i[1] + fir_i[2] - fir_i[3];
        ch2_q <= fir_q[0] - fir_q[1] + fir_q[2] - fir_q[3];
        // k = 3: x0 + j*x1 - x2 - j*x3 -> (i0-q1-i2+q3) + j*(q0+i1-q2-i3)
        ch3_i <= fir_i[0] - fir_q[1] - fir_i[2] + fir_q[3];
        ch3_q <= fir_q[0] + fir_i[1] - fir_q[2] - fir_i[3];
      end
    end
  end

endmodule
