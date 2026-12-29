"""Coordinator's recount of seed parts B and out-of-menu from written answers. python -B seed_build_recount.py"""
import json,glob,os
S='<local>'
J=lambda p:json.load(open(S+p,encoding='utf-8'))
snap=J('build-out/snapshots.json')
print('snapshot type',type(snap).__name__, list(snap)[:8] if isinstance(snap,dict) else len(snap))
snaps=snap if isinstance(snap,list) else snap.get('snapshots') or snap.get('checkpoints') or snap
native=snaps[-1]['views']['admitted']['answers']
for n in ('registered-cold-answers','cold-answers'):
    a=J('build-supplement/%s.json'%n); d=[u for u in native if a[u]!=native[u]]
    print(n,len(a),'differ',len(d),d)
sc=J('build-out/score.json')
for c in sc['checkpoints']:
    print(c['episodes'],{v:(x['right'],x['wrong'],x['points'],x['wrong_values'],x['rules']) for v,x in c['views'].items()})
for f in sorted(glob.glob(S+'oom/paired-*.jsonl')):
    rows=[json.loads(l) for l in open(f,encoding='utf-8')]
    if 'minus-no_lesson' in f or 'pair-minus-split' in f:
        keys=[k for k in rows[0] if k not in('uid','unit','block')]
        print(os.path.basename(f),len(rows), 'answers changed',sum(r['control']!=r['candidate'] for r in rows))
