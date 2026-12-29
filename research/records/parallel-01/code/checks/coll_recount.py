"""Coordinator's recount of Collective 01 from the paired rows. Standard library."""
import json,glob,os,random
from collections import Counter,defaultdict
from fractions import Fraction as F
S='<local>'
def st(v,g): return ('quiet' if v is None else 'unsupported') if g is None else 'right' if v==g else 'open' if v is None else 'wrong'
P=dict(right=1,quiet=1,open=0,wrong=-1,unsupported=0)
for d in ('main','comp'):
    E=json.load(open(S+d+'/episodes.json')); pair={}
    for e in (E if isinstance(E,list) else E.get('episodes',[])):
        if 'pair' in e: pair[e.get('twin') or e.get('block')]=e['pair']
    for f in sorted(glob.glob(S+d+'/paired-*.jsonl')):
        R=[json.loads(l) for l in open(f)]; s=defaultdict(int); mv=Counter(); a=Counter(); b=Counter()
        for r in R:
            x,y=st(r['control'],r['gold']),st(r['candidate'],r['gold']); a[x]+=1; b[y]+=1; s[r['block']]+=P[y]-P[x]
            if r['control']!=r['candidate']: mv[x+'>'+y]+=1
        B=sorted(s); v=[s[k] for k in B]; n=len(R); rng=random.Random(104729); W=len(v)
        q=sorted(sum(rng.choices(v,k=W)) for _ in range(10000)); line=[d,os.path.basename(f)[7:-6],n,'net',sum(v),round(sum(v)/n,5),'block',round(q[250]/n,4),round(q[9749]/n,4),'+/-/0',sum(x>0 for x in v),sum(x<0 for x in v),sum(x==0 for x in v)]
        if 'shared_graph-minus-D_graph' in f:
            line+=['moves',dict(mv),'D',dict(a),'shared',dict(b)]
            if set(B)<=set(pair):
                Z=sorted({x for k in B for x in pair[k]}); rng=random.Random(104729); o=[]
                while len(o)<10000:
                    m=Counter(rng.choices(Z,k=len(Z))); w=[m[pair[k][0]]*m[pair[k][1]] for k in B]
                    if sum(w): o.append(F(sum(i*j for i,j in zip(w,v)),sum(w)*(n//W)))
                o.sort(); line+=['slot',len(Z),round(float(o[250]),4),round(float(o[9749]),4)]
        print(*line)
c=r=bad=0
for f in glob.glob(S+'mech/rows/*'):
    L=[json.loads(l) for l in open(f) if l.strip()]; c+=1; r+=len(L); bad+=sum(1 for x in L if x.get('ok') is False or x.get('failed') or x.get('passed') is False)
print('mechanics files',c,'rows',r,'marked bad',bad); print(json.dumps(L[0])[:300])
