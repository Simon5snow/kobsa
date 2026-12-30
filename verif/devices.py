"""Appareils externes, écrits sans rien importer du moteur. Ils ne voient que les fils."""
class UartTx:
    def __init__(s,B,data,gap=0,delay=40): 
        s.w=[1]*delay
        s.e=[];t=float(delay)
        for b in data:
            for v in [0]+[b>>i&1 for i in range(8)]+[1]: s.e.append((t,v));t+=B
            t+=gap*B
        s.n=0;s.v=1;s.end=t
    def step(s,_):
        while s.e and s.n>=s.e[0][0]: s.v=s.e.pop(0)[1]
        s.n+=1;return s.v
class UartRx:
    def __init__(s,B): s.B=B;s.got=[];s.bad=0;s.n=None;s.p=1
    def step(s,v):
        if s.n is None:
            if s.p and not v: s.n=0;s.b=[]
        else:
            s.n+=1
            if s.n>=(len(s.b)+.5)*s.B:
                s.b.append(v)
                if len(s.b)==10:
                    if s.b[0] or not s.b[9]: s.bad+=1
                    s.got.append(sum(x<<i for i,x in enumerate(s.b[1:9])));s.n=None
        s.p=v
class SpiDev:
    """cible SPI, 4 modes, MSB d'abord"""
    def __init__(s,mode,data): s.m=mode;s.d=list(data);s.got=[];s.cs=1;s.ck=mode>>1;s.o=0;s.sh=[]
    def nxt(s): s.o=s.cur>>7&1;s.cur=s.cur<<1&255
    def step(s,cs,ck,mosi):
        if s.cs and not cs: s.cur=s.d.pop(0) if s.d else 0;s.sh=[];(s.m&1) or s.nxt()
        elif not cs and ck!=s.ck:
            lead=ck!=(s.m>>1)
            if lead!=bool(s.m&1): 
                s.sh.append(mosi)
                if len(s.sh)==8: s.got.append(int(''.join(map(str,s.sh)),2));s.sh=[]
            else: s.nxt()
        s.cs,s.ck=cs,ck;return s.o
class SpiHost:
    def __init__(s,H,data):
        s.seq=[(1,0,0,0)]*60+[(0,0,0,0)]*H*2;s.got=[]
        bits=[b>>i&1 for b in data for i in range(7,-1,-1)]
        for b in bits: s.seq+=[(0,0,b,0)]*H+[(0,1,b,1)]+[(0,1,b,0)]*(H-1)
        s.seq+=[(0,0,0,0)]*H+[(1,0,0,0)]*60;s.b=[]
    def step(s,miso):
        if not s.seq: return 1,0,0
        c,k,m,sm=s.seq.pop(0)
        if sm: s.b.append(miso)
        return c,k,m
    def bytes(s): return [int(''.join(map(str,s.b[i:i+8])),2) for i in range(0,len(s.b),8)]
class Eeprom:
    """24C02 comportementale, avec étirement d'horloge optionnel. Renvoie (tire_scl, tire_sda)."""
    def __init__(s,addr=0x50,stretch=0): s.a=addr;s.mem=[i^0x5a for i in range(256)];s.p=0;s.st='idle';s.c=s.d=1;s.lo=0;s.x=0;s.str=stretch;s.starts=s.stops=0
    def step(s,c,d):
        if s.c and c and s.d!=d:
            if d: s.st='idle';s.stops+=1
            else: s.st='addr';s.n=0;s.sh=0;s.starts+=1
            s.lo=0
        elif not s.c and c: 
            if s.st in('addr','ptr','data') and s.n<8: s.sh=s.sh<<1|d
            if s.st=='read' and s.n==8 and d: s.st='idle'
            s.n=getattr(s,'n',0)+1
        elif s.c and not c and s.st!='idle':
            if s.str: s.x=s.str
            if s.st=='read':
                if s.n==9: s.n=0;s.out=s.mem[s.p];s.p=s.p+1&255
                s.lo=0 if s.n==8 else 1-(s.out>>(7-s.n)&1)
            elif s.n==8:
                s.lo=1
                if s.st=='addr': s.rw=s.sh&1;s.lo=s.sh>>1==s.a
                elif s.st=='ptr': s.p=s.sh
                else: s.mem[s.p]=s.sh;s.p=s.p+1&255
            elif s.n==9:
                s.lo=0;s.n=0;s.sh,ok=0,1
                if s.st=='addr': 
                    if s.rw: s.st='read';s.out=s.mem[s.p];s.p=s.p+1&255;s.lo=1-(s.out>>7)
                    else: s.st='ptr'
                else: s.st='data'
        s.c,s.d=c,d
        if s.x: s.x-=1
        return bool(s.x),bool(s.lo)
class I2cHost:
    """maître I2C : ops ('S',), ('W',octet), ('R',ack), ('P',)"""
    def __init__(s,H,ops):
        q=H//2;s.seq=[(1,1,0)]*60;s.r=[]
        for o in ops:
            if o[0]=='S': s.seq+=[(0,1,0)]*q+[(1,1,0)]*H+[(1,0,0)]*H+[(0,0,0)]*q
            if o[0]=='P': s.seq+=[(0,0,0)]*H+[(1,0,0)]*H+[(1,1,0)]*H
            if o[0]=='W':
                for i in range(7,-1,-1): s.bit(H,o[1]>>i&1,0)
                s.bit(H,1,'a')
            if o[0]=='R':
                for i in range(8): s.bit(H,1,'d')
                s.bit(H,o[1],0)
        s.seq+=[(1,1,0)]*60;s.ack=[];s.b=[]
    def bit(s,H,v,k): s.seq+=[(0,v,0)]*H+[(1,v,0)]*(H//2)+[(1,v,k)]+[(1,v,0)]*(H//2)+[(0,v,0)]*2
    def step(s,sda):
        if not s.seq: return 1,1
        c,d,k=s.seq.pop(0)
        if k=='a': s.ack.append(sda)
        if k=='d': s.b.append(sda)
        return c,d
    def bytes(s): return [int(''.join(map(str,s.b[i:i+8])),2) for i in range(0,len(s.b),8)]
