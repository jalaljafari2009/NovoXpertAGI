"""Local bindings of Brain 01.9: the private vocabulary, the native solver, folders, routes. No torch, no label."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(HERE), "<local>", "<local>", "<local>", "<local>", "<local>", "<local>"]
import common as old
from common import json, load, random, save, sha, time
import core17
core17.SALT = "brain-019"
from core17 import *
K, G, RULES, POOL, NAMES = old.resources()
from readouts import *
SEED = "brain-019"
MAIN = "21101-B"                                                   # reader seed and readout of the primary route
ROUTES = (MAIN, "21101-A", "21101-S", "22307-B")
VIEW = "23509"                                                     # the different view of the rechecks; 24733 stays untouched


def classes():
    """The eleven alias classes of the table, a key and its mirror image, as in 01.6."""
    out, done = [], set()
    for k in sorted(RULES):
        if k not in done:
            back = K.INVERSE_TYPE[k[1]], K.INVERSE_TYPE[k[0]]
            both = [k] + ([back] if back in RULES and back != k else [])
            if len(both) == 2 and K.INVERSE_TYPE[RULES[k]] != RULES[back]:
                raise SystemExit("The table is not consistent under inversion")
            done |= set(both)
            out.append(tuple(both))
    return out


L = Lang(K.LEXICON, K.INVERSE_TYPE, K.WORD_OF, RULES, classes(), K.solve)


def rows(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def write_rows(path, items):
    with open(path, "w", encoding="utf-8", newline="\n") as h:
        for x in items:
            h.write(json.dumps(x) + "\n")


def graphs(folder, reader):
    """{story: {readout: read links}} for one reader. A: the reader's own rule. B: per anchor and slot only the highest emitted scores, ties kept. S: one best end pair per anchor and slot."""
    return {r["id"]: dict(A=[tuple(e) for e in r["edges"]], B=sorted(anchor_top([tuple(e) for e in r["edges"]], r["evidence"])), S=[tuple(e) for e in r["sharp"]]) for r in rows(Path(folder) / f"panel-{reader}.jsonl")}


def view_of(folder, route=MAIN):
    """uid -> (read links, question, sexes by position). Positions follow the sealed renumbering in `people`."""
    reader, readout = route.split("-")
    g, items = graphs(folder, reader), {i["id"]: i for i in load(Path(folder) / "items.json")}
    def one(uid):
        i, p = items[uid], items[uid]["people"]
        return g[uid][readout], tuple(p.index(x) for x in i["question"]), [i["genders"][x] for x in p]
    return one


def forecast(uid, root, edges, query, pair, W):
    """L.forecast, with one short cut: if the solver never asks for a hidden key, no world can differ and no slot is on the proof."""
    w = Watch(L.partial(pair), {k for s in pair for k in L.slots[s]})
    z = L.solve(edges, query, w)
    return L.forecast(uid, root, edges, query, pair, W) if w.hit else Donor(uid, root, (z["answer"],) * len(W), (frozenset(),) * len(W))


def reciprocal(edges, sexes):
    """The links whose declared inverse is read too, with the given forms of both people."""
    return sorted(views(edges, dict(enumerate(sexes)), dict(words=L.words, inverse=L.inverse))[1])


def tables_of(pair, W):
    rest = L.partial(pair)
    return [L.table(pair, dict(enumerate(w)), rest) for w in W]


def usage():
    """CPU seconds and peak memory of this process, appended to USAGE.jsonl at its end. Children count for themselves."""
    import ctypes
    from ctypes import wintypes
    class M(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in ("peak", "now", "a", "b", "c", "d", "e", "f")]
    m, k, p = M(), ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    m.cb = ctypes.sizeof(M)
    k.GetCurrentProcess.restype = wintypes.HANDLE
    p.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(M), wintypes.DWORD]
    p.GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(m), m.cb)
    with open(BASE / "USAGE.jsonl", "a", encoding="utf-8", newline="\n") as h:
        h.write(json.dumps(dict(what=" ".join([Path(sys.argv[0]).name, *map(str, sys.argv[1:])]).replace("\\", "/"), cpu_seconds=round(time.process_time(), 1), peak_mb=round(m.peak / 2 ** 20, 1))) + "\n")


if sys.argv and Path(sys.argv[0]).name.endswith("19.py"):
    import atexit
    atexit.register(usage)
