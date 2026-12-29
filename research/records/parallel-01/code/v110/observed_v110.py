"""Observed replies, nothing injected: A, A2 and B against the family relation C on the unfiltered stream. python -B observed_v110.py [score]      Evaluator only; no reader.
C exists only for two people of the recorded family. Other pairs are counted as outside its cover and enter no error rate."""
from lane110 import *
import mini_kin
import random as _random
import tree_b
from policy import overlap


def replies():
    begin("obs")
    s, small, out = SPLITS["obs"], mini_kin.make(L.words, L.word_of), []
    reg = load(s["folder"] / "registry.json")
    for r in rows(s["sealed"] / "observed.jsonl"):
        edges = [tuple(e) for e in r["edges"]]
        for kind, q in [("standard", r["standard"])] + [("other", q) for q in r["other"]]:
            a, b = q["question"]
            out.append(dict(block=r["block"], family=reg[r["id"]], question_kind=kind, length=r["k"], a=q["composition"], a2=small(edges, a, b, RULES)["answer"], b=tree_b.reply(r["events"], a, b), c=q["tree"], c_covers=q["in_tree"]))
    write_rows(s["folder"] / "observed.jsonl", out)
    print("rows", len(out))


def tell(z, x, y):
    """Errors of two checkers where C covers both people."""
    o = overlap([(r[x], r[y], r["c"]) for r in z])
    first = [r for r in z if r["c"] is not None and r[x] is not None and r[x] != r["c"]]
    never = not any(r[y] is not None and r[y] != r["c"] for r in z)
    return dict(o, second_never_errs_anywhere=never, reading="the second checker has no error at all here, KINTYPE its conditional error is fixed by construction and shows no independence" if never else "both checkers err", second_wrong_given_first=None if not first else sum(r[y] is not None and r[y] != r["c"] for r in first) / len(first), same_value_given_first=None if not first else sum(r[y] == r[x] for r in first) / len(first), second_silent_given_first=None if not first else sum(r[y] is None for r in first) / len(first),
                first_accepts_unsupported=sum(r[x] is not None and r["c"] is None for r in z), second_accepts_unsupported=sum(r[y] is not None and r["c"] is None for r in z), unsupported=sum(r["c"] is None for r in z))


RATES = {"error of the first, per definite reply on supported": lambda t: (t["error_a"], t["both_definite_supported"]), "error of the second, per definite reply on supported": lambda t: (t["error_b"], t["both_definite_supported"]), "both wrong, per both definite": lambda t: (t["both_wrong"], t["both_definite_supported"]),
         "both wrong with one value, per both definite": lambda t: (t["same_wrong"], t["both_definite_supported"]), "second wrong given first wrong": lambda t: (t["both_wrong"], t["error_a"]), "agreement on an unsupported pair, per unsupported pair": lambda t: (t["unsupported_agreements"], t["unsupported"])}


def intervals(z, x, y, draws=10000):
    """Blocks of 50 families are drawn with replacement; a rate without a case in a draw is left out of that draw."""
    by = defaultdict(list)
    for r in z:
        by[r["block"]].append(r)
    T = {b: tell(v, x, y) for b, v in by.items()}
    names, out = sorted(T), {}
    for name, f in RATES.items():
        pair = [f(T[b]) for b in names]
        top, low = sum(p for p, _ in pair), sum(q for _, q in pair)
        r, got = _random.Random(104729), []
        for _ in range(draws):
            c = r.choices(pair, k=len(pair))
            q = sum(v for _, v in c)
            if q:
                got.append(sum(v for v, _ in c) / q)
        got.sort()
        out[name] = dict(count=[top, low], value=top / low if low else "unidentified", interval95=[got[25 * len(got) // 1000], got[-(-975 * len(got) // 1000) - 1]] if got else None, draws_without_a_case=draws - len(got))
    return out


def score():
    begin("obs")
    s = SPLITS["obs"]
    R, out = rows(s["folder"] / "observed.jsonl"), dict(note="Observed on one generator with one vocabulary. Not two origins. B reads the same family record from which C is computed; its errors come only from its own reading of the words.")
    for kind in ("standard", "other"):
        z = [r for r in R if r["question_kind"] == kind]
        inside = [r for r in z if r["c_covers"]]
        out[kind] = dict(questions=len(z), families=len({r["family"] for r in z}), blocks=len({r["block"] for r in z}), covered_by_c=len(inside), supported=sum(r["c"] is not None for r in inside),
                         definite={x: sum(r[x] is not None for r in z) for x in ("a", "a2", "b")}, a_definite_outside_c=sum(r["a"] is not None for r in z if not r["c_covers"]),
                         **{f"{x} against {y}": dict(counts=tell(inside, *p), rates=intervals(inside, *p)) for x, y, p in (("A", "B", ("a", "b")), ("A", "A2", ("a", "a2")))})
    save(s["folder"] / "observed-score.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    (score if sys.argv[1:] == ["score"] else replies)()
