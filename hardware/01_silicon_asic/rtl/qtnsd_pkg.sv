// QEMWS Stage S1: QTNSD Correlator Shared Package (Q1.15 fixed-point types)
package qtnsd_pkg;
  parameter int DATA_W = 16;
  parameter int ACC_W  = 48;

  typedef struct packed {
    logic signed [DATA_W-1:0] q;
    logic signed [DATA_W-1:0] i;
  } cplx_q15_t;
endpackage
