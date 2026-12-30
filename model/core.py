"""Ockham : modèle de référence, exact au cycle. Un appel à step() = un front d'horloge."""
from isa import *
K,G,NS,NL=6,4,256,16; TMAX=(1<<14)-1
IDLE=decode(0)
class Tok:
    __slots__='v pc t sr cnt g w rec rv fr pfa pf pfv'.split()
    def __init__(s): s.v=0;s.pc=s.t=s.sr=s.cnt=s.g=s.w=s.rv=s.fr=s.pfa=s.pfv=0;s.rec=s.pf=IDLE
    def pred(s):
        r=s.rec;return r['nt'] if r['mode']==LOOP and not s.cnt else r['ne']
class Core:
    def __init__(s,k=K):
        s.k=k;s.prog=[IDLE]*NS;s.tok=[Tok() for _ in range(k)];s.en=0;s.entry=[0]*G;s.own=[0]*G
        s.h=[0]*8;s.fl=None;s.late=0;s.out=0;s.oe=0;s.over=0
        s.law=[None]*NL;s.lc=[0]*NL;s.hit=s.viol=0          # table, compteurs, lois ayant bloqué, lois violées par autrui
        s.pv=s.pval=s.poe=0                                    # fronts demandés, pas encore permis
        s.rin=s.rout=None;s.rq=[];s.rl=s.ro=0;s.rov=0          # relais
        s.rx=[(0,0)]*G;s.lost=0;s.undec=0
    def load(s,recs,base,g,own): s.prog[base:base+len(recs)]=recs;s.entry[g]=base;s.own[g]=own;s.en|=1<<g
    def relay(s,rin,rout,level): s.rin,s.rout=list(rin),list(rout);s.rl=s.ro=level;s.rq=[]
    def enter(s,n,t):
        if n.pc==t.pc: return
        if t.pfv and t.pfa==n.pc: n.rec=t.pf;n.pfa,n.pf=t.pc,t.rec      # échange : une boucle à deux états ne relit rien
        else: n.rv=0
    def step(s,pins,tx,wr=None):
        """pins : 16 broches synchronisées. tx : par groupe, octet disponible ou None. Renvoie le masque des octets consommés."""
        q=s.h[0];up,dn=pins&~q,~pins&q;late=0
        ed=[(s.h[i]&~s.h[i+1],~s.h[i]&s.h[i+1]) for i in range(7)]
        act=[sum(t.v and not t.w and t.g==g for t in s.tok) for g in range(G)]
        anyt=[any(t.v and t.g==g for t in s.tok) for g in range(G)]
        free=[i for i,t in enumerate(s.tok) if not t.v]
        plan=[]                                       # (sort, enregistrement)
        for t in s.tok:
            if not t.v: plan.append(None);continue
            if not t.rv: plan.append(('stay',));continue
            r=t.rec; sh=2*r['e'];lo,hi=r['tmin']<<sh,r['tmax']<<sh
            inf,forbid=r['tmax']==INF,r['tmin']>r['tmax']
            pb=r['pb'];rdy=tx[t.g] is not None
            lv=(pins>>pb)&1 if pb<16 else {SR15:t.sr>>15,SR0:t.sr&1,TXRDY:int(rdy),ONE:1}.get(pb,0)
            qok=r['q']==0 or (r['q']==2)==bool(lv) if r['q']<3 else True
            sole=act[t.g]==1 and not t.w;busy=s.pv&s.own[t.g];k='stay';ask=0
            if r['ev']:
                e=((r['ev']&1) and up>>r['pa']&1) or ((r['ev']&2) and dn>>r['pa']&1)
                good=e and t.t>=lo and (inf or t.t<=hi) and not forbid and qok
                if good: k='fire'
                elif e and not r['ign']: k='die'
                elif t.t==hi and not inf: k='time' if r['mode']==EVT else 'fire' if forbid else 'die'
            elif t.t>=hi and not inf:
                if not qok: k='stay' if r['ign'] else 'die'
                elif busy and (r['oa'] or r['ob'] or r['sy']): k='stay'                 # les fronts d'un groupe sortent dans l'ordre
                elif r['pull'] and not r['ign'] and not rdy: k='stay'
                else: k='fire';ask=r['pull'] and not r['ign']
            if t.fr and (t.t>8 or any((r['ev']&1 and u>>r['pa']&1) or (r['ev']&2 and d>>r['pa']&1) for u,d in ed[:t.t-1]) if r['ev'] else t.t>hi and r['tmax']>1 and not inf): late|=1<<t.g
            if k=='fire' and r['ev'] and busy and (r['oa'] or r['ob']): late|=1<<t.g
            dt=t.sr&1 if r['dir'] else t.sr>>15
            sig=(r['da'],r['oa'],r['db'],r['ob'],r['emit'],r['pull'],r['dir'],dt,(t.sr>>8 if r['dir'] else t.sr&255) if r['emit'] else 0)
            plan.append([k,r,lv,sole,rdy,ask,sig])
        # consensus : toutes les hypothèses vivantes du groupe demandent la même chose au même cycle
        una=[0]*G;lead=[None]*G
        for g in range(G):
            m=[i for i,t in enumerate(s.tok) if t.v and not t.w and t.g==g]
            if m: lead[g]=m[0];una[g]=all(plan[i][0]=='fire' and plan[i][6]==plan[m[0]][6] for i in m)
        for i,p in enumerate(plan):
            if p and p[0]=='fire' and p[5] and not(p[3] or p[1]['win'] or (una[s.tok[i].g] and not s.tok[i].w)): p[0]='stay'
        winner=[next((i for i,p in enumerate(plan) if p and p[0]=='fire' and p[1]['win'] and s.tok[i].g==g),None) for g in range(G)]
        out,oe=s.out,s.oe;am=av=ao=0;rx=[(0,0)]*G;undec=0;pulled=0;spawn=[];new=[]
        for i,(t,p) in enumerate(zip(s.tok,plan)):
            n=Tok();new.append(n)
            n.pfa,n.pf,n.pfv=t.pfa,t.pf,t.pfv            # indexé par adresse, survit au jeton
            if not p: continue
            k=p[0]; W=winner[t.g]
            if k=='die' or (W is not None and W!=i): continue
            n.v,n.pc,n.t,n.sr,n.cnt,n.g,n.w=1,t.pc,min(t.t+1,TMAX),t.sr,t.cnt,t.g,t.w
            n.rec,n.rv=t.rec,t.rv
            if k=='stay': continue
            _,r,lv,sole,rdy=p[:5];n.t=1
            if k=='time': n.pc=r['nt'];s.enter(n,t);continue
            un=una[t.g] and not t.w and W is None
            ok=sole or W==i or un;do=ok and (not un or lead[t.g]==i)     # décidé, ou unanime (un seul exécute)
            if W==i: n.w=0
            for pin,op in((r['da'],r['oa']),(r['db'],r['ob'])):
                if op and do and s.own[t.g]>>pin&1:
                    d=t.sr&1 if r['dir'] else t.sr>>15
                    v={LOW:0,HIGH:1,Z:out>>pin&1,DATA:d,ODDATA:0,TOGGLE:1^(s.out>>pin&1)}.get(op,0);o={Z:0,ODDATA:1-d}.get(op,1)
                    am|=1<<pin;av=av&~(1<<pin)|v<<pin;ao=ao&~(1<<pin)|o<<pin
            if (r['oa'] or r['ob'] or r['emit'] or r['pull']) and not ok: undec|=1<<t.g
            if r['emit'] and do: rx[t.g]=(1,t.sr>>8 if r['dir'] else t.sr&255)
            if r['smp']: n.sr=(t.sr>>1|lv<<15) if r['dir'] else (t.sr<<1&0xffff|lv)
            if r['pull']:
                if rdy and ok: pulled|=1<<t.g; b=tx[t.g]
                else: b=255
                n.sr=b if r['dir'] else b<<8
            m=r['mode']
            if m==LOOP:
                if t.cnt: n.pc=r['ne'];n.cnt=t.cnt-1
                else: n.pc=r['nt']
            elif m==BR: n.pc=r['nt'] if lv else r['ne']
            else: n.pc=r['ne']
            if r['ld']: n.cnt=r['n']
            s.enter(n,t)
            if m==FORK: spawn.append((r['nt'],n.sr,n.cnt,t.g,r['wat']))
        # les lois ne jugent que les fronts déjà en attente ; ceux demandés dans ce cycle attendent au moins un cycle
        out,oe,pv=s.gate(pins,up,dn,out,oe,s.pv,s.pval,s.poe);pval,poe=s._pv
        pv|=am;s.pval,s.poe=pval&~am|av,poe&~am|ao
        rs=next((g for g in range(G) if s.en>>g&1 and not anyt[g]),None)
        if rs is not None: spawn.append((s.entry[rs],0,0,rs,0))
        for sp in spawn:
            if not free: s.over=1;break
            n=new[free.pop(0)];n.v,n.t,n.rv,n.fr=1,1,0,0;n.pc,n.sr,n.cnt,n.g,n.w=sp
        s.lost=0
        for g in range(G):
            if act[g] and not any(n.v and not n.w and n.g==g for n in new): s.lost|=1<<g
        if s.fl:                                      # la SRAM répond : enregistrement courant ou préchargé
            i,a,d=s.fl;n=new[i]
            if n.v and n.pc==a:
                if not n.rv: n.rec,n.rv,n.fr=d,1,1
            else: n.pfa,n.pf,n.pfv=a,d,1
        req=None
        if wr is None:
            for dem in(1,0):
                for i,t in enumerate(s.tok):
                    if req or not t.v or t.rv==dem: continue
                    a=t.pc if dem else t.pred()
                    if (dem or (a!=t.pc and not(t.pfv and t.pfa==a))) and not(s.fl and s.fl[:2]==(i,a)): req=(i,a,s.prog[a])
        else: s.prog[wr[0]]=decode(wr[1])
        s.fl=req;s.late|=late
        for n in new:
            if not s.en>>n.g&1: n.v=0
        s.tok=new;s.h=[pins]+s.h[:7];s.out,s.oe,s.pv,s.rx,s.undec=out,oe,pv,rx,undec
        return pulled

