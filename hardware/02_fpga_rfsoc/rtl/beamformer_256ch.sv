// QEMWS Stage S2: 256-Element Complex Digital Beamformer (250 MHz PL Clock)
// Performs complex weight-and-sum y = sum_{k=0}^{N_CH-1} x_k * conj(w_k) using pipelined adder tree.

module beamformer_256ch #(
  parameter int N_CH   = 256,
  parameter int DATA_W = 16,
  parameter int OUT_W  = 40
) (
  input  logic                                    clk,
  input  logic                                    rst_n,
  input  logic                                    in_valid,
  input  logic signed [N_CH*DATA_W-1:0]           in_i,
  input  logic signed [N_CH*DATA_W-1:0]           in_q,
  input  logic signed [N_CH*DATA_W-1:0]           w_i,
  input  logic signed [N_CH*DATA_W-1:0]           w_q,
  output logic                                    out_valid,
  output logic signed [OUT_W-1:0]                 out_i,
  output logic signed [OUT_W-1:0]                 out_q
);

  // Stage 1: Element-wise complex conjugate multiply (x_i + j*x_q) * (w_i - j*w_q)
  logic signed [2*DATA_W:0] prod_i [0:N_CH-1];
  logic signed [2*DATA_W:0] prod_q [0:N_CH-1];
  logic                     st1_valid;

  integer ch_idx;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      st1_valid <= 1'b0;
      for (ch_idx = 0; ch_idx < N_CH; ch_idx = ch_idx + 1) begin
        prod_i[ch_idx] <= '0;
        prod_q[ch_idx] <= '0;
      end
    end else begin
      st1_valid <= in_valid;
      if (in_valid) begin
        for (ch_idx = 0; ch_idx < N_CH; ch_idx = ch_idx + 1) begin
          logic signed [DATA_W-1:0] xi, xq, wi, wq;
          logic signed [2*DATA_W-1:0] p_ii, p_qq, p_qi, p_iq;
          xi = $signed(in_i[ch_idx*DATA_W +: DATA_W]);
          xq = $signed(in_q[ch_idx*DATA_W +: DATA_W]);
          wi = $signed(w_i[ch_idx*DATA_W +: DATA_W]);
          wq = $signed(w_q[ch_idx*DATA_W +: DATA_W]);
          p_ii = xi * wi;
          p_qq = xq * wq;
          p_qi = xq * wi;
          p_iq = xi * wq;
          prod_i[ch_idx] <= $signed({p_ii[2*DATA_W-1], p_ii}) + $signed({p_qq[2*DATA_W-1], p_qq});
          prod_q[ch_idx] <= $signed({p_qi[2*DATA_W-1], p_qi}) - $signed({p_iq[2*DATA_W-1], p_iq});
        end
      end
    end
  end

  // Stage 2: Pipelined Banked Reduction (16 sub-banks -> final sum) for clean 250 MHz Fmax
  localparam int BANK_SIZE = (N_CH >= 16) ? 16 : 1;
  localparam int N_BANKS   = N_CH / BANK_SIZE;

  logic signed [OUT_W-1:0] bank_i [0:N_BANKS-1];
  logic signed [OUT_W-1:0] bank_q [0:N_BANKS-1];
  logic                    st2_valid;

  integer b_idx, k_idx;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      st2_valid <= 1'b0;
      for (b_idx = 0; b_idx < N_BANKS; b_idx = b_idx + 1) begin
        bank_i[b_idx] <= '0;
        bank_q[b_idx] <= '0;
      end
    end else begin
      st2_valid <= st1_valid;
      if (st1_valid) begin
        for (b_idx = 0; b_idx < N_BANKS; b_idx = b_idx + 1) begin
          logic signed [OUT_W-1:0] acc_b_i, acc_b_q;
          acc_b_i = '0;
          acc_b_q = '0;
          for (k_idx = 0; k_idx < BANK_SIZE; k_idx = k_idx + 1) begin
            acc_b_i = acc_b_i + {{(OUT_W-(2*DATA_W+1)){prod_i[b_idx*BANK_SIZE + k_idx][2*DATA_W]}}, prod_i[b_idx*BANK_SIZE + k_idx]};
            acc_b_q = acc_b_q + {{(OUT_W-(2*DATA_W+1)){prod_q[b_idx*BANK_SIZE + k_idx][2*DATA_W]}}, prod_q[b_idx*BANK_SIZE + k_idx]};
          end
          bank_i[b_idx] <= acc_b_i;
          bank_q[b_idx] <= acc_b_q;
        end
      end
    end
  end

  // Stage 3: Final Bank Sum
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      out_valid <= 1'b0;
      out_i     <= '0;
      out_q     <= '0;
    end else begin
      out_valid <= st2_valid;
      if (st2_valid) begin
        logic signed [OUT_W-1:0] tot_i, tot_q;
        tot_i = '0;
        tot_q = '0;
        for (b_idx = 0; b_idx < N_BANKS; b_idx = b_idx + 1) begin
          tot_i = tot_i + bank_i[b_idx];
          tot_q = tot_q + bank_q[b_idx];
        end
        out_i <= tot_i;
        out_q <= tot_q;
      end
    end
  end

endmodule
