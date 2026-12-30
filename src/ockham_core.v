// Ockham : moteur de protocoles à hypothèses temporisées.
// K jetons parcourent S états. Chaque jeton est une hypothèse sur le bus.
// Invariant : un groupe agit sur l'extérieur (broche, FIFO) seulement s'il lui reste une hypothèse.
`default_nettype none
module ockham_core #(parameter K=6, G=4) (
  input  wire         clk, rst_n,
  input  wire         we, input wire [7:0] waddr, input wire [76:0] wdata,   // mémoire de programme
  input  wire         cfg_we, input wire [1:0] cfg_g, input wire [7:0] cfg_entry, input wire [15:0] cfg_own, input wire cfg_en,
  input  wire         pin_we, input wire [15:0] pin_out, pin_oe,             // niveau de repos des broches
  input  wire [15:0]  pins,                                                  // déjà synchronisées
  input  wire [G-1:0] tx_rdy, input wire [G*8-1:0] tx_data, output reg [G-1:0] tx_pop,
  output reg  [G-1:0] rx_vld, output reg [G*8-1:0] rx_data,
  output reg  [G-1:0] lost, undecided, output reg overflow, output reg [G-1:0] late,
  input  wire         law_we, input wire [3:0] law_a, input wire law_on, input wire [34:0] law_d,
  input  wire         rl_we, input wire [3:0] rl_en, input wire [15:0] rl_in, rl_out, input wire [3:0] rl_lv, output wire rl_over,
  output wire [15:0]  law_hit, law_viol,
  output wire [15:0]  out, oe);

  localparam KB=$clog2(K);
  // --- lecture SRAM : une par cycle, demandes d'abord, préchargement ensuite. L'écriture a priorité.
  reg fl; reg [KB-1:0] fs; reg [7:0] fa; reg rq; reg [KB-1:0] rs_; reg [7:0] ra; wire [79:0] md;
  prog_ram ram(.clk(clk), .ce(we|rq), .we(we), .a(we ? waddr : ra), .d({3'b0,wdata}), .q(md));

  reg [G-1:0] en; reg [7:0] entry [0:G-1]; reg [15:0] own [0:G-1];
  reg [15:0] h [0:7]; wire [15:0] q = h[0];         // historique des broches
  wire [8*16-1:0] hf = {h[7],h[6],h[5],h[4],h[3],h[2],h[1],h[0]};
  reg v[0:K-1], w[0:K-1], rv[0:K-1], fr[0:K-1], pfv[0:K-1]; reg [7:0] pc[0:K-1], pfa[0:K-1]; reg [13:0] t[0:K-1]; reg [15:0] sr[0:K-1]; reg [4:0] cnt[0:K-1]; reg [1:0] g[0:K-1];
  wire [15:0] up = pins & ~q, dn = ~pins & q;
  // Deux bancs par jeton : l'état courant et le préchargé. Les échanger retourne `cur`, sans déplacer un bit.
  // Le mot lu en SRAM passe un cycle dans `mdr`, puis va au banc `wb` : le choix du banc, tardif, est déjà en registre.
  reg [76:0] b0[0:K-1], b1[0:K-1], mdr; reg [K-1:0] cur, sm, wp, wb;   // sm : l'état courant est encore dans mdr

  // --- décision locale de chaque jeton
  wire [K-1:0] vv, ww, fire, die, tmo, lv, solo, winq, pre_, crowd, slow, dem, pre, sb, xmv, xpf, xfa, cfa, tfa, fh;
  wire [7:0] prd [0:K-1], xpc [0:K-1];
  wire [76:0] r [0:K-1]; wire [1:0] gg [0:K-1];
  reg [G-1:0] any, one, two;                       // occupation des groupes
  wire [15:0] pv; reg [15:0] want, wval, woe, mine;
  laws lw(.clk(clk),.rst_n(rst_n),.we(law_we),.wa(law_a),.wv(law_on),.wd(law_d),.pins(pins),.up(up),.dn(dn),.mine(mine),.want(want),.wval(wval),.woe(woe),
    .rl_we(rl_we),.rl_en(rl_en),.rl_in(rl_in),.rl_out(rl_out),.rl_lv(rl_lv),.rl_over(rl_over),.pin_we(pin_we),.pin_out(pin_out),.pin_oe(pin_oe),
    .out(out),.oe(oe),.pv(pv),.hit(law_hit),.viol(law_viol));
  integer a;
  always @* begin any=0; one=0; two=0;
    for (a=0;a<K;a=a+1) if (v[a]) begin any[g[a]]=1'b1; if (!w[a]) begin two[g[a]]=two[g[a]]|one[g[a]]; one[g[a]]=1'b1; end end
  end
  // consensus : toutes les hypothèses vivantes du groupe demandent la même chose au même cycle
  wire [25:0] sg [0:K-1]; reg [G-1:0] una; reg [K-1:0] ld; reg [25:0] ls [0:G-1]; reg [G-1:0] sn; integer u;
  always @* begin sn=0; ld=0; una=one; for (u=0;u<G;u=u+1) ls[u]=0;
    for (u=0;u<K;u=u+1) if (v[u] & !w[u] & !sn[g[u]]) begin sn[g[u]]=1'b1; ld[u]=1'b1; ls[g[u]]=sg[u]; end
    for (u=0;u<K;u=u+1) if (v[u] & !w[u] & !(pre_[u] & sg[u]==ls[g[u]])) una[g[u]]=1'b0;
  end
  genvar i;
  generate for (i=0;i<K;i=i+1) begin : tk
    wire [76:0] m = sm[i] ? mdr : cur[i] ? b1[i] : b0[i]; wire act = v[i] & rv[i]; assign r[i]=m; assign gg[i]=g[i]; assign vv[i]=v[i]; assign ww[i]=w[i];
    wire [1:0] ev=m[1:0]; wire [3:0] pa=m[5:2]; wire [1:0] qs=m[7:6]; wire [4:0] pb=m[12:8];
    wire [7:0] m0=m[20:13], m1=m[28:21]; wire [1:0] e=m[30:29]; wire ign=m[31]; wire [1:0] mode=m[33:32];
    wire pull=m[52], win=m[54];
    wire [13:0] lo = {6'b0,m0} << {e,1'b0}, hi = {6'b0,m1} << {e,1'b0};
    wire inf = &m1, forbid = m0>m1, rdy = tx_rdy[g[i]];
    assign lv[i] = !pb[4] ? pins[pb[3:0]] : pb==16 ? sr[i][15] : pb==17 ? sr[i][0] : pb==18 ? rdy : pb==19;
    wire qok = qs==2'd1 ? !lv[i] : qs==2'd2 ? lv[i] : 1'b1;
    assign solo[i] = one[g[i]] & !two[g[i]] & !w[i];
    wire edg = (ev[0]&up[pa]) | (ev[1]&dn[pa]);
    wire good = edg & t[i]>=lo & (inf | t[i]<=hi) & !forbid & qok;
    wire bad = edg & !good & !ign;
    wire at = t[i]==hi & !inf & !good & !bad;
    wire due = t[i]>=hi & !inf;
    wire drv = m[67:65]!=0 | m[74:72]!=0, busy = |(pv & own[g[i]]);
    wire hold = (pull & !ign & !rdy) | (busy & (drv | m[76]));
    assign pre_[i] = act & (|ev ? good | (at & mode!=0 & forbid) : due & qok & !hold);
    wire need = pull & !ign & ev==0;
    assign fire[i] = pre_[i] & !(need & !(solo[i] | win | (una[g[i]] & !w[i])));
    assign crowd[i] = pre_[i] & |ev & busy & drv;
    wire dbit = m[51] ? sr[i][0] : sr[i][15];
    assign sg[i] = {m[74:72],m[71:68],m[67:65],m[64:61],m[51],m[53],m[52],dbit,m[53] ? (m[51] ? sr[i][15:8] : sr[i][7:0]) : 8'h0};
    assign tmo[i]  = act & |ev & at & mode==0;
    assign die[i]  = act & (|ev ? bad | (at & mode!=0 & !forbid) : due & !qok & !ign);
    assign winq[i] = fire[i] & win;
    // un front raté pendant l'attente de la SRAM est signalé, jamais ignoré
    wire [7:0] hb; wire [6:0] miss; genvar z;
    for (z=0;z<8;z=z+1) begin : hh assign hb[z] = hf[z*16 + pa]; end
    for (z=0;z<7;z=z+1) begin : mm assign miss[z] = ((ev[0]&hb[z]&!hb[z+1]) | (ev[1]&!hb[z]&hb[z+1])) & t[i] > z+1; end
    assign slow[i] = act & fr[i] & (|ev ? (t[i]>8 | |miss) : (t[i]>hi & m1>1 & !inf));
    // toutes les destinations possibles sont comparées d'avance ; la décision, tardive, ne fait que choisir
    assign sb[i] = tmo[i] | (mode==2 & cnt[i]==0) | (mode==3 & lv[i]);
    wire [7:0] ne = m[41:34], nx = m[49:42]; wire flh = fl & fs==i;
    assign xpc[i] = sb[i] ? nx : ne;
    assign xmv[i] = sb[i] ? nx!=pc[i] : ne!=pc[i];
    assign xpf[i] = pfv[i] & (sb[i] ? nx==pfa[i] : ne==pfa[i]);
    assign xfa[i] = sb[i] ? nx==fa : ne==fa;
    assign cfa[i] = pc[i]==fa; assign tfa[i] = nx==fa; assign fh[i] = flh;
    assign prd[i] = mode==2 & cnt[i]==0 ? m[49:42] : m[41:34];
    assign dem[i] = v[i] & !rv[i] & !(fl & fs==i & fa==pc[i]);
    assign pre[i] = act & prd[i]!=pc[i] & !(pfv[i] & pfa[i]==prd[i]) & !(fl & fs==i & fa==prd[i]);
  end endgenerate

  integer y;
  always @* begin mine=0; for (y=0;y<G;y=y+1) if (en[y]) mine=mine|own[y]; end
  integer c;
  always @* begin rq=1'b0; rs_=0; ra=0;
    for (c=K-1;c>=0;c=c-1) if (pre[c]) begin rq=1'b1; rs_=c; ra=prd[c]; end
    for (c=K-1;c>=0;c=c-1) if (dem[c]) begin rq=1'b1; rs_=c; ra=pc[c]; end
  end

  // --- arbitrage : victoire, effets de bord, création de jetons
  reg [K-1:0] isw, dead, okk, doo, nv, nw; reg un; reg [G-1:0] haw;
  reg [7:0] npc[0:K-1], npfa[0:K-1]; reg [K-1:0] nrv, nfr, npfv, go, mv, ncur, nsm, nwp, nwb, hfa; reg [13:0] nt[0:K-1]; reg [15:0] nsr[0:K-1]; reg [4:0] ncnt[0:K-1]; reg [1:0] ng[0:K-1];
  reg [K-1:0] fk; reg [K:0] cn, rk [0:K-1], fl_; reg [K:0] sel; reg full, d, val, drvn, rs; reg [1:0] rg; reg [G-1:0] left; reg [3:0] pn; reg [2:0] op; reg [7:0] b;
  integer j, k, x;
  always @* begin
    haw=0; isw=0;
    for (j=0;j<K;j=j+1) if (winq[j] & !haw[gg[j]]) begin haw[gg[j]]=1'b1; isw[j]=1'b1; end
    want=0; wval=0; woe=0; un=1'b0; doo=0; tx_pop=0; rx_vld=0; rx_data=0; undecided=0;
    d=0; val=0; drvn=0; pn=0; op=0; b=0; dead=0; okk=0;
    for (j=0;j<K;j=j+1) begin
      dead[j] = die[j] | (haw[gg[j]] & !isw[j]);
      un = una[gg[j]] & !ww[j] & !haw[gg[j]];
      okk[j]  = solo[j] | isw[j] | un;          // décidé, ou unanime
      doo[j]  = okk[j] & (!un | ld[j]);         // un seul exécute
      nv[j]=vv[j] & !dead[j]; nw[j]=ww[j] & !isw[j]; npc[j]=pc[j]; ng[j]=gg[j]; nsr[j]=sr[j]; ncnt[j]=cnt[j];
      npfa[j]=pfa[j]; npfv[j]=pfv[j]; nrv[j]=rv[j]; nfr[j]=1'b0;
      nt[j] = &t[j] ? t[j] : t[j]+14'd1;
      go[j]=nv[j] & (fire[j]|tmo[j]); mv[j]=go[j] & xmv[j]; ncur[j]=cur[j]; hfa[j]=nv[j] & (go[j] ? xfa[j] : cfa[j]);
      if (go[j]) begin nt[j]=14'd1; npc[j]=xpc[j]; end
      if (nv[j] & fire[j]) begin
        d = r[j][51] ? sr[j][0] : sr[j][15];
        for (x=0;x<2;x=x+1) begin
          pn = x ? r[j][71:68] : r[j][64:61]; op = x ? r[j][74:72] : r[j][67:65];
          if (op!=0 & doo[j] & own[gg[j]][pn]) begin
            case (op) 3'd2: val=1'b1; 3'd3: val=out[pn]; 3'd4: val=d; 3'd6: val=!out[pn]; default: val=1'b0; endcase
            drvn = op==3 ? 1'b0 : op==5 ? !d : 1'b1;
            want[pn]=1'b1; wval[pn]=val; woe[pn]=drvn;
          end
        end
        if ((r[j][67:65]!=0 | r[j][74:72]!=0 | r[j][53] | r[j][52]) & !okk[j]) undecided[gg[j]]=1'b1;
        if (r[j][53] & doo[j]) begin rx_vld[gg[j]]=1'b1; rx_data[gg[j]*8 +: 8] = r[j][51] ? sr[j][15:8] : sr[j][7:0]; end
        if (r[j][50]) nsr[j] = r[j][51] ? {lv[j],sr[j][15:1]} : {sr[j][14:0],lv[j]};
        if (r[j][52]) begin
          b=8'hff; if (tx_rdy[gg[j]] & okk[j]) begin tx_pop[gg[j]]=1'b1; b=tx_data[gg[j]*8 +: 8]; end
          nsr[j] = r[j][51] ? {8'h00,b} : {b,8'h00};
        end
        if (r[j][33:32]==2 & cnt[j]!=0) ncnt[j]=cnt[j]-5'd1;
        if (r[j][55]) ncnt[j]=r[j][60:56];
      end
      if (mv[j]) begin                                 // entrée dans un nouvel état ; échange avec le préchargé
        if (xpf[j]) begin ncur[j]=!cur[j]; npfa[j]=pc[j]; end
        else nrv[j]=1'b0;
      end
    end
    // jetons créés : fourches, puis au plus un redémarrage de groupe vide
    left=0; for (j=0;j<K;j=j+1) if (nv[j] & !nw[j]) left[ng[j]]=1'b1;
    // la n-ième demande reçoit la n-ième place libre ; rangs en code 1 parmi n. rk ne dépend que de l'état présent.
    fl_=1; for (k=0;k<K;k=k+1) begin rk[k]=vv[k] ? 0 : fl_; if (!vv[k]) fl_=fl_<<1; end
    rs=1'b0; rg=0; for (j=G-1;j>=0;j=j-1) if (en[j] & !any[j]) begin rs=1'b1; rg=j; end
    full=0; cn=1;
    for (j=0;j<=K;j=j+1) begin
      if (j<K) fk[j%K]=vv[j%K] & !dead[j%K] & fire[j%K] & r[j%K][33:32]==1;
      sel[j]= j<K ? fk[j%K] : rs;
      for (k=0;k<K;k=k+1) if (sel[j] & |(cn & rk[k])) begin
        nv[k]=1'b1; nt[k]=14'd1; nrv[k]=1'b0;
        if (j<K) begin npc[k]=r[j%K][49:42]; hfa[k]=tfa[j%K]; nsr[k]=nsr[j%K]; ncnt[k]=ncnt[j%K]; ng[k]=gg[j%K]; nw[k]=r[j%K][75]; if (!r[j%K][75]) left[gg[j%K]]=1'b1; end
        else begin npc[k]=entry[rg]; hfa[k]=entry[rg]==fa; nsr[k]=0; ncnt[k]=0; ng[k]=rg; nw[k]=1'b0; left[rg]=1'b1; end
      end
      if (sel[j]) begin for (k=0;k<=K;k=k+1) if (fl_[k] & |(cn>>k)) full=1'b1; cn=cn<<1; end
    end
    lost = one & ~left;
    for (j=0;j<K;j=j+1) begin nsm[j]=1'b0; nwp[j]=1'b0; nwb[j]=!ncur[j]; if (fh[j]) begin
      if (hfa[j]) begin if (!nrv[j]) begin nsm[j]=1'b1; nwp[j]=1'b1; nwb[j]=ncur[j]; nrv[j]=1'b1; nfr[j]=1'b1; end end
      else begin nwp[j]=1'b1; npfa[j]=fa; npfv[j]=1'b1; end
    end end
  end

  integer n;
  always @(posedge clk) begin
    h[0]<=rst_n ? pins : 16'h0; for (n=1;n<8;n=n+1) h[n]<=rst_n ? h[n-1] : 16'h0;
    fs<=rs_; fa<=ra; mdr<=md[76:0]; wb<=nwb;
    if (!rst_n) begin en<=0; overflow<=0; late<=0; fl<=1'b0; for (n=0;n<K;n=n+1) begin v[n]<=1'b0; pfv[n]<=1'b0; end cur<=0; sm<=0; wp<=0; end
    else begin
      cur<=ncur; sm<=nsm; wp<=nwp;
      if (full) overflow<=1'b1; fl<=rq & !we; for (n=0;n<K;n=n+1) begin if (slow[n] | (crowd[n] & fire[n])) late[g[n]]<=1'b1; pfv[n]<=npfv[n]; end
      for (n=0;n<K;n=n+1) v[n] <= nv[n] & en[ng[n]];
      if (cfg_we) begin en[cfg_g]<=cfg_en; entry[cfg_g]<=cfg_entry; own[cfg_g]<=cfg_own; end
    end
    for (n=0;n<K;n=n+1) begin w[n]<=nw[n]; pc[n]<=npc[n]; t[n]<=nt[n]; sr[n]<=nsr[n]; cnt[n]<=ncnt[n]; g[n]<=ng[n]; rv[n]<=nrv[n]; fr[n]<=nfr[n]; pfa[n]<=npfa[n]; if (wp[n] & !wb[n]) b0[n]<=mdr; if (wp[n] & wb[n]) b1[n]<=mdr; end
  end
endmodule

// Modèle comportemental. En silicium : macros SRAM IHP 256x64 et 256x16, même latence (1 cycle).
module prog_ram(input wire clk, ce, we, input wire [7:0] a, input wire [79:0] d, output reg [79:0] q);
  reg [79:0] mem[0:255];
  always @(posedge clk) if (ce) begin if (we) mem[a]<=d; else q<=mem[a]; end
endmodule
`default_nettype wire
