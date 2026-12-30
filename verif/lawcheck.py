"""Vérificateur indépendant : relit la trace des fils, sans compteur ni code du moteur."""
def edges(tr,p):
    return [(t,tr[t]>>p&1) for t in range(1,len(tr)) if (tr[t]^tr[t-1])>>p&1]
def ok(e,v): return e==3 or (e==1)==bool(v)
def check(tr,laws,own=None):
    """tr : un mot de broches par cycle. own : niveaux voulus par la puce, pour ne juger que ses propres fronts."""
    bad={}
    for n,l in laws.items():
        A=[t for t,v in edges(tr,l['tp']) if ok(l['te'],v) and (not l['ct'] or tr[t]>>l['cp']&1==l['ct']-1)]
        B=[t for t,v in edges(tr,l['bp']) if ok(l['be'],v) and (not l['cb'] or tr[t]>>l['cp']&1==l['cb']-1) and (own is None or (own[t]^own[t-1])>>l['bp']&1)]
        k=0
        for t in B:
            q=[a for a in A if a<t or (a==t and l['tp']!=l['bp'])]
            k+=bool(q) and t-q[-1]<l['min']
        if k: bad[n]=k
    return bad
