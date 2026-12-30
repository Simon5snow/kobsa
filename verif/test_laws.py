import sys,os,random
sys.path[:0]=[os.path.join(os.path.dirname(__file__),'../model'),os.path.dirname(__file__)]
from test_protocols import *;from lawcheck import check
def put(c,T): c.law=(list(T.values())+[None]*NL)[:NL]
def i2c(speed,stretch=0,drop=None,n=2,seed=0,hold=None):
    R=random.Random(seed);b=Bench();b.load(i2c_ctrl_law(0,1),0,[0,1]);T=i2c_table(0,1,speed)
    if hold: T['tHD;DAT']=law((0,FALL),(1,ANY),hold)
    put(b.c,{k:v for k,v in T.items() if k!=drop});e=Eeprom(stretch=stretch);x=e.mem[0x10:0x12]
    d=[R.randrange(256) for _ in range(n)];W=lambda v:[WRITE,v]
    b.tx[0]=[START]+W(0xa0)+W(0x10)+[START]+W(0xa1)+[READ,0,READ,128,STOP]+[START]+W(0xa0)+W(0x20)+sum((W(v) for v in d),[])+[STOP]
    lo=(0,0);tr=[];me=[];idle=0
    while idle<4000 and b.n<150000:
        c=int(b.pin(0) and not lo[0]);s=int(b.pin(1) and not lo[1]);tr.append(c|s<<1);me.append(b.pin(0)|b.pin(1)<<1);b.step({0:c,1:s});lo=e.step(c,s);idle=0 if b.tx[0] else idle+1
    good=b.rx[0]==[0]*3+x+[0]*(2+n) and e.mem[0x20:0x20+n]==d and e.stops==2
    r=[t for t,v in edges_(tr,0) if v];return good,check(tr,T,me),min(y-x for x,y in zip(r,r[1:])),b.c.hit
from lawcheck import edges as edges_
def test_i2c_three_speeds_one_program():
    for sp,kh in(('standard',100),('fast',400),('fastplus',1000)):
        for st in(0,500):
            g,v,per,_=i2c(sp,st);print(sp,st,'kHz max',round(60000/per),v);assert g and not v and per>=60000/kh,(sp,st,g,v,per)
def test_every_i2c_law_matters():
    # le moteur espace déjà de 2 cycles les fronts d'un groupe : tHD;DAT (2 cycles) n'est mise à l'épreuve qu'à 3
    s=[];g,v,_,_=i2c('fast',hold=3);assert g and not v,v
    for n in i2c_table(0,1):
        g,v,_,_=i2c('fast',0,n,hold=3)
        if n not in v: s.append(n)
    print('lois non exercées:',s);assert set(s)<=SLACK
SLACK={'tSU;DAT'}   # couverte par tLOW à toutes les vitesses standard
def test_spi_laws_4_modes():
    for mode in range(4):
        for k in(1,3):
            b=Bench();b.load(spi_ctrl_law(0,1,2,3,mode),0,[0,1,3]);T=spi_table(0,1,3,2*k,2*k,4*k,4*k,3*k,3*k,6*k,mode);put(b.c,T);b.c.out=8|mode>>1;b.c.oe=11
            d=[R.randrange(256) for _ in range(6)];e=[R.randrange(256) for _ in range(6)];b.tx[0]=d[:];s=SpiDev(mode,e);m=0;tr=[]
            for _ in range(6000):
                w=b.pin(0)|b.pin(1)<<1|b.pin(3)<<3;tr.append(w);b.step({2:m});m=s.step(b.pin(3),b.pin(0),b.pin(1))
            assert s.got==d and b.rx[0]==e and not check(tr,T),(mode,k,s.got,d,b.rx[0],e,check(tr,T))
def bad_spi(R,n=4,f=(7,11,7)):
    """contrôleur fautif : fronts à 1..10 cycles au hasard. Renvoie la suite des niveaux (mosi,cs,sck)."""
    o=[(0,1,0)]*30+[(0,0,0)]*R.randrange(1,8);d=[R.randrange(256) for _ in range(n)];m=0
    for x in d:
        for k in range(7,-1,-1):
            m=x>>k&1;o+=[(m,0,0)]*R.randrange(1,f[0])+[(m,0,1)]*R.randrange(1,f[1])+[(m,0,0)]*R.randrange(1,f[2])
    return d,o+[(m,0,0),(m,1,0)]+[(m,1,0)]*400
def test_spi_timing_repair():
    inn=out=0
    for seed in range(150):
        d,w=bad_spi(random.Random(seed));b=Bench();T=spi_table(6,4,5,4,4,5,5,6,6,12);put(b.c,T);b.c.relay([0,1,2],[4,5,6],2);b.c.out=0x20;b.c.oe=0x70
        s=SpiDev(0,[]);tr=[];src=[]
        for m,c,k in w:
            src.append(m<<4|c<<5|k<<6);tr.append(b.pin(4)<<4|b.pin(5)<<5|b.pin(6)<<6);s.step(b.pin(5),b.pin(6),b.pin(4));b.step({0:m,1:c,2:k})
        inn+=sum(check(src,T).values());v=check(tr,T);out+=sum(v.values());assert s.got==d and not b.c.rov,(seed,s.got,d,b.c.rov)
    print('réparation : violations entrées',inn,'sorties',out);assert inn>1000 and out==0
def test_overspeed_is_reported():
    d,w=bad_spi(random.Random(1),12,(2,3,2));b=Bench();put(b.c,spi_table(6,4,5,4,4,5,5,6,6,12));b.c.relay([0,1,2],[4,5,6],2);b.c.out=0x20;b.c.oe=0x70
    for m,c,k in w: b.step({0:m,1:c,2:k})
    assert b.c.rov
def test_judges_the_other_side():
    H=I2cHost(12,[('S',),('W',0xa0),('P',)]);b=Bench();b.c.en=0;put(b.c,{k:dict(v,own=0,judge=1) for k,v in i2c_table(0,1).items()})
    while H.seq: c,d=H.step(1);b.step({0:c,1:d})
    n=list(i2c_table(0,1));print('accusé de :',[n[i] for i in range(9) if b.c.viol>>i&1]);assert b.c.viol&1
def test_consensus_acts_before_unique():
    """deux hypothèses veulent le même front au même cycle : il sort, une seule fois. Si elles diffèrent : silence."""
    for same in(1,0):
        p=Prog();p('f',mode=FORK,to='a',alt='b');p('a',t=20,drv=[(0,HIGH)],emit=1,to='a2');p('b',t=20 if same else 21,drv=[(0,HIGH)],emit=1,to='b2')
        p('a2',ev=RISE,pa=5,to='a2');p('b2',ev=FALL,pa=5,to='b2');b=Bench();b.load(p,0,[0]);b.c.out=0;b.c.oe=1
        for _ in range(80): b.step({5:0})
        assert (b.pin(0),len(b.rx[0]),bool(b.und))==((1,1,False) if same else (0,0,True))
