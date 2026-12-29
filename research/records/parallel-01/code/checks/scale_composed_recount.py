"""Coordinator's recount of Scale run 1b (composed answers) and of the deferred-hub rows."""
import json,glob,os
from collections import Counter
S='<local>'
for n in (1000,10000,100000):
    R=[json.loads(l) for l in open(S+f'e2e1b/{n}.jsonl',encoding='utf-8')]
    q=[r for r in R if 'relation' in r]
    ph=Counter((r['kind'],r['status'],r['relation']==r['expected'], r['relation'] is None) for r in q)
    print(n,len(R),Counter(r['kind'] for r in R),'unequal',sum(1 for r in R if 'equal' in r and r['equal'] is not True),'as_expected false',sum(r['as_expected'] is not True for r in q))
    print('  answers (kind,status,relation==expected,none):',dict(ph)); print('  end',R[-1]['stores_equal'])
for d in ('checked','timed'):
    for f in sorted(glob.glob(S+f'explore/100000/{d}/*')): print(f[len(S):],os.path.getsize(f))
