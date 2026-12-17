// QEMWS Stage S2: Real-Time Cell-Averaging & Order-Statistic CFAR Detector (CA/OS-CFAR)
// Sliding window: N_TRAIN leading + N_GUARD + 1 CUT + N_GUARD + N_TRAIN lagging cells.
// CA-CFAR (cfg_os_mode=0): CUT * 2*N_TRAIN > (alpha_q4 / 16) * sum(train_cells)
// OS-CFAR (cfg_os_mode=1): CUT > (alpha_q4 / 16) * sorted_train_cells[cfg_os_rank]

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

  integer idx, pass_i, cmp_i;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      out_valid     <= 1'b0;
      det_flag      <= 1'b0;
      cut_power     <= '0;
      noise_sum_out <= '0;
      fill_cnt      <= '0;
      for (idx = 0; idx < WIN_LEN; idx = idx + 1) begin
        shift_reg[idx] <= '0;
      end
    end else begin
      out_valid <= 1'b0;
      if (in_valid) begin
        // Shift window
        for (idx = WIN_LEN - 1; idx > 0; idx = idx - 1) begin
          shift_reg[idx] <= shift_reg[idx - 1];
        end
        shift_reg[0] <= in_power;

        if (fill_cnt < WIN_LEN[15:0]) begin
          fill_cnt <= fill_cnt + 16'd1;
        end

        if (fill_cnt >= (WIN_LEN[15:0] - 16'd1)) begin
          logic [PWR_W+7:0]  train_sum;
          logic [PWR_W-1:0]  cut_val;
          logic [PWR_W-1:0]  os_val;
          logic [PWR_W+15:0] lhs_scaled, rhs_scaled;
          logic [PWR_W-1:0]  post_shift [0:WIN_LEN-1];
          logic [PWR_W-1:0]  train_arr  [0:N_CELLS-1];
          logic [PWR_W-1:0]  tmp_swap;
          logic [RANK_W-1:0] rank_clamped;

          post_shift[0] = in_power;
          for (idx = 1; idx < WIN_LEN; idx = idx + 1) begin
            post_shift[idx] = shift_reg[idx - 1];
          end

          train_sum = '0;
          // Leading training cells: 0 .. N_TRAIN-1
          for (idx = 0; idx < N_TRAIN; idx = idx + 1) begin
            train_sum = train_sum + {{8{1'b0}}, post_shift[idx]};
            train_arr[idx] = post_shift[idx];
          end
          // Lagging training cells: CUT_IDX + N_GUARD + 1 .. WIN_LEN - 1
          for (idx = 0; idx < N_TRAIN; idx = idx + 1) begin
            train_sum = train_sum + {{8{1'b0}}, post_shift[CUT_IDX + N_GUARD + 1 + idx]};
            train_arr[N_TRAIN + idx] = post_shift[CUT_IDX + N_GUARD + 1 + idx];
          end

          // Odd-even transposition sorting network for OS-CFAR
          for (pass_i = 0; pass_i < N_CELLS; pass_i = pass_i + 1) begin
            for (cmp_i = (pass_i & 1); cmp_i < N_CELLS - 1; cmp_i = cmp_i + 2) begin
              if (train_arr[cmp_i] > train_arr[cmp_i + 1]) begin
                tmp_swap = train_arr[cmp_i];
                train_arr[cmp_i] = train_arr[cmp_i + 1];
                train_arr[cmp_i + 1] = tmp_swap;
              end
            end
          end

          rank_clamped = (cfg_os_rank < N_CELLS[3:0]) ? cfg_os_rank[RANK_W-1:0] : (N_CELLS[RANK_W-1:0] - {{(RANK_W-1){1'b0}}, 1'b1});
          os_val       = train_arr[rank_clamped];
          cut_val      = post_shift[CUT_IDX];

          if (cfg_os_mode) begin
            lhs_scaled    = {{16{1'b0}}, cut_val} * 48'd16;
            rhs_scaled    = {{16{1'b0}}, os_val} * {{PWR_W{1'b0}}, cfg_alpha_q4};
            noise_sum_out <= {{8{1'b0}}, os_val};
          end else begin
            lhs_scaled    = {{16{1'b0}}, cut_val} * (16 * N_CELLS);
            rhs_scaled    = {{8{1'b0}}, train_sum} * {{PWR_W{1'b0}}, cfg_alpha_q4};
            noise_sum_out <= train_sum;
          end

          out_valid <= 1'b1;
          cut_power <= cut_val;
          det_flag  <= (lhs_scaled > rhs_scaled);
        end
      end
    end
  end

endmodule
