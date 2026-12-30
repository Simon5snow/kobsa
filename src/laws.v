// Dernière porte avant les broches. Chaque loi : après le front A, le front B est interdit pendant `min` cycles.
// Garantie : aucun front interdit par une loi chargée ne sort, quel que soit le programme.
`default_nettype none
module laws #(parameter N=16) (
  input  wire clk, rst_n,
  input  wire we, input wire [3:0] wa, input wire wv, input wire [34:0] wd,       // wv : loi active
  input  wire [15:0] pins, up, dn, mine,
  input  wire [15:0] want, wval, woe,                                             // fronts demandés : mis en attente, jugés au cycle suivant
  input  wire rl_we, input wire [3:0] rl_en, input wire [15:0] rl_in, rl_out, input wire [3:0] rl_lv, output reg rl_over,
  input  wire pin_we, input wire [15:0] pin_out, pin_oe,
  output reg  [15:0] out, oe, pv, output reg [N-1:0] hit, viol);
  reg [34:0] L [0:N-1]; reg [N-1:0] on; reg [11:0] c [0:N-1];

  reg [15:0] pval, poe;                                                            // valeurs des fronts en attente (pv)

  // --- relais : recopie jusqu'à 4 fils, dans l'ordre, un front à la fois
  reg [3:0] ren; reg [15:0] ri, ro_; reg [3:0] rq [0:15]; reg [3:0] rl, ro, ro_n; reg [4:0] n; reg pop, push; reg [15:0] w, v, o; reg [3:0] lv, df, rp; integer a;
  always @* begin
    w=pv; v=pval; o=poe; ro_n=ro; pop=1'b0; push=1'b0; lv=0; rp=0; df=rq[0]^ro;
    for (a=0;a<4;a=a+1) begin lv[a]=ren[a]&pins[ri[a*4 +: 4]]; rp[a]=ren[a]&pv[ro_[a*4 +: 4]]; end
    if (ren!=0) begin
      if (n!=0 & rp==0) begin
        for (a=3;a>=0;a=a-1) if (df[a] & ((df & ((4'd1<<a)-4'd1))==0)) begin
          ro_n[a]=rq[0][a]; w[ro_[a*4 +: 4]]=1'b1; o[ro_[a*4 +: 4]]=1'b1; v[ro_[a*4 +: 4]]=rq[0][a]; end
        pop = ro_n==rq[0];
      end
      push = lv!=rl;
    end
  end

  // --- lois
  wire [15:0] eff = out | ~oe, nw = v | ~o;
  reg [15:0] mn, r0, f0, blk, dfr, r1, f1, go; reg [N-1:0] cb, ct, bh, th; integer i;
  always @* begin
    mn=mine; for (i=0;i<4;i=i+1) if (ren[i]) mn[ro_[i*4 +: 4]]=1'b1;
    r0=w&nw&~eff; f0=w&~nw&eff; blk=0; dfr=0;
    for (i=0;i<N;i=i+1) begin
      // tp 3:0 te 5:4 bp 9:6 be 11:10 min 23:12 cp 27:24 ct 29:28 cb 31:30 own 32 obs 33 judge 34
      ct[i] = L[i][29:28]==0 | pins[L[i][27:24]]==L[i][29] | (mn[L[i][27:24]] & eff[L[i][27:24]]==L[i][29]);
      cb[i] = L[i][31:30]==0 | pins[L[i][27:24]]==L[i][31] | (mn[L[i][27:24]] & eff[L[i][27:24]]==L[i][31]);
      bh[i] = on[i] & c[i]!=0 & cb[i] & ((L[i][10]&r0[L[i][9:6]]) | (L[i][11]&f0[L[i][9:6]]));
      if (bh[i]) blk[L[i][9:6]]=1'b1;
    end
    r1=r0&~blk; f1=f0&~blk;
    for (i=0;i<N;i=i+1)      // deux fronts liés par une loi ne sortent jamais au même cycle
      if (on[i] & L[i][32] & L[i][3:0]!=L[i][9:6] & ((L[i][4]&r1[L[i][3:0]])|(L[i][5]&f1[L[i][3:0]])) & ((L[i][10]&r1[L[i][9:6]])|(L[i][11]&f1[L[i][9:6]])))
        dfr[L[i][3:0]>L[i][9:6] ? L[i][3:0] : L[i][9:6]]=1'b1;
    go=w&~blk&~dfr;
    for (i=0;i<N;i=i+1)
      th[i] = ct[i] & ((L[i][32]&((L[i][4]&r1[L[i][3:0]]&!dfr[L[i][3:0]])|(L[i][5]&f1[L[i][3:0]]&!dfr[L[i][3:0]]))) | (L[i][33]&((L[i][4]&up[L[i][3:0]])|(L[i][5]&dn[L[i][3:0]]))));
  end
  integer k;
  always @(posedge clk) begin
    if (!rst_n) begin out<=0; oe<=0; pv<=0; on<=0; hit<=0; viol<=0; ren<=4'd0; n<=0; rl_over<=1'b0; rl<=0; ro<=0; end
    else begin
      out<=(out&~go)|(v&go); oe<=(oe&~go)|(o&go); pv<=(w&~go)|want;
      hit<=hit|bh;
      for (k=0;k<N;k=k+1) if (on[k] & c[k]!=0 & cb[k] & L[k][34] & ((L[k][10]&up[L[k][9:6]])|(L[k][11]&dn[L[k][9:6]]))) viol[k]<=1'b1;
      ro<=ro_n; if (ren!=0) rl<=lv;
      if (push & n==5'd16 & !pop) rl_over<=1'b1;
      n<=n+(push & (n!=5'd16 | pop))-pop;
      if (we) on[wa]<=wv;
      if (rl_we) begin ren<=rl_en; rl<=rl_lv; ro<=rl_lv; n<=0; end
      if (pin_we) begin out<=pin_out; oe<=pin_oe; end
    end
    pval<=(v&~want)|(wval&want); poe<=(o&~want)|(woe&want);
    for (k=0;k<16;k=k+1) if (push & k==n-pop) rq[k]<=lv; else if (pop & k<15) rq[k]<=rq[(k+1)&15];
    for (k=0;k<N;k=k+1) c[k] <= (!rst_n | !on[k] | (we & wa==k)) ? 12'd0 : th[k] ? L[k][23:12]-12'd1 : c[k]!=0 ? c[k]-12'd1 : 12'd0;
    if (we) L[wa]<=wd;
    if (rl_we) begin ri<=rl_in; ro_<=rl_out; end
  end
endmodule
`default_nettype wire
