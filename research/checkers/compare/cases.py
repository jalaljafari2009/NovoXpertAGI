# SPDX-License-Identifier: MIT
"""Invented families in the exchange format, with questions that follow no definition.

A question is chosen by the link between two people: the shortest ways from one to the other
over parents, children and partners. No relation word is used here.
"""
from __future__ import annotations

from collections import deque
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "benchmarks/family-rules-1"))
from families import Family  # noqa: E402

KINDS = ("ordinary", "blended", "unknown_facts")
MAX_STEPS = 5


def people_of(family, rnd):
    """[{name, sex, parents, partners}]. The invented world begins with the founders: no parents."""
    order = list(range(len(family.male)))
    rnd.shuffle(order)                          # Neither names nor places tell who came first.
    name = {p: f"P{i + 1:02}" for i, p in enumerate(order)}
    partners = {p: set() for p in order}
    for a, b in family.spouse.items():
        partners[a].add(b)
    for father, mother in set(family.parents.values()):         # Unmarried parents who live together.
        if father not in family.spouse and mother not in family.spouse:
            partners[father].add(mother)
            partners[mother].add(father)
    return [{"name": name[p], "sex": "male" if family.male[p] else "female",
             "parents": sorted(name[q] for q in family.parents.get(p, ())),
             "partners": sorted(name[q] for q in partners[p])} for p in order]


def forget(people, rnd):
    """Take facts away. ``null`` means not known, and a list with one parent means one is missing."""
    for person in people:
        chance = rnd.random()
        if chance < .2:
            person["parents"] = None
        elif chance < .35 and len(person["parents"]) == 2:
            person["parents"] = [rnd.choice(person["parents"])]
        if rnd.random() < .1:
            person["partners"] = None
        if rnd.random() < .1:
            person["sex"] = None


def links(people, start):
    """{person: "parent > child x2"}: the shortest ways from ``start``, and how many there are."""
    steps = {p["name"]: set() for p in people}
    for p in people:
        for q in p["parents"] or ():
            steps[p["name"]].add(("parent", q))
            steps[q].add(("child", p["name"]))
        for q in p["partners"] or ():
            steps[p["name"]].add(("partner", q))
            steps[q].add(("partner", p["name"]))
    ways, far, todo = {start: [()]}, {start: 0}, deque([start])
    while todo:
        here = todo.popleft()
        if far[here] == MAX_STEPS:
            continue
        for word, there in sorted(steps[here]):
            if there not in far:
                far[there], ways[there] = far[here] + 1, []
                todo.append(there)
            if far[there] == far[here] + 1:
                ways[there] += [(*way, word) for way in ways[here]]
    out = {}
    for person, found in ways.items():
        shapes = sorted({way: found.count(way) for way in found}.items())
        out[person] = " or ".join(" > ".join(way) + (f" x{n}" if n > 1 else "") for way, n in shapes)
    return out


def case(plan, kind, number):
    """One family file and, beside it, the link of each question."""
    rnd = random.Random(f"{plan['seed']}/questions/{kind}/{number}")
    # Unknown facts in both other kinds of family, in turn.
    source = {"ordinary": "both_sides", "blended": "blended"}.get(kind) or ("both_sides", "blended")[number % 2]
    people = people_of(Family(f"{plan['seed']}/{kind}/{number}", source), rnd)
    if kind == "unknown_facts":
        forget(people, rnd)
    names, by_link, far = sorted(p["name"] for p in people), {}, []
    for asker in names:
        found = links(people, asker)
        for other in names:
            if other in found and other != asker:
                by_link.setdefault(found[other], []).append((other, asker))
            elif other not in found:
                far.append((other, asker))
    chosen = [(pair, "no short link") for pair in rnd.sample(far, min(len(far), plan["unlinked_questions_per_family"]))]
    shapes = sorted(by_link)
    rnd.shuffle(shapes)
    for shape in shapes:
        rnd.shuffle(by_link[shape])
    while len(chosen) < plan["questions_per_family"] and any(by_link.values()):       # One of each link, again and again.
        for shape in shapes:
            if by_link[shape] and len(chosen) < plan["questions_per_family"]:
                chosen.append((by_link[shape].pop(), shape))
    chosen.sort()
    return {"id": f"{kind}-{number:03}", "kind": kind, "links": [link for _, link in chosen],
            "family": {"people": people, "questions": [list(pair) for pair, _ in chosen]}}


def all_cases(plan):
    return [case(plan, kind, n) for kind in KINDS for n in range(plan["families_per_kind"])]
