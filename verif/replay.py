"""Les vrais protocoles sur le RTL : chaque scénario tourne contre ses appareils externes, puis ses entrées sont rejouées
sur le Verilog, dont toutes les sorties doivent être identiques à chaque cycle."""
from test_laws import *;import lockstep as L
seen=[]
class Rec(Bench):
    def __init__(s): super().__init__();s.log=[];seen.append(s)
    def step(s,ext):
        if s.n==0: s.pin0=(s.c.out,s.c.oe);s.lv=s.c.rl
        super().step(ext)
import test_laws,test_protocols
test_laws.Bench=test_protocols.Bench=Rec
def play(name,b):
    c=b.c;cfg=[(c.entry[g],c.own[g]) if c.en>>g&1 else None for g in range(G)]
    e,o,_=L.run(c.prog,cfg,[(p,t,None) for p,t in b.log],laws=c.law,rl=(c.rin,c.rout,b.lv) if c.rin else None,pin0=b.pin0)
    print(f'{name:34s} {len(b.log):7d} cycles, {e} écart(s)',flush=True);assert e==0,o[:400]
S=[('UART émission',test_uart_tx),('UART réception',test_uart_rx),('SPI contrôleur, 4 modes',test_spi_controller_4_modes),('SPI cible',test_spi_target),('I2C cible',test_i2c_target),
   ('SPI par lois, 4 modes',test_spi_laws_4_modes),('trois protocoles à la fois',test_three_protocols_at_once),('consensus',test_consensus_acts_before_unique),('débordement relais',test_overspeed_is_reported)]
if __name__=='__main__':
    for n,f in S[int(sys.argv[1]) if len(sys.argv)>1 else 0:]:
        seen.clear();f()
        for b in seen[-4:]: play(n,b)
    for sp in('standard','fast','fastplus'): seen.clear();i2c(sp,300);play('I2C par lois, '+sp,seen[-1])
    r=random.Random(5)
    for k in range(3):
        d,w=bad_spi(random.Random(k));b=Rec();put(b.c,spi_table(6,4,5,4,4,5,5,6,6,12));b.c.relay([0,1,2],[4,5,6],2);b.c.out=0x20;b.c.oe=0x70
        for m,c,q in w: b.step({0:m,1:c,2:q})
        play('réparation SPI',b)
