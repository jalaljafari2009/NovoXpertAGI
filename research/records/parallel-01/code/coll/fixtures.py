"""Three small invented base cases for the mechanics. Types and words are letters; nothing here comes from a study panel.
A base case: five events in one scope (two origins for rule 0, three for rule 1), two in an unrelated scope, two ambiguous stories for rule 0, and questions at D."""
import sys
sys.path[:0] = [p for p in ("<local>", "<local>", "<local>", "<local>", "<local>") if p not in sys.path]
from itertools import product
FIRST = [("a", "b"), ("c", "d"), ("e", "f"), ("g", "h")]
VALUES = ("x", "y", "z")
TRUE = [("x", "y", "z", "x"), ("y", "z", "x", "y"), ("z", "x", "y", "z")]


def tongue():
    """Words, inverses, slots and the known part of the table. A story is a chain of letters."""
    letters = [*"abcdefghxyzkqpstuvmn"]
    inverse = {**{l: l + "i" for l in letters}, **{l + "i": l for l in letters}}
    words = {t: (t, "n") for t in inverse}
    back = lambda k: (inverse[k[1]], inverse[k[0]])
    base = {("x", "k"): "m", ("y", "k"): "m", ("z", "k"): "n",                       # cannot tell x from y
            ("x", "q"): "m", ("y", "q"): "n", ("z", "q"): "n",                       # cannot tell y from z
            ("x", "p"): "p", ("y", "p"): "s", ("z", "p"): "t"}
    for i, j in product(range(3), repeat=2):                                         # a story through two hidden slots
        base[VALUES[i], VALUES[j]] = "uvm"[(i + j) % 3]
    full = dict(base)
    for k, v in base.items():
        full[back(k)] = inverse[v]
    return words, inverse, [(k, back(k)) for k in FIRST], full


def chain(*types):
    """A story from letters: the read links in one direction, question first to last."""
    return dict(edges=[[i, i + 1, t] for i, t in enumerate(types)], query=[0, len(types)])


def base_cases():
    """[dict(name, donors {role: story}, truth, cases)]; roles r1 r2 (rule 0), r3 r4 r5 (rule 1), u1 u2 (other scope), a1 a2 (ambiguous)."""
    out = []
    plain = dict(r1=chain("a", "b"), r2=chain("a", "b", "p"), r3=chain("c", "d"), r4=chain("c", "d", "p"), r5=chain("c", "d"), u1=chain("e", "f"), u2=chain("e", "f", "p"))
    joint = dict(plain, r1=chain("a", "b", "k"), r3=chain("c", "d", "p"), r5=chain("c", "d", "p"))             # r1 alone leaves two values, r2 decides
    split = dict(plain, r2=chain("a", "b"), r4=chain("c", "d"), u2=chain("e", "f"))
    cases = dict(t0=chain("a", "b"), t1=chain("c", "d"), t2=chain("e", "f"), t3=chain("x", "k"), t4=chain("a", "c"), t5=chain("a", "b", "p"), t6=chain("c", "d", "p"), t7=chain("e", "f", "p"), t8=chain("g", "h"), t9=chain("a", "b", "c", "d"))
    for n, (donors, truth) in enumerate(zip((plain, joint, split), TRUE)):
        k = "q" if truth[0] in "yz" else "k"
        out.append(dict(name=f"invented-{n}", donors=dict(donors, a1=chain("a", "b", k), a2=chain("a", "b", k)), truth=truth, cases=cases))
    return out
