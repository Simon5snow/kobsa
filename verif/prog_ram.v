// Modèle comportemental, pour lockstep.py et replay.py. En silicium : src/prog_ram.v (macros IHP), même latence.
module prog_ram(input wire clk, ce, we, input wire [7:0] a, input wire [79:0] d, output reg [79:0] q);
  reg [79:0] mem[0:255];
  always @(posedge clk) if (ce) begin if (we) mem[a]<=d; else q<=mem[a]; end
endmodule
