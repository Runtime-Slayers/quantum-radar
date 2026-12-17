// QEMWS Stage S2: Real-Time Cell-Averaging CFAR Detector (CA-CFAR)
// Sliding window: N_TRAIN leading + N_GUARD + 1 CUT + N_GUARD + N_TRAIN lagging cells.
// Threshold rule: CUT * 2*N_TRAIN > alpha_q4 * sum(train_cells) / 16

module cfar_detector #(
  parameter int PWR_W   = 32,
  parameter int N_GUARD = 2,
  parameter int N_TRAIN = 4
) (
  input  logic               clk,
  input  logic               rst_n,
  input  logic               in_valid,
  input  logic [PWR_W-1:0]   in_power,
  input  logic [15:0]        cfg_alpha_q4, // e.g., 48 = 3.0x noise average
  output logic               out_valid,
  output logic               det_flag,
  output logic [PWR_W-1:0]   cut_power,
  output logic [PWR_W+7:0]   noise_sum_out
);

  localparam int WIN_LEN = 2 * (N_TRAIN + N_GUARD) + 1;
  localparam int CUT_IDX = N_TRAIN + N_GUARD;

  logic [PWR_W-1:0] shift_reg [0:WIN_LEN-1];
  logic [15:0]      fill_cnt;

  integer idx;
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
          logic [PWR_W+7:0] train_sum;
          logic [PWR_W-1:0] cut_val;
          logic [PWR_W+15:0] lhs_scaled, rhs_scaled;
          logic [PWR_W-1:0] post_shift [0:WIN_LEN-1];

          post_shift[0] = in_power;
          for (idx = 1; idx < WIN_LEN; idx = idx + 1) begin
            post_shift[idx] = shift_reg[idx - 1];
          end

          train_sum = '0;
          // Leading training cells: 0 .. N_TRAIN-1
          for (idx = 0; idx < N_TRAIN; idx = idx + 1) begin
            train_sum = train_sum + {{8{1'b0}}, post_shift[idx]};
          end
          // Lagging training cells: CUT_IDX + N_GUARD + 1 .. WIN_LEN - 1
          for (idx = CUT_IDX + N_GUARD + 1; idx < WIN_LEN; idx = idx + 1) begin
            train_sum = train_sum + {{8{1'b0}}, post_shift[idx]};
          end

          cut_val    = post_shift[CUT_IDX];
          lhs_scaled = {{16{1'b0}}, cut_val} * (16 * (2 * N_TRAIN));
          rhs_scaled = {{8{1'b0}}, train_sum} * {{PWR_W{1'b0}}, cfg_alpha_q4};

          out_valid     <= 1'b1;
          cut_power     <= cut_val;
          noise_sum_out <= train_sum;
          det_flag      <= (lhs_scaled > rhs_scaled);
        end
      end
    end
  end

endmodule
