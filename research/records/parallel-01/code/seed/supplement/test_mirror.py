"""POST HOC. Does the job's list of removed keys hold every legitimate mirrored key, and does the corrected rule rebuild the native table? No sealed file, no story. python -B test_mirror.py"""
import sys
sys.dont_write_bytecode = True
sys.path[:0] = [str(__import__("pathlib").Path(__file__).resolve().parent.parent / "code")]
from build_seed import *
base, inv = L.partial(REMOVED), L.inverse
removed = {tuple(k) for s in REMOVED for k in L.slots[s]}


def filled(slot, v, fixed):
    t, (a, b) = dict(base), L.slots[slot][0]
    t[a, b] = v
    m = (inv[b], inv[a])
    if not fixed or (m in removed and m != (a, b)):
        t[m] = inv[v]
    return t


kinds, bad_new, bad_old, n = {}, [], [], 0
for s in REMOVED:
    a, b = L.slots[s][0]
    m = (inv[b], inv[a])
    kinds[s] = "self-mirrored" if m == (a, b) else "mirror in table" if m in RULES else "no mirror in table"
    assert (m in removed) == (m in RULES), ("list incomplete", s)
    assert set(L.slots[s]) == {(a, b)} | ({m} if m in RULES else set()), ("slot keys", s)
    for v in sorted(set(RULES.values())):                                      # every value, not only the true one
        n += 1
        native = L.table(REMOVED, {REMOVED.index(s): v})
        native = {tuple(k): x for k, x in native.items()}
        bad_new += [(s, n)] * (filled(s, v, True) != native)
        bad_old += [(s, n)] * (filled(s, v, False) != native)
one = {k: next(s for s in REMOVED if kinds[s] == k) for k in sorted(set(kinds.values()))}
print(json.dumps(dict(kinds=kinds, one_slot_of_each_kind=one, tables_compared=n, corrected_differs=len(bad_new), frozen_differs=len(bad_old), frozen_differs_slots=sorted({s for s, _ in bad_old}))))
assert not bad_new and bad_old and len(one) >= 2
print("ok")
