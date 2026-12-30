"""Programmes de protocoles. Durées en cycles d'horloge."""
from isa import *
def uart_tx(tx,B):
    p=Prog()
    p('idle',pull=1,ld=7,drv=[(tx,LOW)],to='bit')
    p('bit',t=B,mode=LOOP,smp=ZERO,lsb=1,drv=[(tx,DATA)],to='bit',alt='stop')
    p('stop',t=B,drv=[(tx,HIGH)],to='gap'); p('gap',t=B,to='idle')
    p.st[0]['dir']=1; return p
def uart_rx(rx,B):
    p=Prog()
    p('idle',ev=FALL,pa=rx,ign=1,ld=7,to='first')
    p('first',t=B+B//2,mode=LOOP,smp=rx,lsb=1,to='bit',alt='stop')
    p('bit',t=B,mode=LOOP,smp=rx,lsb=1,to='bit',alt='stop')
    p('stop',t=B,hi=rx,emit=1,lsb=1,to='idle'); return p
def uart_rx_auto(rx,bauds):
    """Une hypothèse par débit. Un front hors de sa place élimine l'hypothèse."""
    p=Prog()
    for i in range(len(bauds)-1):
        p(f'f{i}',mode=FORK,to=f'idle{i}',alt=f'f{i+1}' if i<len(bauds)-2 else f'idle{i+1}')
    for i,B in enumerate(bauds):
        tol=max(3,B//16)
        p(f'idle{i}',ev=FALL,pa=rx,ign=1,ld=8,to=f'qe{i}')
        p(f'qe{i}',ev=ANY,pa=rx,forbid=B-tol,mode=LOOP,smp=rx,lsb=1,to=f'b{i}',alt=f's{i}')
        p(f'qt{i}',ev=ANY,pa=rx,forbid=B-2*tol,mode=LOOP,smp=rx,lsb=1,to=f'b{i}',alt=f's{i}')
        p(f'b{i}',ev=ANY,pa=rx,win=(1,2*tol),to=f'qe{i}',alt=f'qt{i}')
        p(f's{i}',t=B//2+tol,hi=rx,emit=1,lsb=1,to=f'idle{i}')
    return p
def spi_ctrl(sck,mosi,miso,cs,H,mode=0):
    pol,pha=mode>>1,mode&1; lead,trail=(LOW,HIGH) if pol else (HIGH,LOW)
    p=Prog()
    p('idle',pull=1,ld=7,drv=[(cs,LOW)],to='set')
    if not pha:
        p('set',drv=[(mosi,DATA)],to='a')
        p('a',t=H,smp=miso,drv=[(sck,lead)],to='b')
        p('b',t=H,mode=LOOP,drv=[(sck,trail),(mosi,DATA)],to='a',alt='end')
    else:
        p('set',t=H,to='a')
        p('a',t=H,drv=[(sck,lead),(mosi,DATA)],to='b')
        p('b',t=H,mode=LOOP,smp=miso,drv=[(sck,trail)],to='a',alt='end')
    p('end',t=H,emit=1,drv=[(cs,HIGH)],to='gap'); p('gap',t=H,to='idle')
    return p
def spi_target(sck,mosi,miso,cs):
    p=Prog()
    p('idle',ev=FALL,pa=cs,ign=1,pull=1,ld=7,to='go')
    p('go',mode=FORK,drv=[(miso,DATA)],to='rise',alt='w',wat=1)
    p('rise',ev=RISE,pa=sck,ign=1,mode=LOOP,smp=mosi,to='fall',alt='byte')
    p('fall',ev=FALL,pa=sck,ign=1,drv=[(miso,DATA)],to='rise')
    p('byte',emit=1,pull=1,ign=1,ld=7,to='fall')
    p('w',ev=RISE,pa=cs,ign=1,commit=1,drv=[(miso,Z)],to='idle')
    return p
START,WRITE,READ,STOP=0x80,0x40,0x20,0x00
def i2c_ctrl(scl,sda,H):
    Q=H//2;p=Prog();s,d=scl,sda
    p('c0',pull=1,to='c1')
    p('c1',mode=BR,smp=SR15,to='c2',alt='st0'); p('c2',mode=BR,smp=SR15,to='c3',alt='wr0'); p('c3',mode=BR,smp=SR15,to='sp0',alt='rd0')
    p('st0',t=Q,drv=[(d,Z)],to='st1'); p('st1',t=Q,drv=[(s,Z)],to='st2'); p('st2',t=3,hi=s,ign=1,to='st3')
    p('st3',t=H,drv=[(d,LOW)],to='st4'); p('st4',t=H,drv=[(s,LOW)],to='c0')
    p('wr0',pull=1,ld=7,to='wr1'); p('wr1',t=Q,smp=ZERO,drv=[(d,ODDATA)],to='wr2'); p('wr2',t=H,drv=[(s,Z)],to='wr3')
    p('wr3',t=3,hi=s,ign=1,to='wr4'); p('wr4',t=H,mode=LOOP,drv=[(s,LOW)],to='wr1',alt='ak0')
    p('ak0',t=Q,drv=[(d,Z)],to='ak1'); p('ak1',t=H,drv=[(s,Z)],to='ak2'); p('ak2',t=3,hi=s,ign=1,to='ak3')
    p('ak3',t=H,smp=d,drv=[(s,LOW)],to='ak4'); p('ak4',emit=1,to='c0')
    p('rd0',ld=7,to='rd1'); p('rd1',t=Q,drv=[(d,Z)],to='rd2'); p('rd2',t=H,drv=[(s,Z)],to='rd3'); p('rd3',t=3,hi=s,ign=1,to='rd4')
    p('rd4',t=H,mode=LOOP,smp=d,drv=[(s,LOW)],to='rd1',alt='rd5')
    p('rd5',emit=1,pull=1,to='rd6'); p('rd6',t=Q,drv=[(d,ODDATA)],to='rd7'); p('rd7',t=H,drv=[(s,Z)],to='rd8')
    p('rd8',t=3,hi=s,ign=1,to='rd9'); p('rd9',t=H,drv=[(s,LOW)],to='c0')
    p('sp0',t=Q,drv=[(d,LOW)],to='sp1'); p('sp1',t=H,drv=[(s,Z)],to='sp2'); p('sp2',t=3,hi=s,ign=1,to='sp3')
    p('sp3',t=H,drv=[(d,Z)],to='sp4'); p('sp4',t=H,to='c0')
    return p
def i2c_target(scl,sda,addr):
    p=Prog();s,d=scl,sda
    p('idle',ev=FALL,pa=d,hi=s,ign=1,to='sta')
    p('sta',mode=FORK,to='a0',alt='w',wat=1)
    for i in range(7):
        b=addr>>(6-i)&1
        p(f'a{i}',ev=RISE,pa=s,**({'hi':d} if b else {'lo':d}),to=f'a{i+1}' if i<6 else 'rw')
    p('rw',ev=RISE,pa=s,mode=BR,smp=d,to='k0',alt='r0')
    p('k0',ev=FALL,pa=s,drv=[(d,LOW)],to='k1'); p('k1',ev=FALL,pa=s,ld=7,drv=[(d,Z)],to='d0')
    p('d0',ev=RISE,pa=s,mode=LOOP,smp=d,to='d0',alt='d1'); p('d1',ev=FALL,pa=s,emit=1,drv=[(d,LOW)],to='k1')
    p('r0',ev=FALL,pa=s,drv=[(d,LOW)],to='r1'); p('r1',pull=1,ign=1,ld=7,to='r2')
    p('r2',ev=FALL,pa=s,mode=LOOP,smp=ZERO,drv=[(d,ODDATA)],to='r2',alt='r3')
    p('r3',ev=FALL,pa=s,drv=[(d,Z)],to='r4'); p('r4',ev=RISE,pa=s,mode=BR,smp=d,to='r1',alt='park')
    p('park',ev=RISE,pa=s,ign=1,to='park')
    p('w',ev=ANY,pa=d,hi=s,ign=1,commit=1,to='wx'); p('wx',mode=BR,smp=d,to='sta',alt='idle')
    return p
# --- programmes sans durée : seules les lois donnent les temps
def i2c_table(c,d,f='fast',judge=0):
    low,high,sudat,hdsta,susta,susto,buf,per=dict(standard=(4700,4000,250,4000,4700,4000,4700,10000),fast=(1300,600,100,600,600,600,1300,2500),fastplus=(500,260,50,260,260,260,500,1000))[f]
    L=lambda a,b,t,**k: law(a,b,ns(t),cond=c,judge=judge,**k)
    return {'tLOW':L((c,FALL),(c,RISE),low),'tHIGH':L((c,RISE),(c,FALL),high),'fSCL':L((c,RISE),(c,RISE),per),'tSU;DAT':L((d,ANY),(c,RISE),sudat,at=0),
        'tHD;STA':L((d,FALL),(c,FALL),hdsta,at=1),'tSU;STA':L((c,RISE),(d,FALL),susta,when=1),'tSU;STO':L((c,RISE),(d,RISE),susto,when=1),'tBUF':L((d,RISE),(d,FALL),buf,at=1,when=1),'tHD;DAT':law((c,FALL),(d,ANY),2)}
def spi_table(sck,mosi,cs,su,hd,hi,lo,css,csh,csw,mode=0,judge=0,own=1,obs=0):
    pol,pha=mode>>1,mode&1;lead,trail=(FALL,RISE) if pol else (RISE,FALL);smp=trail if pha else lead;k=dict(own=own,obs=obs,judge=judge)
    return {'tSU':law((mosi,ANY),(sck,smp),su,**k),'tHD':law((sck,smp),(mosi,ANY),hd,**k),'tCH':law((sck,RISE),(sck,FALL),hi,**k),'tCL':law((sck,FALL),(sck,RISE),lo,**k),
        'tCSS':law((cs,FALL),(sck,lead),css,**k),'tCSH':law((sck,trail),(cs,RISE),csh,**k),'tCSW':law((cs,RISE),(cs,FALL),csw,**k)}
def i2c_ctrl_law(scl,sda):
    p=Prog();s,d=scl,sda
    p('c0',pull=1,to='c1')
    p('c1',mode=BR,smp=SR15,to='c2',alt='st0'); p('c2',mode=BR,smp=SR15,to='c3',alt='wr0'); p('c3',mode=BR,smp=SR15,to='sp0',alt='rd0')
    p('st0',drv=[(d,Z)],to='st1'); p('st1',drv=[(s,Z)],to='st2'); p('st2',hi=s,ign=1,to='st3'); p('st3',drv=[(d,LOW)],to='st4'); p('st4',drv=[(s,LOW)],to='c0')
    p('wr0',pull=1,ld=7,to='wr1'); p('wr1',smp=ZERO,drv=[(d,ODDATA)],to='wr2'); p('wr2',drv=[(s,Z)],to='wr3'); p('wr3',hi=s,ign=1,to='wr4')
    p('wr4',mode=LOOP,drv=[(s,LOW)],to='wr1',alt='ak0')
    p('ak0',drv=[(d,Z)],to='ak1'); p('ak1',drv=[(s,Z)],to='ak2'); p('ak2',hi=s,ign=1,to='ak3'); p('ak3',smp=d,drv=[(s,LOW)],to='ak4'); p('ak4',emit=1,to='c0')
    p('rd0',ld=7,to='rd1'); p('rd1',drv=[(d,Z)],to='rd2'); p('rd2',drv=[(s,Z)],to='rd3'); p('rd3',hi=s,ign=1,to='rd4'); p('rd4',mode=LOOP,smp=d,drv=[(s,LOW)],to='rd1',alt='rd5')
    p('rd5',emit=1,pull=1,to='rd6'); p('rd6',drv=[(d,ODDATA)],to='rd7'); p('rd7',drv=[(s,Z)],to='rd8'); p('rd8',hi=s,ign=1,to='rd9'); p('rd9',drv=[(s,LOW)],to='c0')
    p('sp0',drv=[(d,LOW)],to='sp1'); p('sp1',drv=[(s,Z)],to='sp2'); p('sp2',hi=s,ign=1,to='sp3'); p('sp3',drv=[(d,Z)],to='c0')
    return p
def spi_ctrl_law(sck,mosi,miso,cs,mode=0):
    pol,pha=mode>>1,mode&1; lead,trail=(LOW,HIGH) if pol else (HIGH,LOW);p=Prog()
    p('idle',pull=1,ld=7,drv=[(cs,LOW)],to='set' if not pha else 'a')
    if not pha:
        p('set',drv=[(mosi,DATA)],to='a'); p('a',drv=[(sck,lead)],to='b'); p('b',sync=1,smp=miso,to='c'); p('c',mode=LOOP,drv=[(sck,trail),(mosi,DATA)],to='a',alt='end')
    else:
        p('a',drv=[(sck,lead),(mosi,DATA)],to='b'); p('b',drv=[(sck,trail)],to='c'); p('c',sync=1,mode=LOOP,smp=miso,to='a',alt='end')
    p('end',emit=1,drv=[(cs,HIGH)],to='idle'); return p
