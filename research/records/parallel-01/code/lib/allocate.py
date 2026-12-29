"""Slot pairs of every lane, from hashes only. No data, no reading. python -B allocate.py [check]"""
import sys
from base import *
from hashlib import sha256
from collections import Counter
LANES = ("seed", "v110", "coll")
OUT = LIB / "ALLOCATION.json"


def values(slot):
    first = L.slots[slot][0]
    return 2 if (K.INVERSE_TYPE[first[1]], K.INVERSE_TYPE[first[0]]) == first else 3


def order(pairs, lane, turn):
    return sorted(pairs, key=lambda p: sha256(f"p01/alloc/{lane}/{turn}|{p[0]},{p[1]}".encode()).hexdigest())


def allocate():
    nine = [p for p in combinations(range(len(L.slots)), 2) if values(p[0]) * values(p[1]) == 9]
    out = dict(slots=len(L.slots), two_valued=[s for s in range(len(L.slots)) if values(s) == 2], nine_world_pairs=len(nine), text='sha256("p01/alloc/<lane>/<turn>|a,b"), a < b', lanes={})
    for lane in LANES:
        turn = 0
        while True:
            seq, used, main = order(nine, lane, turn), Counter(), []
            for p in seq:
                if len(main) < 24 and max(used[p[0]], used[p[1]]) < 6:
                    main.append(p)
                    used.update(p)
            if len(main) == 24:
                break
            turn += 1
        rest = [p for p in seq if p not in main]
        out["lanes"][lane] = dict(turn=turn, main=main, dev=rest[:6], left=rest[6:], uses={str(s): used[s] for s in sorted(used)})
    out["integ"] = order(nine, "integ", 0)[0]
    return json.loads(json.dumps(out))


if __name__ == "__main__":
    got = allocate()
    if sys.argv[1:] == ["check"]:
        raise SystemExit(0 if load(OUT) == got else "The allocation differs")
    if OUT.exists():
        raise SystemExit("Allocated already")
    save(OUT, got)
    print(json.dumps(got))
