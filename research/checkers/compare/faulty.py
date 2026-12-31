# SPDX-License-Identifier: MIT
"""Our checker with deliberate mistakes: python -B faulty.py --fault NAME [--fault NAME] family.json

Only for testing the comparison. It shares all its code with ours.py, so the two are NOT
independent, and their agreement says nothing about anybody's rules.
"""
from __future__ import annotations

import argparse
import time

import ours


def swapped(one, two):
    return lambda facts, x, y, name: {one: two, two: one}.get(name, name)


def instead(name, other):
    return lambda facts, x, y, found: other if found == name else found


def full_siblings_only(facts, x, y, name):
    one, two = (set(facts.people[p]["parents"] or ()) for p in (x, y))
    return "other" if name == "sibling" and one != two else name


FAULTS = {"aunt_is_niece": swapped("aunt_uncle", "nephew_niece"), "grandparent_is_grandchild": swapped("grandparent", "grandchild"),
          "no_in_laws": instead("parent_in_law", "other"), "child_in_law_is_child": instead("child_in_law", "child"),
          "partner_unknown": instead("partner", "unknown"), "full_siblings_only": full_siblings_only,
          "guesses": instead("unknown", "other")}       # Takes what is not known for not true.


def with_faults(names):
    def decide(facts, x, y):
        found, why = ours.relation(facts, x, y)
        for name in names:
            found = FAULTS[name](facts, x, y, found)
        return found, why
    return decide


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fault", choices=[*sorted(FAULTS), "hangs", "crashes", "rubbish", "floods"], action="append", required=True)
    parser.add_argument("family")
    args = parser.parse_args()
    if "hangs" in args.fault:
        time.sleep(600)
    if "crashes" in args.fault:
        raise RuntimeError("deliberate")
    while "floods" in args.fault:
        print("x" * 10000)
    if "rubbish" in args.fault:
        print('not json\n[1, 2]\n{"question": "P01"}\n{"question": ["P01", "nobody"], "answer": "aunt"}\n\x00\n' + "[" * 100000)
    else:
        ours.main(args.family, with_faults(args.fault))


if __name__ == "__main__":
    main()
