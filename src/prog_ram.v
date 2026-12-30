// Mémoire de programme : 256 mots de 80 bits, macros SRAM IHP 256x64 et 256x16 côte à côte.
// Lecture en un cycle ; une écriture ne change pas q.
`default_nettype none
module prog_ram(input wire clk, ce, we, input wire [7:0] a, input wire [79:0] d, output wire [79:0] q);
  RM_IHPSG13_1P_256x64_c2_bm_bist lo (.A_CLK(clk), .A_MEN(ce), .A_WEN(we), .A_REN(~we), .A_ADDR(a), .A_DIN(d[63:0]), .A_DLY(1'b1), .A_DOUT(q[63:0]), .A_BM(64'hFFFF_FFFF_FFFF_FFFF),
    .A_BIST_CLK(1'b0), .A_BIST_EN(1'b0), .A_BIST_MEN(1'b0), .A_BIST_WEN(1'b0), .A_BIST_REN(1'b0), .A_BIST_ADDR(8'd0), .A_BIST_DIN(64'd0), .A_BIST_BM(64'd0));
  RM_IHPSG13_1P_256x16_c2_bm_bist hi (.A_CLK(clk), .A_MEN(ce), .A_WEN(we), .A_REN(~we), .A_ADDR(a), .A_DIN(d[79:64]), .A_DLY(1'b1), .A_DOUT(q[79:64]), .A_BM(16'hFFFF),
    .A_BIST_CLK(1'b0), .A_BIST_EN(1'b0), .A_BIST_MEN(1'b0), .A_BIST_WEN(1'b0), .A_BIST_REN(1'b0), .A_BIST_ADDR(8'd0), .A_BIST_DIN(16'd0), .A_BIST_BM(16'd0));
endmodule
`default_nettype wire
