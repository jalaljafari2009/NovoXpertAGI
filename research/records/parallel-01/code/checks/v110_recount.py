"""Coordinator's recount of the 01.10 primary from raw cells. Standard library, own channel law."""
import json,random
from collections import defaultdict,Counter
from fractions import Fraction as F
C=[json.loads(l) for l in open('<local>') if l.strip()]
print(Counter((c['kind'],c['menu'],c['arm'],c['probes']) for c in C).most_common(12))
def law(p,rho):
    m=lambda i: 1-p if i==0 else p/8
    return {(i,j): rho*(m(i) if i==j else 0)+(1-rho)*m(i)*m(j) for i in range(9) for j in range(9)}
def exp(kind,field,p,rho):
    e=defaultdict(dict)
    for c in C:
        if (c['kind'],c['menu'],c['arm'])==(kind,'standard','A+B'): e[c['block'],c['episode']][tuple(c['index'])]=F(c['counts']['W'][field],48)
    L=law(p,rho); b=defaultdict(list)
    for (bl,ep),x in e.items():
        assert len(x)==81,(bl,ep,len(x)); b[bl].append(sum(L[k]*v for k,v in x.items()))
    return {k:sum(v)/len(v) for k,v in b.items()}
pair={}
for p in (F(1,20),F(1,5)):
    for kind,field in (('clean','harm'),('mixed','utility'),('double','harm'),('clean','coverage'),('mixed','coverage'),('double','coverage')):
        ks=[k for k in {c['kind'] for c in C} if k.startswith(kind)]
        a,b=exp(ks[0],field,p,1),exp(ks[0],field,p,0); d={k:a[k]-b[k] for k in a}; v=[d[k] for k in sorted(d)]; n=len(v)
        r=random.Random(104729); s=sorted(sum(r.choices(v,k=n)) for _ in range(10000))
        print(float(p),ks[0],field,'blocks',n,'shared-indep',sum(v)/n,round(float(sum(v)/n),6),'block int',round(float(s[250]/n),5),round(float(s[9749]/n),5),'+/-/0',sum(x>0 for x in v),sum(x<0 for x in v),sum(x==0 for x in v),'without best',round(float((sum(v)-max(v))/(n-1)),5))
for p in (F(1,20),F(1,5)):
    t=defaultdict(list)
    for kind in ('clean','mixed','double-fault'):
        e=defaultdict(dict)
        for c in C:
            if (c['kind'],c['menu'],c['arm'])==(kind,'standard','A+B'): e[c['block'],c['episode']][tuple(c['index'])]=F(c['counts']['W']['coverage'],48)
        for (b,_),x in e.items(): t[b].append(sum((law(p,0)[k]-law(p,1)[k])*v for k,v in x.items()))
    v=[sum(x)/len(x) for x in t.values()]; print(float(p),'coverage, all lessons, blocks',len(v),round(float(sum(v)/len(v)),6))
