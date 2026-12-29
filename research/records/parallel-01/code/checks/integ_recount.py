"""Coordinator's recount of the integration run from its rows."""
import json
from collections import Counter,defaultdict
R=[json.loads(l) for l in open('<local>') if l.strip()]
def st(v,g): return ('quiet' if v is None else 'unsupported') if g is None else 'right' if v==g else 'open' if v is None else 'wrong'
V=defaultdict(list)
for r in R: V[r['view']].append(r)
for v,x in V.items(): print(v,len(x),len({r['case'] for r in x}),'prior',dict(Counter(st(r['control'],r['gold']) for r in x)),'view',dict(Counter(st(r['candidate'],r['gold']) for r in x)),'moves',dict(Counter(st(r['control'],r['gold'])+'>'+st(r['candidate'],r['gold']) for r in x if r['control']!=r['candidate'])))
