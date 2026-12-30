"""Ockham : format des états (77 bits, mot SRAM de 80) et assembleur."""
# (nom, largeur) du bit de poids faible au bit de poids fort
FIELDS=[('ev',2),('pa',4),('q',2),('pb',5),('tmin',8),('tmax',8),('e',2),('ign',1),('mode',2),('ne',8),('nt',8),
        ('smp',1),('dir',1),('pull',1),('emit',1),('win',1),('ld',1),('n',5),('da',4),('oa',3),('db',4),('ob',3),('wat',1),('sy',1)]
WIDTH=sum(w for _,w in FIELDS); assert WIDTH==77
NONE,RISE,FALL,ANY=range(4)
EVT,FORK,LOOP,BR=range(4)
NOP,LOW,HIGH,Z,DATA,ODDATA,TOGGLE=range(7)
SR15,SR0,TXRDY,ONE,ZERO=16,17,18,19,20
INF=255
def ticks(n):
    """Durée en cycles -> (mantisse, exposant). Arrondi au plus proche."""
    for e in range(4):
        m=round(n/4**e)
        if m<=254: return max(m,1),e
    raise ValueError(f'durée trop longue: {n}')
class Prog:
    def __init__(s): s.st=[];s.lab={}
    def __call__(s,label=None,*,ev=NONE,pa=0,lo=None,hi=None,pb=0,t=None,win=None,forbid=None,ign=0,mode=EVT,to=None,alt=None,
                 smp=None,lsb=0,pull=0,emit=0,commit=0,ld=None,drv=(),wat=0,sync=0):
        """t=durée fixe | win=(tmin,tmax) fenêtre | forbid=n : tout front avant n cycles est fatal."""
        if label: assert label not in s.lab,label; s.lab[label]=len(s.st)
        q=0
        if lo is not None: q,pb=1,lo
        if hi is not None: q,pb=2,hi
        if smp is not None: assert q==0 or pb==smp; pb=smp
        if forbid: m,e=ticks(forbid);tmin,tmax=255,m
        elif win: m,e=ticks(win[1]);tmin,tmax=max(0,int(win[0]/4**e)),m
        elif t: m,e=ticks(t);tmin,tmax=0,m
        elif ev==NONE: tmin,tmax,e=0,1,0
        else: tmin,tmax,e=0,INF,0
        d=list(drv)+[(0,NOP)]*(2-len(drv))
        s.st.append(dict(ev=ev,pa=pa,q=q,pb=pb,tmin=tmin,tmax=tmax,e=e,ign=ign,mode=mode,ne=to,nt=alt,smp=int(smp is not None),dir=lsb,
            pull=pull,emit=emit,win=commit,ld=int(ld is not None),n=ld or 0,da=d[0][0],oa=d[0][1],db=d[1][0],ob=d[1][1],wat=wat,sy=sync))
    def link(s,base=0):
        out=[]
        for i,r in enumerate(s.st):
            r=dict(r)
            for k in('ne','nt'):
                v=r[k]; r[k]=base+(s.lab[v] if v is not None else i)
            out.append(r)
        return out
def encode(r):
    w=0;p=0
    for n,b in FIELDS: assert 0<=r[n]<1<<b,(n,r[n]); w|=r[n]<<p;p+=b
    return w
def decode(w):
    r={}
    for n,b in FIELDS: r[n]=w&((1<<b)-1);w>>=b
    return r

# --- lois : une ligne de datasheet = 35 bits
LAW=[('tp',4),('te',2),('bp',4),('be',2),('min',12),('cp',4),('ct',2),('cb',2),('own',1),('obs',1),('judge',1)]
def law(trig,block,cycles,*,cond=None,at=None,when=None,own=1,obs=1,judge=0):
    """trig/block=(broche,RISE|FALL|ANY). Après trig, block interdit pendant `cycles`.
    cond=broche ; at=niveau exigé au déclenchement ; when=niveau exigé pour bloquer."""
    assert 0<cycles<4096,cycles
    l=dict(tp=trig[0],te=trig[1],bp=block[0],be=block[1],min=cycles,cp=cond or 0,ct=0 if at is None else 1+at,cb=0 if when is None else 1+when,own=own,obs=obs,judge=judge)
    return l
def enc_law(l):
    w=0;p=0
    for n,b in LAW: assert 0<=l[n]<1<<b,(n,l[n]); w|=l[n]<<p;p+=b
    return w
def ns(x,mhz=60): return max(1,-(-x*mhz//1000))
