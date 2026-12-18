// QEMWS Stage S2 / Sprint 2B: 256-Element Complex Digital Beamformer (250 MHz PL Clock)
// Performs complex weight-and-sum y = sum_{k=0}^{N_CH-1} x_k * conj(w_k) using
// generate-based DSP multiply and balanced adder tree for 250 MHz timing closure.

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

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      st1_valid <= 1'b0;
    end else begin
      st1_valid <= in_valid;
    end
  end

  genvar g_ch;
  generate
    for (g_ch = 0; g_ch < N_CH; g_ch = g_ch + 1) begin : gen_mult
      wire signed [DATA_W-1:0] xi = $signed(in_i[g_ch*DATA_W +: DATA_W]);
      wire signed [DATA_W-1:0] xq = $signed(in_q[g_ch*DATA_W +: DATA_W]);
      wire signed [DATA_W-1:0] wi = $signed(w_i[g_ch*DATA_W +: DATA_W]);
      wire signed [DATA_W-1:0] wq = $signed(w_q[g_ch*DATA_W +: DATA_W]);
      wire signed [2*DATA_W-1:0] p_ii = xi * wi;
      wire signed [2*DATA_W-1:0] p_qq = xq * wq;
      wire signed [2*DATA_W-1:0] p_qi = xq * wi;
      wire signed [2*DATA_W-1:0] p_iq = xi * wq;

      always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
          prod_i[g_ch] <= '0;
          prod_q[g_ch] <= '0;
        end else if (in_valid) begin
          prod_i[g_ch] <= $signed({p_ii[2*DATA_W-1], p_ii}) + $signed({p_qq[2*DATA_W-1], p_qq});
          prod_q[g_ch] <= $signed({p_qi[2*DATA_W-1], p_qi}) - $signed({p_iq[2*DATA_W-1], p_iq});
        end
      end
    end
  endgenerate

  // Stage 2: Pipelined Balanced Bank Reduction (16 sub-banks -> final sum)
  localparam int BANK_SIZE = (N_CH >= 16) ? 16 : 1;
  localparam int N_BANKS   = N_CH / BANK_SIZE;

  logic signed [OUT_W-1:0] bank_i [0:N_BANKS-1];
  logic signed [OUT_W-1:0] bank_q [0:N_BANKS-1];
  logic                    st2_valid;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      st2_valid <= 1'b0;
    end else begin
      st2_valid <= st1_valid;
    end
  end

  genvar g_b;
  generate
    for (g_b = 0; g_b < N_BANKS; g_b = g_b + 1) begin : gen_bank
      logic signed [OUT_W-1:0] acc_b_i, acc_b_q;
      integer k_idx;
      always_comb begin
        acc_b_i = '0;
        acc_b_q = '0;
        for (k_idx = 0; k_idx < BANK_SIZE; k_idx = k_idx + 1) begin
          acc_b_i = acc_b_i + {{(OUT_W-(2*DATA_W+1)){prod_i[g_b*BANK_SIZE + k_idx][2*DATA_W]}}, prod_i[g_b*BANK_SIZE + k_idx]};
          acc_b_q = acc_b_q + {{(OUT_W-(2*DATA_W+1)){prod_q[g_b*BANK_SIZE + k_idx][2*DATA_W]}}, prod_q[g_b*BANK_SIZE + k_idx]};
        end
      end

      always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
          bank_i[g_b] <= '0;
          bank_q[g_b] <= '0;
        end else if (st1_valid) begin
          bank_i[g_b] <= acc_b_i;
          bank_q[g_b] <= acc_b_q;
        end
      end
    end
  endgenerate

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
        integer b_idx;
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
