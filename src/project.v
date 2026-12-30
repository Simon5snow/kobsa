/*
 * Copyright (c) 2026 Simon Perrin
 * SPDX-License-Identifier: Apache-2.0
 */

// Sommet MINIMAL, pour le premier placement-routage. Provisoire : le vrai port hôte et les FIFO le remplaceront.
//
// Port série : ui_in[0]=sck, ui_in[1]=sdi, ui_in[2]=cs_n (sck sous clk/4), uo_out[4]=sdo.
//   cs_n descend : l'état est capturé dans le registre à décalage. Chaque front montant de sck décale d'un bit, poids fort d'abord.
//   cs_n monte   : la commande reçue {cmd 4, adresse 8, donnée 77} est exécutée.
//   1 programme[adresse]  2 groupe  3 broches au repos  4 loi  5 relais  6 octet à émettre  7 efface les octets reçus
// Broches du moteur : 0-7 = uio, 8-11 = entrées ui_in[7:4] et sorties uo_out[3:0], 12-15 = internes.
`default_nettype none
module tt_um_simon5snow_ockham (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);
  reg [1:0] rs; wire rn = rs[1];
  always @(posedge clk) rs <= {rs[0], rst_n};

  // --- synchroniseurs
  wire [15:0] out, oe; reg [11:0] p1, p2; reg [2:0] h1, h2, h3;
  always @(posedge clk) begin p1 <= {ui_in[7:4], uio_in}; p2 <= p1; h1 <= ui_in[2:0]; h2 <= h1; h3 <= rn ? h2 : 3'b100; end
  wire rise = h2[0] & !h3[0] & !h2[2], start = !h2[2] & h3[2], stop = h2[2] & !h3[2];

  // --- registre à décalage et commandes
  reg [88:0] s; reg go; wire [88:0] st;
  always @(posedge clk) begin go <= rn & stop; if (start) s <= st; else if (rise) s <= {s[87:0], h2[1]}; end
  wire [3:0] cmd = s[88:85]; wire [7:0] ad = s[84:77]; wire [76:0] dt = s[76:0];

  // --- un octet tampon par groupe et par sens
  reg [3:0] txr, rxf, lst, und; reg [31:0] txd, rxd; wire [3:0] pop, rv, lost, und_, late; wire [31:0] rd; wire over, rlo; wire [15:0] hit, viol; integer i;
  always @(posedge clk) begin
    for (i=0; i<4; i=i+1) begin
      if (go & cmd==4'd6 & ad[1:0]==i[1:0]) begin txr[i] <= 1'b1; txd[i*8 +: 8] <= dt[7:0]; end else if (pop[i]) txr[i] <= 1'b0;
      if (rv[i]) begin rxf[i] <= 1'b1; rxd[i*8 +: 8] <= rd[i*8 +: 8]; end else if (go & cmd==4'd7 & dt[i]) rxf[i] <= 1'b0;
      if (lost[i]) lst[i] <= 1'b1; if (und_[i]) und[i] <= 1'b1;
    end
    if (!rn) begin txr <= 4'd0; rxf <= 4'd0; lst <= 4'd0; und <= 4'd0; end
  end
  assign st = {rxf, rxd, txr, lst, und, late, over, rlo, hit, viol, 3'b0};

  ockham_core core (.clk(clk), .rst_n(rn),
    .we(go & cmd==4'd1), .waddr(ad), .wdata(dt),
    .cfg_we(go & cmd==4'd2), .cfg_g(ad[1:0]), .cfg_entry(dt[7:0]), .cfg_own(dt[23:8]), .cfg_en(dt[24]),
    .pin_we(go & cmd==4'd3), .pin_out(dt[15:0]), .pin_oe(dt[31:16]),
    .law_we(go & cmd==4'd4), .law_a(ad[3:0]), .law_on(dt[35]), .law_d(dt[34:0]),
    .rl_we(go & cmd==4'd5), .rl_en(dt[39:36]), .rl_in(dt[15:0]), .rl_out(dt[31:16]), .rl_lv(dt[35:32]), .rl_over(rlo),
    .pins({out[15:12], p2}), .tx_rdy(txr), .tx_data(txd), .tx_pop(pop), .rx_vld(rv), .rx_data(rd),
    .lost(lost), .undecided(und_), .overflow(over), .late(late), .law_hit(hit), .law_viol(viol), .out(out), .oe(oe));

  assign uio_out = out[7:0]; assign uio_oe = oe[7:0];
  assign uo_out = {|rxf, |{lst, late, over, rlo}, &txr, s[88], out[11:8]};
  wire _unused = &{ena, ui_in[3], oe[15:8], 1'b0};
endmodule
`default_nettype wire
