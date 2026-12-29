# SPDX-License-Identifier: MIT
"""Build the package family-rules-1 by trying all 400 pairs of relation words.

  python -B research/benchmarks/family-rules-1/build.py --check    compare with the stored file
  python -B research/benchmarks/family-rules-1/build.py --write    write the file again
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from families import TYPE, WORDS, Family, always, cases, count, words_for  # noqa: E402

TARGET = Path(__file__).resolve().parents[3] / "applications/cli/data/family-rules-1.json"
SEED, FAMILIES = "rules-1", 900
RUNS = {"one_side": ("one_side", False), "blood": ("both_sides", False),
        "both_sides": ("both_sides", True), "blended": ("blended", True)}
MEN = "Adam Ben Carl Dan Emil Finn Gus Hugo Ivan Jon Karl Leo Max Nils Omar Paul Quin Reza Sam Tom".split()
WOMEN = "Ava Bea Cleo Dora Eva Fay Gina Hana Ida June Kim Lena Mary Nora Olga Pia Rosa Sara Tina Uma".split()
PARTNERS = "The two parents need not be married to each other."
HALF = "Half-siblings share only one parent, so they can have other relatives on the other side."
LIMITS = {
    ("sibling", None): HALF, (None, "sibling"): HALF, ("child", "parent"): PARTNERS,
    (None, "spouse"): "The person can be married to someone who is not the other parent or grandparent.",
    ("spouse", None): "A husband or wife can have children, and so grandchildren, from another partner.",
    ("child-in-law", None): "A son-in-law or daughter-in-law can have children from another partner. " + PARTNERS,
    ("parent", "parent-in-law"): "A parent can be married to someone who is not the other parent.",
    ("nephew or niece", None): "The other person can belong to the other side of the family of the nephew or niece.",
    ("grandchild", None): "The other person can belong to the other side of the family of the grandchild.",
    ("aunt or uncle", "parent"): "Holds for aunts and uncles by blood only. The parents of an aunt or uncle by marriage "
                                 "are not grandparents.",
    ("child", "nephew or niece"): "Holds for nephews and nieces by blood only. A child's nephew or niece can come from "
                                  "the family of the child's husband or wife."}


def run(name):
    kind, by_marriage = RUNS[name]
    return count(kind, by_marriage, FAMILIES, SEED)


def limit(rule):
    first, second = TYPE[rule[0]], TYPE[rule[1]]
    return next(LIMITS[k] for k in ((first, second), (None, second), (first, None)) if k in LIMITS)


def counterexamples(rules):
    """{rule: the case from the smallest family in which it fails}"""
    found = {}
    for kind in ("both_sides", "blended"):
        families = sorted((Family(f"{SEED}/{n}", kind) for n in range(FAMILIES)), key=lambda f: len(f.male))
        for family in families:
            if len(found) == len(rules):
                return found
            relations, by_pair = family.relations(), {}
            for a, first, b, second, c in cases(relations):
                by_pair.setdefault((first, second), []).append((a, b, c))
            for rule in rules - set(found):
                bad = [(a, b, c) for a, b, c in by_pair.get(rule[:2], ()) if c not in relations[a].get(rule[2], ())]
                if bad:
                    found[rule] = describe(family, relations, rule, *min(bad))
    return found


def describe(family, relations, rule, a, b, c):
    names, used = {}, {True: iter(MEN), False: iter(WOMEN)}

    def name(p):
        if p not in names:
            names[p] = next(used[family.male[p]])
        return names[p]
    first, second, result = rule
    out = {"relations": [[name(a), first, name(b)], [name(b), second, name(c)]]}
    real = sorted(relations[a].get(result, ()))
    but = (f"{name(a)}'s {result} is {' or '.join(name(p) for p in real)}, not {name(c)}." if real
           else f"{name(a)} has no {result}.")
    also = sorted(words_for(relations, a, c))
    return dict(out, but=but + (f" {name(c)} is {name(a)}'s {also[0]}." if also else ""))


def build():
    with ProcessPoolExecutor(len(RUNS)) as pool:
        counted = dict(zip(RUNS, pool.map(run, RUNS)))
    sure = {name: always(rows) for name, rows in counted.items()}
    groups = {"always": sure["both_sides"] & sure["blended"], "usual": sure["both_sides"] - sure["blended"],
              "never": (sure["one_side"] | sure["blood"]) - sure["both_sides"]}
    # A pair with a true result needs no false one beside it.
    settled = {rule[:2] for rule in groups["always"] | groups["usual"]}
    groups["never"] = {rule for rule in groups["never"] if rule[:2] not in settled}
    against, rules = counterexamples(groups["usual"] | groups["never"]), []
    for group, members in groups.items():
        for rule in sorted(members):
            checked = {}
            for name in ("both_sides", "blended"):
                total, true = counted[name][rule[:2]]
                checked[name] = [true.get(rule[2], 0), total]
            rules.append({"rule": list(rule), "group": group, "checked": checked,
                          "limits": "No counterexample was found in these cases. That is not a proof."
                          if group == "always" else limit(rule), "counterexample": against.get(rule)})
    return {"package": "family-rules-1", "version": 1, "licence": "MIT",
            "origin": "All 400 pairs of the 20 words were tried on invented families, see "
                      "research/benchmarks/family-rules-1. No story and no other data set was used.",
            "meanings": ["[first, second, result]: the SECOND of my FIRST is my RESULT. The three people differ.",
                         "The partner of an aunt or uncle is an aunt or uncle too.",
                         "Siblings share at least one parent.", "Nobody has two husbands or wives at a time."],
            "not_modelled": ["adoption", "marriage between relatives", "same-sex couples"],
            "groups": {"always": "True in every case, also in blended families.",
                       "usual": "True in ordinary families. Fails in some real ones, for example with half-siblings.",
                       "never": "Looks true and is not. Never installed."},
            "words": [word for pair in WORDS.values() for word in pair], "rules": rules}


def encode(package):
    """One rule per line, so that a change of one rule is one line in a comparison."""
    rules = ",\n".join("  " + json.dumps(rule, sort_keys=True) for rule in package["rules"])
    head = json.dumps({k: v for k, v in package.items() if k != "rules"}, indent=1)
    return (head[:-2] + ',\n "rules": [\n' + rules + "\n ]\n}\n").encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--check", action="store_true")
    what.add_argument("--write", action="store_true")
    args = parser.parse_args()
    built = build()
    data = encode(built)
    if args.write:
        TARGET.write_bytes(data)
    elif TARGET.read_bytes() != data:
        raise SystemExit("The stored package differs from a new build")
    print({g: sum(r["group"] == g for r in built["rules"]) for g in built["groups"]}, "OK")


if __name__ == "__main__":
    main()
