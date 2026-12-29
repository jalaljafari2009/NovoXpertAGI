"""Coordinator's recount of Seed main. Standard library; own code, conventions of OVERVIEW.md."""
import json,random,sys
from fractions import Fraction as F
from collections import Counter,defaultdict
D=sys.argv[1]; E=json.load(open(D+"/episodes.json")); pair={e["twin"]:e["pair"] for e in E}
def st(r,k): v=r[k]; g=r["gold"]; return ("quiet" if v is None else "unsupported") if g is None else "right" if v==g else "open" if v is None else "wrong"
for route in ("21101-B","22307-B"):
  for name in ("pair-minus-split","pair-minus-no_lesson","split-minus-no_lesson","pair-minus-forecast_only","pair-minus-trace_shuffled","all24-minus-no_lesson"):
    R=[json.loads(l) for l in open(f"{D}/paired-{route}-{name}.jsonl")]
    s=defaultdict(int); n=Counter(); mv=Counter(); c=Counter(); cc=Counter()
    for r in R:
        a,b=st(r,"control"),st(r,"candidate"); n[r["block"]]+=1; c[a]+=1; cc[b]+=1
        P=dict(right=1,quiet=1,open=0,wrong=-1,unsupported=0); s[r["block"]]+=P[b]-P[a]
        if a!=b: mv[a+">"+b]+=1
    B=sorted(s); T=sum(s.values()); N=len(R)
    print(route,name,"n",N,"net",T,round(T/N,4),"control",dict(c),"candidate",dict(cc),"moves",dict(mv))
    if name!="pair-minus-split": continue
    rng=random.Random(104729); W=len(B); v=[s[b] for b in B]
    d=sorted(sum(rng.choices(v,k=W)) for _ in range(10000)); print("   block interval",d[250]/N,d[9749]/N,"+/-/0",sum(x>0 for x in v),sum(x<0 for x in v),sum(x==0 for x in v),"without best",(T-max(v))/(N-n[B[0]]))
    S=sorted({x for b in B for x in pair[b]}); rng=random.Random(104729); o=[]
    while len(o)<10000:
        m=Counter(rng.choices(S,k=len(S))); w=[m[pair[b][0]]*m[pair[b][1]] for b in B]
        if sum(w): o.append(F(sum(x*y for x,y in zip(w,v)),sum(w)*96))
    o.sort(); print("   slot interval",float(o[250]),float(o[9749]),"slots",len(S))
    l={x:sum(s[b] for b in B if x not in pair[b])/(96*sum(x not in pair[b] for b in B)) for x in S}; print("   leave one slot out, least",min(l.items(),key=lambda t:t[1]))
