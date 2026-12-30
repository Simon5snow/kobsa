"""RTL contre modèle, cycle par cycle : programmes de protocole réels et programmes aléatoires."""
import sys,os,random,subprocess
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H+'/../model',H]
from core import *;from programs import *
TB='''`timescale 1ns/1ps
module tb; reg clk=0,rst_n=0; always #5 clk=~clk; reg [76:0] P[0:255]; reg [35:0] LW[0:15]; reg [39:0] RL[0:0]; reg lwe=0,rwe=0; wire rov; wire [15:0] hit,viol; reg [24:0] C[0:3]; reg [137:0] S[0:%d]; reg [127:0] E[0:%d];
reg we=0,cw=0; reg [7:0] a; reg [76:0] wd; reg [1:0] cg; reg [24:0] c; reg [137:0] s=0; wire [3:0] lt; wire [3:0] pop,rv,lost,und; wire [31:0] rd; wire ov; wire [15:0] o,oe;
ockham_core u(clk,rst_n,we,a,wd,cw,cg,c[7:0],c[23:8],c[24],1'b0,16'h0,16'h0,s[15:0],s[19:16],s[51:20],pop,rv,rd,lost,und,ov,lt,lwe,a[3:0],LW[a[3:0]][35],LW[a[3:0]][34:0],rwe,RL[0][39:36],RL[0][15:0],RL[0][31:16],RL[0][35:32],rov,hit,viol,o,oe);
integer i,err=0; reg [15:0] o0,oe0; wire [117:0] got={o,oe,pop,rv,rd,lost,und,ov,lt,hit,viol,rov};
initial begin $readmemh("prog.hex",P);$readmemh("cfg.hex",C);$readmemh("law.hex",LW);$readmemh("rl.hex",RL);$readmemh("stim.hex",S);$readmemh("exp.hex",E);
 repeat(2) @(negedge clk); for(i=0;i<256;i=i+1) begin we=1;a=i;wd=P[i];@(negedge clk);end we=0; rst_n=1;
 for(i=0;i<4;i=i+1) begin cw=C[i][24];cg=i;c=C[i]; if(cw) force u.en=0; @(negedge clk); end cw=0; for(i=0;i<16;i=i+1) begin lwe=1;a=i;@(negedge clk);end lwe=0; rwe=1; @(negedge clk); rwe=0; u.lw.out=16'h%04x; u.lw.oe=16'h%04x; release u.en; u.en={C[3][24],C[2][24],C[1][24],C[0][24]}; u.h[0]=0;u.h[1]=0;u.h[2]=0;u.h[3]=0;u.h[4]=0;u.h[5]=0;u.h[6]=0;u.h[7]=0;
 for(i=0;i<%d;i=i+1) begin s=S[i]; we=s[137]; a=s[136:129]; wd=s[128:52]; #1; if(got!==E[i][117:0]) begin err=err+1; if(err<4) $display("ECART cycle %%0d rtl=%%h modele=%%h",i,got,E[i][117:0]); end @(negedge clk); end
 $display("RESULT %%0d",err); $finish; end endmodule'''
def run(recs,cfg,stim,rtl=H+'/../src/ockham_core.v',tmp='/tmp/lk',extra=(),laws=(),rl=None,pin0=(0,0)):
    os.makedirs(tmp,exist_ok=True);c=Core();c.prog=recs+[IDLE]*(NS-len(recs))
    for g,x in enumerate(cfg):
        if x: c.entry[g],c.own[g]=x;c.en|=1<<g
    c.law=(list(laws)+[None]*NL)[:NL]
    if rl: c.relay(*rl)
    c.out,c.oe=pin0
    E=[];S=[]
    for pins,tx,wr in stim:
        o,oe,ov,lt,hv=c.out,c.oe,c.over,c.late,(c.hit,c.viol,c.rov);p=c.step(pins,tx,wr);w=o
        for v,b in((oe,16),(p,4),(sum(x[0]<<i for i,x in enumerate(c.rx)),4),(sum(x[1]<<8*i for i,x in enumerate(c.rx)),32),(c.lost,4),(c.undec,4),(ov,1),(lt,4),(hv[0],16),(hv[1],16),(hv[2],1)): w=w<<b|v
        E.append(w);S.append(pins|sum((x is not None)<<i for i,x in enumerate(tx))<<16|sum((x or 0)<<8*i for i,x in enumerate(tx))<<20|((1<<85|wr[0]<<77|wr[1])<<52 if wr else 0))
    wr=lambda f,l:open(tmp+'/'+f,'w').write('\n'.join('%x'%x for x in l))
    wr('prog.hex',[encode(r) for r in recs+[IDLE]*(NS-len(recs))]);wr('cfg.hex',[(1<<24|x[1]<<8|x[0]) if x else 0 for x in cfg]);wr('law.hex',[(1<<35|enc_law(l)) if l else 0 for l in c.law]);wr('rl.hex',[((1<<len(rl[0]))-1)<<36|rl[2]<<32|sum(p<<4*i for i,p in enumerate((list(rl[1])+[0]*4)[:4]))<<16|sum(p<<4*i for i,p in enumerate((list(rl[0])+[0]*4)[:4])) if rl else 0]);wr('stim.hex',S);wr('exp.hex',E)
    n=len(S);open(tmp+'/tb.v','w').write(TB%(n-1,n-1,*pin0,n))
    subprocess.run(['iverilog','-g2012','-o','t',*extra,rtl,os.path.join(os.path.dirname(rtl) if os.path.exists(os.path.dirname(rtl)+'/laws.v') else H+'/../src','laws.v'),H+'/prog_ram.v','tb.v'],cwd=tmp,check=True,stderr=subprocess.DEVNULL)
    r=subprocess.run(['vvp','t'],cwd=tmp,capture_output=True,text=True).stdout
    return int(r.split('RESULT ')[1].split()[0]),r,c
