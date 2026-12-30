import sys,os,random
sys.path[:0]=[os.path.join(os.path.dirname(__file__),'../model'),os.path.dirname(__file__)]
from core import *;from programs import *;from devices import *
F=60e6
class Bench:
    def __init__(s): s.c=Core();s.tx=[[] for _ in range(G)];s.rx=[[] for _ in range(G)];s.s1=s.s2=0xffff;s.lost=[];s.und=0;s.n=0;s.used=0;s.log=None
    def load(s,p,g,own): s.c.load(p.link(s.used),s.used,g,sum(1<<x for x in own));s.used+=len(p.st);assert s.used<=NS
    def pin(s,i,pull=1): return s.c.out>>i&1 if s.c.oe>>i&1 else pull
    def step(s,ext):
        """ext: {broche: niveau}. Les autres broches relisent la sortie (tirage haut)."""
        w=0
        for i in range(16): w|=(ext[i] if i in ext else s.pin(i))<<i
        t=[q[0] if q else None for q in s.tx]
        if s.log is not None: s.log.append((s.s2,t))
        m=s.c.step(s.s2,t);s.s2,s.s1=s.s1,w;s.n+=1
        for g in range(G):
            if m>>g&1: s.tx[g].pop(0)
            if s.c.rx[g][0]: s.rx[g].append(s.c.rx[g][1])
            if s.c.lost>>g&1: s.lost.append((s.n,g))
        s.und|=s.c.undec;assert not s.c.over and not s.c.late,('late',s.n,s.c.late)
R=random.Random(1)
def test_uart_tx():
    for baud in(9600,115200,1000000):
        b=Bench();B=round(F/baud);b.load(uart_tx(0,B),0,[0]);d=[0,255,0x55]+[R.randrange(256) for _ in range(5)];b.tx[0]=d[:];r=UartRx(F/baud)
        for _ in range(int((len(d)+1)*11*B)): b.step({});r.step(b.pin(0))
        assert r.got==d and not r.bad,(baud,r.got,d)
def test_uart_rx():
    for baud in(9600,115200,1000000):
        for err in(-.02,0,.02):
            b=Bench();b.load(uart_rx(1,round(F/baud)),0,[]);d=[0,255,0x55]+[R.randrange(256) for _ in range(5)];x=UartTx(F/baud*(1+err),d)
            while x.n<x.end+200: b.step({1:x.step(0)})
            assert b.rx[0]==d,(baud,err,b.rx[0],d)
def test_uart_framing_error_is_reported():
    b=Bench();b.load(uart_rx(1,60),0,[])
    for i in range(2000): b.step({1:int(not 100<=i<900)})
    assert b.rx[0]==[] and b.lost
def test_spi_controller_4_modes():
    for mode in range(4):
        for H in(4,6,30):
            b=Bench();b.load(spi_ctrl(0,1,2,3,H,mode),0,[0,1,3]);b.c.out=8|mode>>1;b.c.oe=0b1011
            d=[R.randrange(256) for _ in range(6)];e=[R.randrange(256) for _ in range(6)];b.tx[0]=d[:];s=SpiDev(mode,e);m=0
            for _ in range(6*H*24+100): b.step({2:m});m=s.step(b.pin(3),b.pin(0),b.pin(1))
            assert s.got==d and b.rx[0]==e,(mode,H,s.got,d,b.rx[0],e)
def test_spi_target():
    for H in(6,10,40):
        b=Bench();b.load(spi_target(4,5,6,7),0,[6]);d=[R.randrange(256) for _ in range(5)];e=[R.randrange(256) for _ in range(5)];b.tx[0]=e[:];h=SpiHost(H,d)
        while h.seq: c,k,m=h.step(b.pin(6));b.step({7:c,4:k,5:m})
        assert b.rx[0]==d and h.bytes()==e,(H,b.rx[0],d,h.bytes(),e)
