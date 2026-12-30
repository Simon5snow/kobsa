"""Théorème : quels que soient le programme, les entrées et la table, aucun front voulu par la puce ne sort
moins de `min` cycles après le dernier déclenchement d'une loi active. L'âge est compté à part, sans regarder les compteurs du circuit.
Hors théorème : le forçage des broches par l'hôte (pin_we)."""
import subprocess,sys,os
H=os.path.dirname(os.path.abspath(__file__));src=open(H+'/../src/laws.v').read();N=int(os.environ.get('N',4))
if len(sys.argv)>2: assert sys.argv[1] in src,sys.argv[1]; src=src.replace(sys.argv[1],sys.argv[2],1)
P='''
  reg [15:0] pe,pp,pm,pu,pd; reg pv_; reg [N-1:0] nw_, s, sn_, tr, bk, tb; reg [12:0] age [0:N-1]; reg [12:0] an [0:N-1]; integer f;
  initial begin pv_=0; s=0; end
  wire [15:0] er=eff&~pe, ef=~eff&pe;
  function lvl(input [1:0] q, input x, input y, input m); lvl = q==0 | x==q[1] | (m & y==q[1]); endfunction
  always @* for (f=0;f<N;f=f+1) begin
    tb[f] = L[f][32] & ((L[f][4]&er[L[f][3:0]])|(L[f][5]&ef[L[f][3:0]]));
    tr[f] = pv_ & !nw_[f] & on[f] & lvl(L[f][29:28],pp[L[f][27:24]],pe[L[f][27:24]],pm[L[f][27:24]]) & (tb[f] | (L[f][33]&((L[f][4]&pu[L[f][3:0]])|(L[f][5]&pd[L[f][3:0]]))));
    bk[f] = pv_ & !nw_[f] & on[f] & lvl(L[f][31:30],pp[L[f][27:24]],pe[L[f][27:24]],pm[L[f][27:24]]) & ((L[f][10]&er[L[f][9:6]])|(L[f][11]&ef[L[f][9:6]]));
    an[f] = tr[f] ? 13'd1 : &age[f] ? age[f] : age[f]+13'd1; sn_[f]=s[f]|tr[f];
    assume(L[f][23:12]!=0); assume(!pin_we);
    assert(!(bk[f] & s[f] & age[f]<L[f][23:12]));                     // le théorème
    assert(!(bk[f] & tb[f] & L[f][3:0]!=L[f][9:6]));                   // jamais au même cycle
    assert(!(sn_[f] & on[f] & {2'b0,c[f]}+{1'b0,an[f]} < L[f][23:12]));       // invariant auxiliaire
  end
  always @(posedge clk) begin pv_<=rst_n; pe<=eff; pp<=pins; pm<=mn; pu<=up; pd<=dn;
    for (f=0;f<N;f=f+1) begin nw_[f]<=we & wa==f; age[f]<=an[f]; s[f]<=sn_[f] & on[f] & rst_n & !(we & wa==f); end end
endmodule'''
src=src.replace('parameter N=16','parameter N=%d'%N).replace('endmodule',P.replace("lvl(input [1:0] q","lvl(input [1:0] q"),1)
# niveau exigé : 1 -> bas, 2 -> haut ; bit 1 du code = niveau
d='/tmp/fl%d'%os.getpid();os.makedirs(d);open(d+'/f.v','w').write(src)
r=subprocess.run(['yowasp-yosys','-p','read_verilog -formal -sv f.v; hierarchy -top laws; proc; flatten; opt; memory -nordff; opt; chformal -lower; async2sync; dffunmap; opt_clean; select -assert-min 3 t:$assert; sat -tempinduct -prove-asserts -set-assumes -seq 1 -maxsteps 3 -verify -timeout 500 laws'],cwd=d,capture_output=True,text=True)
ok=r.returncode==0 and 'Induction step proven: SUCCESS!' in r.stdout
print('PROUVÉ' if ok else 'NON PROUVÉ : '+(r.stdout+r.stderr).strip().splitlines()[-1]);sys.exit(not ok)
