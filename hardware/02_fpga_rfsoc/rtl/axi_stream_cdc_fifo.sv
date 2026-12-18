// QEMWS Sprint 2B: Dual-Clock Gray-Coded AXI4-Stream CDC Async FIFO
// Bridges RF-ADC tile domain (s_axis_aclk, e.g., 500 MHz) to PL DSP clock (m_axis_aclk, 250 MHz)
// with zero-drop AXI4-Stream tvalid/tready backpressure and 2-FF Gray pointer synchronizers.

module axi_stream_cdc_fifo #(
  parameter int TDATA_WIDTH = 128,
  parameter int DEPTH       = 16,
  parameter int TUSER_WIDTH = 1
) (
  // Slave-side write domain (RFDC tile clock)
  input  logic                    s_axis_aclk,
  input  logic                    s_axis_aresetn,
  input  logic [TDATA_WIDTH-1:0]  s_axis_tdata,
  input  logic [TUSER_WIDTH-1:0]  s_axis_tuser,
  input  logic                    s_axis_tvalid,
  output logic                    s_axis_tready,
  input  logic                    s_axis_tlast,

  // Master-side read domain (PL DSP clock)
  input  logic                    m_axis_aclk,
  input  logic                    m_axis_aresetn,
  output logic [TDATA_WIDTH-1:0]  m_axis_tdata,
  output logic [TUSER_WIDTH-1:0]  m_axis_tuser,
  output logic                    m_axis_tvalid,
  input  logic                    m_axis_tready,
  output logic                    m_axis_tlast,

  // Status flags in respective domains
  output logic                    s_axis_almost_full,
  output logic                    m_axis_almost_empty
);

  localparam int PTR_W  = $clog2(DEPTH);
  localparam int PAY_W  = TDATA_WIDTH + TUSER_WIDTH + 1;

  function automatic logic [PTR_W:0] bin2gray(input logic [PTR_W:0] b);
    bin2gray = (b >> 1) ^ b;
  endfunction

  function automatic logic [PTR_W:0] gray2bin(input logic [PTR_W:0] g);
    logic [PTR_W:0] b;
    int i;
    begin
      b[PTR_W] = g[PTR_W];
      for (i = PTR_W - 1; i >= 0; i = i - 1) begin
        b[i] = b[i + 1] ^ g[i];
      end
      gray2bin = b;
    end
  endfunction

  // Distributed LUTRAM storage
  logic [PAY_W-1:0] mem [0:DEPTH-1];

  // Write domain pointers & sync
  logic [PTR_W:0] wr_ptr_bin, wr_ptr_gray;
  logic [PTR_W:0] rd_ptr_gray_s1, rd_ptr_gray_s2;
  logic [PTR_W:0] rd_ptr_bin_wsync;
  logic           fifo_full;
  logic [PTR_W:0] wr_fill;

  // Read domain pointers & sync
  logic [PTR_W:0] rd_ptr_bin, rd_ptr_gray;
  logic [PTR_W:0] wr_ptr_gray_s1, wr_ptr_gray_s2;
  logic [PTR_W:0] wr_ptr_bin_rsync;
  logic           fifo_empty;
  logic [PTR_W:0] rd_fill;

  // Write domain logic
  assign rd_ptr_bin_wsync = gray2bin(rd_ptr_gray_s2);
  assign wr_fill          = wr_ptr_bin - rd_ptr_bin_wsync;
  assign fifo_full        = (wr_ptr_gray == {~rd_ptr_gray_s2[PTR_W:PTR_W-1], rd_ptr_gray_s2[PTR_W-2:0]});
  assign s_axis_tready    = ~fifo_full;
  assign s_axis_almost_full = (wr_fill >= (DEPTH[PTR_W:0] - {{(PTR_W-1){1'b0}}, 2'd2}));

  wire wr_fire = s_axis_tvalid & s_axis_tready;

  always_ff @(posedge s_axis_aclk or negedge s_axis_aresetn) begin
    if (!s_axis_aresetn) begin
      wr_ptr_bin  <= '0;
      wr_ptr_gray <= '0;
    end else if (wr_fire) begin
      mem[wr_ptr_bin[PTR_W-1:0]] <= {s_axis_tlast, s_axis_tuser, s_axis_tdata};
      wr_ptr_bin                 <= wr_ptr_bin + {{PTR_W{1'b0}}, 1'b1};
      wr_ptr_gray                <= bin2gray(wr_ptr_bin + {{PTR_W{1'b0}}, 1'b1});
    end
  end

  always_ff @(posedge s_axis_aclk or negedge s_axis_aresetn) begin
    if (!s_axis_aresetn) begin
      rd_ptr_gray_s1 <= '0;
      rd_ptr_gray_s2 <= '0;
    end else begin
      rd_ptr_gray_s1 <= rd_ptr_gray;
      rd_ptr_gray_s2 <= rd_ptr_gray_s1;
    end
  end

  // Read domain logic
  assign wr_ptr_bin_rsync = gray2bin(wr_ptr_gray_s2);
  assign rd_fill          = wr_ptr_bin_rsync - rd_ptr_bin;
  assign fifo_empty       = (rd_ptr_gray == wr_ptr_gray_s2);
  assign m_axis_almost_empty = (rd_fill <= {{(PTR_W-1){1'b0}}, 2'd2});

  wire rd_pop_en = (~fifo_empty) & (~m_axis_tvalid | m_axis_tready);

  always_ff @(posedge m_axis_aclk or negedge m_axis_aresetn) begin
    if (!m_axis_aresetn) begin
      rd_ptr_bin    <= '0;
      rd_ptr_gray   <= '0;
      m_axis_tvalid <= 1'b0;
      m_axis_tdata  <= '0;
      m_axis_tuser  <= '0;
      m_axis_tlast  <= 1'b0;
    end else begin
      if (rd_pop_en) begin
        {m_axis_tlast, m_axis_tuser, m_axis_tdata} <= mem[rd_ptr_bin[PTR_W-1:0]];
        rd_ptr_bin                                 <= rd_ptr_bin + {{PTR_W{1'b0}}, 1'b1};
        rd_ptr_gray                                <= bin2gray(rd_ptr_bin + {{PTR_W{1'b0}}, 1'b1});
        m_axis_tvalid                              <= 1'b1;
      end else if (m_axis_tready) begin
        m_axis_tvalid <= 1'b0;
      end
    end
  end

  always_ff @(posedge m_axis_aclk or negedge m_axis_aresetn) begin
    if (!m_axis_aresetn) begin
      wr_ptr_gray_s1 <= '0;
      wr_ptr_gray_s2 <= '0;
    end else begin
      wr_ptr_gray_s1 <= wr_ptr_gray;
      wr_ptr_gray_s2 <= wr_ptr_gray_s1;
    end
  end

endmodule
