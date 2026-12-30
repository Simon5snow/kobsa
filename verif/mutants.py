"""Chaque défaut injecté doit être détecté, sinon les tests ne valent rien."""
import subprocess,sys,os
H=os.path.dirname(os.path.abspath(__file__));src=open(H+'/../src/ockham_core.v').read();lsrc=open(H+'/../src/laws.v').read()
M=[('inf | t[i]<=hi','inf | t[i]<hi'),('t[i]>=lo','t[i]>lo'),('m0>m1','m0>=m1'),('t[i]>8 | |miss','|miss'),('npfa[j]=pc[j]','npfa[j]=pfa[j]'),('& fs==i & fa==pc[i]','& fs==i'),("else nrv[j]=1'b0",'else nrv[j]=rv[j]'),('m1>1 & ',''),('hb[z]&!hb[z+1]','hb[z]'),('fl<=rq & !we','fl<=rq'),('& !two[g[i]]',''),('& !w[i];',';'),('doo[j] & own','own'),
('r[j][53] & doo[j]) begin rx','r[j][53]) begin rx'),('tx_rdy[gg[j]] & okk[j]','tx_rdy[gg[j]]'),('winq[j] & !haw[gg[j]]','winq[j]'),('nw[j]=ww[j] & !isw[j]','nw[j]=ww[j]'),
('if (en[j] & !any[j])','if (en[j])'),('nsr[k]=nsr[j%K]','nsr[k]=sr[j%K]'),('ncnt[k]=ncnt[j%K]','ncnt[k]=cnt[j%K]'),("{e,1'b0}, hi","{1'b0,e}, hi"),('one & ~left','one & ~left & ~haw'),
('& !good & !ign','& !good'),('&t[j] ? t[j] : ',''),('!(need & !(solo[i] | win |','!(need & 1\'b0 & !(solo[i] | win |'),('& sg[u]==ls[g[u]]',''),('(!un | ld[j])','1\'b1'),('(busy & (drv | m[76]))','1\'b0'),('| (crowd[n] & fire[n])',''),
('ncur[j]=!cur[j]','ncur[j]=cur[j]'),('nwb[j]=ncur[j]','nwb[j]=!ncur[j]'),("nsm[j]=1'b1","nsm[j]=1'b0"),('go[j] ? xfa[j] : cfa[j]','cfa[j]'),('hfa[k]=tfa[j%K]','hfa[k]=xfa[j%K]'),('hfa[k]=entry[rg]==fa',"hfa[k]=1'b0"),('cn=cn<<1','cn=cn'),('if (fl_[k] & |(cn>>k))','if (fl_[k] & cn[K])')]
ML=[("L[k][23:12]-12'd1","L[k][23:12]-12'd2"),('go=w&~blk&~dfr','go=w&~blk'),('r1=r0&~blk','r1=r0'),('rl_over<=1','rl_over<=0&1'),('ct[i] & ((L','((L'),('& rp==0',''),('c[k]!=0 & cb[k] & L[k][34]','c[k]!=0 & L[k][34]'),('L[i][33]&(',"1'b1&("),('hit<=hit|bh','hit<=bh'),('pval<=(v&~want)|(wval&want)','pval<=v|(wval&want)'),('pv<=(w&~go)|want','pv<=(w|want)&~go')]
surv=[]
from concurrent.futures import ThreadPoolExecutor
def one(x):
    i,(a,b,l)=x;S=lsrc if l else src
    if a not in S: return (a,'INTROUVABLE')
    os.makedirs(f'/tmp/mut{i}',exist_ok=True);f=f'/tmp/mut{i}/ockham_core.v'
    open(f,'w').write(src if l else src.replace(a,b,1));open(f'/tmp/mut{i}/laws.v','w').write(lsrc.replace(a,b,1) if l else lsrc)
    r=subprocess.run([sys.executable,H+'/lockstep.py','30',f],capture_output=True,text=True)
    return (a,b) if r.returncode==0 else None
T=[(a,b,0) for a,b in M]+[(a,b,1) for a,b in ML];M=T
with ThreadPoolExecutor(2) as ex: surv=[x for x in ex.map(one,enumerate(T)) if x]
print(f'{len(M)-len(surv)}/{len(M)} défauts détectés');[print('  SURVIT',*s,sep=' | ') for s in surv]
