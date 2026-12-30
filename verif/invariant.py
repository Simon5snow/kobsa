"""Recherche d'un contre-exemple : un groupe ni seul, ni gagnant, ni unanime qui change une broche, lit ou écrit une FIFO. Entrées et programmes adverses."""
import sys,os;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,H+'/../model']
import random;from lockstep import rnd;from core import *
n=u=0   # sans loi ni relais, c.pv après un cycle = les fronts demandés pendant ce cycle
for seed in range(1000,1200):
    R=random.Random(seed);rec,cfg,st=rnd(R,1500);c=Core();c.prog=list(rec)
    own=[0x000f,0x00f0,0x0f00,0xf000]
    for g in range(4): c.entry[g]=R.randrange(256) if seed%2 else R.randrange(6);c.own[g]=own[g];c.en|=1<<g
    for pins,tx,wr in st:
        al=[sum(t.v and not t.w and t.g==g for t in c.tok) for g in range(4)]
        win=[any(t.v and t.rv and t.g==g and t.rec['win'] for t in c.tok) for g in range(4)]
        live=[[t.rec for t in c.tok if t.v and not t.w and t.g==g] for g in range(4)]
        o,oe,pv=c.out,c.oe,c.pv;p=c.step(pins,tx,wr)
        assert not ((o^c.out)|(oe^c.oe))&~pv,seed          # une broche ne bouge que si le front était déjà en attente
        for g in range(4):
            act=c.pv&own[g] or p>>g&1 or c.rx[g][0]
            recs=[(r['da'],r['oa'],r['db'],r['ob'],r['emit'],r['pull'],r['dir']) for r in live[g]];und=al[g]!=1 and not win[g] and not (recs and all(x==recs[0] for x in recs));u+=und;assert not(act and und),(seed,g);n+=1
print(f'{n} observations groupe x cycle, dont {u} indécises : aucune action extérieure pendant l indécision')
