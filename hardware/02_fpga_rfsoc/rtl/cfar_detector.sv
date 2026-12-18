// QEMWS Stage S2 / Sprint 2B: Pipelined Real-Time CA/OS-CFAR Detector (250 MHz XCZU49DR Closure)
// Sliding window: N_TRAIN leading + N_GUARD + 1 CUT + N_GUARD + N_TRAIN lagging cells.
// Pipelined across 7 registered stages (Passes 0-1, 2-3, 4-5, 6-7, rank+mult, compare)
// to meet 250 MHz (4.000 ns) timing on XCZU49DR-2 without changing bit-exact CA/OS results.

module cfar_detector #(
  parameter int PWR_W   = 32,
  parameter int N_GUARD = 2,
  parameter int N_TRAIN = 4
) (
  input  logic               clk,
  input  logic               rst_n,
  input  logic               in_valid,
  input  logic [PWR_W-1:0]   in_power,
  input  logic [15:0]        cfg_alpha_q4, // e.g., 48 = 3.0x noise reference
  input  logic               cfg_os_mode,  // 0 = CA-CFAR, 1 = OS-CFAR
  input  logic [3:0]         cfg_os_rank,  // 0..(2*N_TRAIN-1), e.g., 5 (6th of 8 sorted)
  output logic               out_valid,
  output logic               det_flag,
  output logic [PWR_W-1:0]   cut_power,
  output logic [PWR_W+7:0]   noise_sum_out
);

  localparam int WIN_LEN = 2 * (N_TRAIN + N_GUARD) + 1;
  localparam int CUT_IDX = N_TRAIN + N_GUARD;
  localparam int N_CELLS = 2 * N_TRAIN;
  localparam int RANK_W  = $clog2(N_CELLS);

  logic [PWR_W-1:0] shift_reg [0:WIN_LEN-1];
  logic [15:0]      fill_cnt;

  // Stage 0: Window snapshot + partial training sums
  logic               s0_valid, s0_os_mode;
  logic [15:0]        s0_alpha_q4;
  logic [RANK_W-1:0]  s0_rank;
  logic [PWR_W-1:0]   s0_cut;
  logic [PWR_W+7:0]   s0_lead_sum, s0_lag_sum;
  logic [PWR_W-1:0]   s0_arr [0:N_CELLS-1];

  // Stages 1..4: Registered 2-pass odd-even sorting stages (8 passes total -> exact sort)
  logic               s1_valid, s1_os_mode;
  logic [15:0]        s1_alpha_q4;
  logic [RANK_W-1:0]  s1_rank;
  logic [PWR_W-1:0]   s1_cut;
  logic [PWR_W+7:0]   s1_train_sum;
  logic [PWR_W-1:0]   s1_arr [0:N_CELLS-1];

  logic               s2_valid, s2_os_mode;
  logic [15:0]        s2_alpha_q4;
  logic [RANK_W-1:0]  s2_rank;
  logic [PWR_W-1:0]   s2_cut;
  logic [PWR_W+7:0]   s2_train_sum;
  logic [PWR_W-1:0]   s2_arr [0:N_CELLS-1];

  logic               s3_valid, s3_os_mode;
  logic [15:0]        s3_alpha_q4;
  logic [RANK_W-1:0]  s3_rank;
  logic [PWR_W-1:0]   s3_cut;
  logic [PWR_W+7:0]   s3_train_sum;
  logic [PWR_W-1:0]   s3_arr [0:N_CELLS-1];

  logic               s4_valid, s4_os_mode;
  logic [15:0]        s4_alpha_q4;
  logic [PWR_W-1:0]   s4_cut;
  logic [PWR_W+7:0]   s4_train_sum;
  logic [PWR_W-1:0]   s4_os_val;

  // Stage 5: Threshold multiply registers (DSP48E2 isolated from sort & compare)
  logic               s5_valid;
  logic [PWR_W-1:0]   s5_cut;
  logic [PWR_W+7:0]   s5_noise_sum;
  logic [PWR_W+15:0]  s5_lhs, s5_rhs;

  // Combinational 2-pass odd-even sort networks per pipeline stage (packed vectors -> Yosys/Icarus/Verilator clean)
  logic [PWR_W-1:0] comb_s1 [0:N_CELLS-1];
  logic [PWR_W-1:0] comb_s2 [0:N_CELLS-1];
  logic [PWR_W-1:0] comb_s3 [0:N_CELLS-1];
  logic [PWR_W-1:0] comb_s4 [0:N_CELLS-1];

  integer c_i, c_p;
  always_comb begin
    logic [PWR_W-1:0] tmp_w;
    tmp_w = '0;
    for (c_i = 0; c_i < N_CELLS; c_i = c_i + 1) begin
      comb_s1[c_i] = s0_arr[c_i];
      comb_s2[c_i] = s1_arr[c_i];
      comb_s3[c_i] = s2_arr[c_i];
      comb_s4[c_i] = s3_arr[c_i];
    end
    for (c_p = 0; c_p < 2; c_p = c_p + 1) begin
      for (c_i = (c_p & 1); c_i < N_CELLS - 1; c_i = c_i + 2) begin
        if (comb_s1[c_i] > comb_s1[c_i + 1]) begin
          tmp_w = comb_s1[c_i]; comb_s1[c_i] = comb_s1[c_i + 1]; comb_s1[c_i + 1] = tmp_w;
        end
        if (comb_s2[c_i] > comb_s2[c_i + 1]) begin
          tmp_w = comb_s2[c_i]; comb_s2[c_i] = comb_s2[c_i + 1]; comb_s2[c_i + 1] = tmp_w;
        end
        if (comb_s3[c_i] > comb_s3[c_i + 1]) begin
          tmp_w = comb_s3[c_i]; comb_s3[c_i] = comb_s3[c_i + 1]; comb_s3[c_i + 1] = tmp_w;
        end
        if (comb_s4[c_i] > comb_s4[c_i + 1]) begin
          tmp_w = comb_s4[c_i]; comb_s4[c_i] = comb_s4[c_i + 1]; comb_s4[c_i + 1] = tmp_w;
        end
      end
    end
  end

  integer idx;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      fill_cnt     <= '0;
      s0_valid     <= 1'b0; s0_os_mode <= 1'b0; s0_alpha_q4 <= '0; s0_rank <= '0;
      s0_cut       <= '0;   s0_lead_sum <= '0;  s0_lag_sum  <= '0;
      s1_valid     <= 1'b0; s1_os_mode <= 1'b0; s1_alpha_q4 <= '0; s1_rank <= '0;
      s1_cut       <= '0;   s1_train_sum <= '0;
      s2_valid     <= 1'b0; s2_os_mode <= 1'b0; s2_alpha_q4 <= '0; s2_rank <= '0;
      s2_cut       <= '0;   s2_train_sum <= '0;
      s3_valid     <= 1'b0; s3_os_mode <= 1'b0; s3_alpha_q4 <= '0; s3_rank <= '0;
      s3_cut       <= '0;   s3_train_sum <= '0;
      s4_valid     <= 1'b0; s4_os_mode <= 1'b0; s4_alpha_q4 <= '0;
      s4_cut       <= '0;   s4_train_sum <= '0; s4_os_val <= '0;
      s5_valid     <= 1'b0; s5_cut <= '0; s5_noise_sum <= '0; s5_lhs <= '0; s5_rhs <= '0;
      out_valid    <= 1'b0; det_flag <= 1'b0; cut_power <= '0; noise_sum_out <= '0;
      for (idx = 0; idx < WIN_LEN; idx = idx + 1) shift_reg[idx] <= '0;
      for (idx = 0; idx < N_CELLS; idx = idx + 1) begin
        s0_arr[idx] <= '0; s1_arr[idx] <= '0; s2_arr[idx] <= '0; s3_arr[idx] <= '0;
      end
    end else begin
      // Stage 0: Shift input & capture training cells when window is full
      s0_valid <= 1'b0;
      if (in_valid) begin
        for (idx = WIN_LEN - 1; idx > 0; idx = idx - 1) begin
          shift_reg[idx] <= shift_reg[idx - 1];
        end
        shift_reg[0] <= in_power;

        if (fill_cnt < WIN_LEN[15:0]) begin
          fill_cnt <= fill_cnt + 16'd1;
        end

        if (fill_cnt >= (WIN_LEN[15:0] - 16'd1)) begin
          logic [PWR_W-1:0]  post_shift [0:WIN_LEN-1];
          logic [PWR_W+7:0]  lsum, rsum;
          post_shift[0] = in_power;
          for (idx = 1; idx < WIN_LEN; idx = idx + 1) begin
            post_shift[idx] = shift_reg[idx - 1];
          end
          lsum = '0;
          rsum = '0;
          for (idx = 0; idx < N_TRAIN; idx = idx + 1) begin
            s0_arr[idx]           <= post_shift[idx];
            s0_arr[N_TRAIN + idx] <= post_shift[CUT_IDX + N_GUARD + 1 + idx];
            lsum = lsum + {{8{1'b0}}, post_shift[idx]};
            rsum = rsum + {{8{1'b0}}, post_shift[CUT_IDX + N_GUARD + 1 + idx]};
          end
          s0_lead_sum <= lsum;
          s0_lag_sum  <= rsum;
          s0_cut      <= post_shift[CUT_IDX];
          s0_os_mode  <= cfg_os_mode;
          s0_alpha_q4 <= cfg_alpha_q4;
          s0_rank     <= (cfg_os_rank < N_CELLS[3:0])
                         ? cfg_os_rank[RANK_W-1:0]
                         : (N_CELLS[RANK_W-1:0] - {{(RANK_W-1){1'b0}}, 1'b1});
          s0_valid    <= 1'b1;
        end
      end

      // Stage 1: Odd-even passes 0 & 1 + complete training sum
      s1_valid <= s0_valid;
      if (s0_valid) begin
        for (idx = 0; idx < N_CELLS; idx = idx + 1) s1_arr[idx] <= comb_s1[idx];
        s1_train_sum <= s0_lead_sum + s0_lag_sum;
        s1_cut       <= s0_cut;
        s1_os_mode   <= s0_os_mode;
        s1_alpha_q4  <= s0_alpha_q4;
        s1_rank      <= s0_rank;
      end

      // Stage 2: Odd-even passes 2 & 3
      s2_valid <= s1_valid;
      if (s1_valid) begin
        for (idx = 0; idx < N_CELLS; idx = idx + 1) s2_arr[idx] <= comb_s2[idx];
        s2_train_sum <= s1_train_sum;
        s2_cut       <= s1_cut;
        s2_os_mode   <= s1_os_mode;
        s2_alpha_q4  <= s1_alpha_q4;
        s2_rank      <= s1_rank;
      end

      // Stage 3: Odd-even passes 4 & 5
      s3_valid <= s2_valid;
      if (s2_valid) begin
        for (idx = 0; idx < N_CELLS; idx = idx + 1) s3_arr[idx] <= comb_s3[idx];
        s3_train_sum <= s2_train_sum;
        s3_cut       <= s2_cut;
        s3_os_mode   <= s2_os_mode;
        s3_alpha_q4  <= s2_alpha_q4;
        s3_rank      <= s2_rank;
      end

      // Stage 4: Odd-even passes 6 & 7 + order-statistic rank MUX
      s4_valid <= s3_valid;
      if (s3_valid) begin
        s4_os_val    <= comb_s4[s3_rank];
        s4_train_sum <= s3_train_sum;
        s4_cut       <= s3_cut;
        s4_os_mode   <= s3_os_mode;
        s4_alpha_q4  <= s3_alpha_q4;
      end

      // Stage 5: Scaled threshold multiplication (DSP48E2)
      s5_valid <= s4_valid;
      if (s4_valid) begin
        s5_cut <= s4_cut;
        if (s4_os_mode) begin
          s5_lhs       <= {{16{1'b0}}, s4_cut} * 48'd16;
          s5_rhs       <= {{16{1'b0}}, s4_os_val} * {{PWR_W{1'b0}}, s4_alpha_q4};
          s5_noise_sum <= {{8{1'b0}}, s4_os_val};
        end else begin
          s5_lhs       <= {{16{1'b0}}, s4_cut} * (16 * N_CELLS);
          s5_rhs       <= {{8{1'b0}}, s4_train_sum} * {{PWR_W{1'b0}}, s4_alpha_q4};
          s5_noise_sum <= s4_train_sum;
        end
      end

      // Stage 6: Registered threshold comparison
      out_valid <= s5_valid;
      if (s5_valid) begin
        cut_power     <= s5_cut;
        noise_sum_out <= s5_noise_sum;
        det_flag      <= (s5_lhs > s5_rhs);
      end
    end
  end

endmodule