def i2c_run(stretch,hz):
    H=round(F/hz/2);b=Bench();b.load(i2c_ctrl(0,1,H),0,[0,1]);e=Eeprom(stretch=stretch);x=e.mem[0x10:0x13]
    S,W,Rd,P=[START],lambda v:[WRITE,v],lambda a:[READ,a<<7],[STOP]
    b.tx[0]=S+W(0xa0)+W(0x10)+S+W(0xa1)+Rd(0)+Rd(0)+Rd(1)+P+S+W(0xa0)+W(0x20)+W(0xc3)+W(0x3c)+P+S+W(0x42)+P
    lo=(0,0);lowc=highc=0;period=[];last=None;p=1
    for n in range(int(F/hz)*150+stretch*200):
        c=int(b.pin(0) and not lo[0]);d=int(b.pin(1) and not lo[1])
        if c and not p: 
            if last: period.append(n-last)
            last=n
        p=c;b.step({0:c,1:d});lo=e.step(c,d)
    assert not b.tx[0]
    assert b.rx[0]==[0,0,0]+x+[0,0,0,0]+[1],b.rx[0]
    assert e.mem[0x20:0x22]==[0xc3,0x3c] and e.starts==4 and e.stops==3
    return min(period)
def test_i2c_controller():
    for st in(0,700):
        for hz in(100e3,400e3): assert i2c_run(st,hz)>=F/hz*.98
def test_i2c_target():
    for hz in(100e3,400e3):
        H=round(F/hz/2);b=Bench();b.load(i2c_target(0,1,0x50),0,[1]);b.tx[0]=[0x12,0xfe]
        h=I2cHost(H,[('S',),('W',0xa0),('W',0xca),('W',0x07),('S',),('W',0xa1),('R',0),('R',1),('P',),('S',),('W',0xa2),('W',0x99),('P',),('S',),('W',0xa0),('W',0x33),('P',)])
        d=1
        while h.seq: c,m=h.step(d);d=int(m and b.pin(1));b.step({0:c,1:d})
        assert b.rx[0]==[0xca,0x07,0x33] and h.bytes()==[0x12,0xfe] and h.ack==[0,0,0,0,1,1,0,0],(b.rx[0],h.bytes(),h.ack)
def test_autobaud_never_wrong():
    rates=(115200,57600,38400);ok=silent=wrong=0;frames=0;dec=0
    for baud in rates:
        for v in range(0,256,5):
            b=Bench();b.load(uart_rx_auto(1,[F/r//1 for r in rates] if 0 else [round(F/r) for r in rates]),0,[])
            d=[v]+[R.randrange(256) for _ in range(5)];x=UartTx(F/baud,d,gap=2)
            while x.n<x.end+200: b.step({1:x.step(0)})
            g=b.rx[0];frames+=len(d);ok+=len(g)
            if g!=d[len(d)-len(g):]: wrong+=1
            if g and g[-1]==d[-1]: dec+=1
    print(f'autobaud: {ok}/{frames} octets rendus, {dec}/{3*52} liaisons décidées, {wrong} fausses')
    assert wrong==0
def test_three_protocols_at_once():
    b=Bench();b.load(uart_tx(8,521),0,[8]);b.load(uart_rx(9,521),1,[]);b.load(spi_ctrl(0,1,2,3,6,0),2,[0,1,3]);b.load(i2c_ctrl(4,5,75),3,[4,5]);b.c.out|=8;b.c.oe|=11
    d=[1,2,0xf0];b.tx[0]=d[:];sd=[7,8,9,0xaa];b.tx[2]=sd[:];s=SpiDev(0,[0x11,0x22,0x33,0x44]);e=Eeprom();b.tx[3]=[START,WRITE,0xa0,WRITE,0x55,WRITE,0x99,STOP];r=UartRx(F/115200);m=0;lo=(0,0)
    for _ in range(25000):
        c=int(b.pin(4) and not lo[0]);dd=int(b.pin(5) and not lo[1])
        b.step({2:m,4:c,5:dd,9:b.pin(8)});m=s.step(b.pin(3),b.pin(0),b.pin(1));lo=e.step(c,dd);r.step(b.pin(8))
    assert r.got==d and b.rx[1]==d and s.got==sd and b.rx[2]==[0x11,0x22,0x33,0x44] and e.mem[0x55]==0x99 and b.rx[3]==[0,0,0]
    print('états utilisés',b.used)
