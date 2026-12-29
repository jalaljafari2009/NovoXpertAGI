"""Theory-only policy functions. Inputs are learner-visible forecast records.
World rows and slot keys use zero-based local coordinates. No truth access.
Probe layout matches the archived form (uid, canonical_family, forecasts, proof_slots).
"""
from hashlib import sha256
from itertools import combinations


def check(worlds, lesson, probes):
    if not worlds or not lesson or len(set(map(tuple,worlds)))!=len(worlds):raise ValueError('worlds')
    width=len(worlds[0])
    if not width or not all(len(w)==width for w in worlds):raise ValueError('width')
    if not all(type(k)==int and 0<=k<width for k in lesson):raise ValueError('slot')
    if not any(all(w[j]==x for j,x in lesson.items()) for w in worlds):raise ValueError('outside domain')
    if len({p[0] for p in probes})!=len(probes):raise ValueError('alias collision')
    for uid,root,y,s in probes:
        if not root or not uid or len(y)!=len(worlds) or len(s)!=len(worlds):raise ValueError('probe')
        if any(t is not None and not isinstance(t,str) for t in y):raise ValueError('forecast')
        if any(not set(a)<=set(range(width)) for a in s):raise ValueError('proof')

def changed(w,x,j):
    return w[j]!=x[j] and all(v==x[k] for k,v in enumerate(w) if k!=j)

def probes_for(worlds,lesson,probes,spent=()):
    check(worlds,lesson,probes)
    same=[i for i,w in enumerate(worlds) if all(w[j]==v for j,v in lesson.items())]
    out={}
    for p in probes:
        uid,root,y,_=p
        if root in spent:continue
        expected={y[i] for i in same}
        if None in expected or len(expected)!=1:continue
        value=next(iter(expected))
        sep={h for h,z in enumerate(y) if z not in (value,None)}
        if not sep:continue
        single={j:{h for h in sep if any(changed(worlds[i],worlds[h],j) for i in same)} for j in lesson}
        out[uid]=(p,value,sep,single)
    return out

def first(worlds,lesson,probes,spent=(),slots=True):
    rows=probes_for(worlds,lesson,probes,spent)
    def rank(uid):
        _,_,sep,focus=rows[uid]
        return (-sum(bool(v) for v in focus.values()) if slots else 0,-len(sep),
                sha256(('B016-v1|'+uid).encode()).digest(),uid)
    return min(rows,key=rank) if rows else None

def evidence(worlds, observed):
    """Observed entries are (probe, actual_term_or_None).
    Returns possible worlds, fixed values, supporting families, and two-family candidates.
    A candidate is never automatically approved or delivered across a site boundary.
    """
    if len(set(p[1] for p,t in observed))!=len(observed):raise ValueError('duplicate family')
    valid=[(p,t) for p,t in observed if t is not None]
    live=[i for i in range(len(worlds)) if all(p[2][i] in (None,t) for p,t in valid)]
    if not live or not valid:return live,{},{},{}
    fixed={j:v for j,v in enumerate(worlds[live[0]]) if all(worlds[i][j]==v for i in live)}
    def vote(p,t,i,j):
        return p[2][i]==t and j in p[3][i] and any(changed(worlds[i],w,j) and p[2][h] not in (None,t) for h,w in enumerate(worlds))
    roots={j:{p[1] for p,t in valid if all(vote(p,t,i,j) for i in live)} for j in fixed}
    return live,fixed,roots,{j:v for j,v in fixed.items() if len(roots[j])>=2}

def choose_pair(worlds,lesson,probes,spent=()):
    """Plan both checks before observing either reply. A distinct operator is not implied by distinct roots."""
    options=probes_for(worlds,lesson,probes,spent)
    def score(a,b):
        p,_,sep1,single1=options[a]
        q,_,sep2,single2=options[b]
        exposed=[len(single1[j]|single2[j]) for j in lesson]
        credit=0
        for u,v in zip(p[2],q[2]):
            if u is None or v is None: continue
            _,_,_,earn=evidence(worlds,[(p,u),(q,v)])
            credit+=len(set(lesson)&set(earn))
        return (-sum(x>0 for x in exposed),-min(exposed),-credit,-len(sep1|sep2),
                sha256(('P19|'+a+'|'+b).encode()).digest(),a,b)
    pairs=[(a,b) for a,b in combinations(sorted(options),2) if options[a][0][1]!=options[b][0][1]]
    if pairs:return min(pairs,key=lambda pair:score(*pair))
    pick=first(worlds,lesson,probes,spent)
    return (pick,) if pick else ()

def propose(worlds,lesson,observed,mode):
    """Only an isolated hypothetical read. Evaluate statuses separately."""
    live,fixed,roots,two=evidence(worlds,observed)
    if not live:return 'conflict',{}
    two={j:x for j,x in two.items() if j in lesson}
    if mode=='fresh2':return 'gated',two
    if mode not in ('relearn','forced','one'):raise ValueError(mode)
    if any(all(worlds[h][j]==v for j,v in lesson.items()) for h in live):
        return 'carried',dict(lesson)
    keep={} if mode=='relearn' else {j:v for j,v in lesson.items() if fixed.get(j)==v and (mode=='forced' or roots.get(j))}
    return 'disputed',{**keep,**two}

def target_followup(worlds,lesson,probes,spent,observed):
    """One additional question, in an isolated dispute, to corroborate a *retained* value.
    No second endpoint of a used root. No vote for an unknown term. All ranks frozen before asking.
    Return a plan and alternatives. A licensed verifier still needs separate error provenance.
    """
    check(worlds,lesson,probes)
    live,fixed,votes,earned=evidence(worlds,observed)
    targets={j for j,x in lesson.items() if fixed.get(j)==x and j not in earned}
    if not targets or not live or any(all(worlds[h][j]==v for j,v in lesson.items()) for h in live):
        return None,[],[]
    forbidden=set(spent)|{p[1] for p,t in observed}
    rows=[]
    for p in probes:
        name,root,ans,_=p
        if root in forbidden:continue
        gain=[]
        for i in live:
            if ans[i] is None:gain.append(0);continue
            status,_,_,ok=evidence(worlds,observed+[(p,ans[i])])
            gain.append(len(targets&set(ok)) if status else 0)
        rows.append((-sum(gain),-min(gain),sha256(('follow19|'+name).encode()).digest(),name))
    rows.sort()
    approved=[r[-1] for r in rows if r[0]<0]
    return (approved[0] if approved else None),approved,[r[-1] for r in rows]