def rnd(R,n=1500):
    lim=R.choice([6,24,256])
    def rec():
        r={k:R.randrange(1<<b) for k,b in FIELDS}
        r['e']=R.choice([0,0,0,1]);r['tmin']=R.randrange(6);r['tmax']=R.choice([R.randrange(20),R.randrange(20),R.randrange(8,40),255]);r['pb']=R.randrange(21)
        r['ne'],r['nt']=R.randrange(lim),R.randrange(lim);r['win']=int(R.random()<.15);r['pa']=R.randrange(4)
        if R.random()<.5: r['q']=0
        if r['mode']==FORK and R.random()<.5: r['mode']=EVT
        if r['ev']==0 and r['tmax']==255: r['tmax']=3
        r['oa'],r['ob']=R.randrange(7),R.randrange(7);return r
    st=[];p=0
    for _ in range(n):
        if R.random()<.35: p^=1<<R.randrange(4)
        if R.random()<.1: p^=1<<R.randrange(16)
        st.append((p,[R.randrange(256) if R.random()<.6 else None for _ in range(4)],(R.randrange(lim),encode(rec())) if R.random()<.02 else None))
    return [rec() for _ in range(256)],[(R.randrange(lim),R.randrange(1<<16)) if R.random()<.8 else None for _ in range(4)],st
def rlaws(R):
    if R.random()<.25: return [],None
    few=R.randrange(2,8)
    def one():
        l={k:R.randrange(1<<b) for k,b in LAW};l['tp'],l['bp'],l['cp']=(R.randrange(few) for _ in range(3));l['min']=R.choice([1,2,3,R.randrange(1,40)]);l['ct'],l['cb']=R.choice([0,0,1,2]),R.choice([0,0,1,2])
        l['te'],l['be']=R.randrange(1,4),R.randrange(1,4);return l
    p=R.sample(range(16),8);k=R.randrange(1,5)
    return [one() if R.random()<.8 else None for _ in range(16)],(p[:k],p[4:4+k],0) if R.random()<.5 else None
def directed():
    """Cas que le hasard n'atteint pas : attente > 8 cycles, état immédiat en retard, saturation du chronomètre."""
    no=[None]*4
    a=Prog();a('x',t=4,to='y');a('y',ev=RISE,pa=0,ign=1,to='x')                     # écritures en rafale : la SRAM est occupée
    w=(200,0);yield 'attente',a.link()+[IDLE]*0,[(0,0),None,None,None],[(0,no,w if 2<i<30 else None) for i in range(60)]
    b=Prog();b('x',t=20,to='y');b('y',to='z');b('z',t=30,to='x')
    yield 'immédiat',b.link(),[(0,0),None,None,None],[(0,no,w if 2<i<30 else None) for i in range(200)]
    c=Prog();c('x',ev=RISE,pa=0,win=(12800,16000),ign=1,to='y',alt='x');c('y',t=9,drv=[(1,HIGH)],to='x')
    r=c.link();r[0]['tmax']=INF
    yield 'saturation',r,[(0,2),None,None,None],[(int(i>=17000),no,None) for i in range(17100)]
if __name__=='__main__':
    N=int(sys.argv[1]);bad=0;rtl=sys.argv[2] if len(sys.argv)>2 else H+'/../src/ockham_core.v';sat=lat=blk=rep=0
    for nm,p,cf,st in directed():
        e,o,c=run(p,cf,st,rtl=os.path.abspath(rtl),tmp='/tmp/lk%d'%os.getpid())
        if e: bad+=1;print('dirigé',nm,o[:300])
    for i in range(N):
        R=random.Random(i);P=rnd(R);lw,rl=rlaws(R);e,o,c=run(*P,laws=lw,rl=rl,rtl=os.path.abspath(rtl),tmp='/tmp/lk%d'%os.getpid());sat+=c.over;lat+=bool(c.late);blk+=bool(c.hit);rep+=c.rov
        if e: bad+=1;print('graine',i,o[:400]); 
        if bad>2: break
    print(f'{N} programmes, {bad} avec écart ; débordement de jetons exercé dans {sat}, retard signalé dans {lat}, lois ayant bloqué dans {blk}, relais plein dans {rep}')
    sys.exit(bad>0)