def _hit(e,p,up,dn): return (e&1 and up>>p&1) or (e&2 and dn>>p&1)
def _gate(s,pins,up,dn,out,oe,pv,pval,poe):
    """Dernière porte avant les broches : aucun front ne sort s'il est interdit par une loi."""
    if s.rin:                                                      # relais : recopie dans l'ordre, un front à la fois
        lv=sum((pins>>p&1)<<i for i,p in enumerate(s.rin));busy=any(s.pv>>p&1 for p in s.rout)
        if s.rq and not busy:
            df=s.rq[0]^s.ro
            if df:
                i=(df&-df).bit_length()-1;p=s.rout[i];s.ro^=1<<i;pv|=1<<p;poe|=1<<p;pval=pval&~(1<<p)|(s.ro>>i&1)<<p
            if s.rq[0]==s.ro: s.rq.pop(0)
        if lv!=s.rl:
            if len(s.rq)<16: s.rq.append(lv)
            else: s.rov=1
            s.rl=lv
    s._pv=(pval,poe)
    mine=0
    for g in range(G):
        if s.en>>g&1: mine|=s.own[g]
    if s.rin:
        for p in s.rout: mine|=1<<p
    eff=(out|~oe)&0xffff;new=(pval|~poe)&0xffff
    def cond(l,c): return c==0 or any(x>>l['cp']&1==c-1 for x in ([pins,eff] if mine>>l['cp']&1 else [pins]))
    r_,f_=pv&new&~eff,pv&~new&eff; blk=0
    for i,l in enumerate(s.law):
        if l and s.lc[i] and cond(l,l['cb']):
            if _hit(l['be'],l['bp'],r_,f_): blk|=1<<l['bp'];s.hit|=1<<i
            if l['judge'] and _hit(l['be'],l['bp'],up,dn): s.viol|=1<<i
    r_&=~blk;f_&=~blk;df=0
    for i,l in enumerate(s.law):                                   # deux fronts liés par une loi ne sortent pas ensemble
        if l and l['own'] and l['tp']!=l['bp'] and _hit(l['te'],l['tp'],r_,f_) and _hit(l['be'],l['bp'],r_,f_): df|=1<<max(l['tp'],l['bp'])
    r_&=~df;f_&=~df;go=pv&~blk&~df
    for i,l in enumerate(s.law):
        if not l: continue
        if ((l['own'] and _hit(l['te'],l['tp'],r_,f_)) or (l['obs'] and _hit(l['te'],l['tp'],up,dn))) and cond(l,l['ct']): s.lc[i]=l['min']-1
        elif s.lc[i]: s.lc[i]-=1
    return out&~go|pval&go,oe&~go|poe&go,pv&~go
Core.gate=_gate
