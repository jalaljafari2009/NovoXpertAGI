# SPDX-License-Identifier: MIT
"""Our checker: python -B ours.py family.json

It works from people, parents and partners only. It has no rule table and uses no code of
the brain. A fact is no, maybe or yes (0, 1, 2). ``UNSEEN`` stands for anybody who is not in
the file. A word is given when the facts settle it, whoever the unseen people are.

Definitions: half-siblings are siblings. The partner of an aunt or uncle is one too, and the
nephews and nieces of a partner are one's own. A partner counts as husband or wife, married or
not. The partner of a parent who is not a parent (a stepparent) is ``other``. So is everybody
without a word in the list, related or not. If two words fit, the first in ORDER is given.
"""
from __future__ import annotations

from functools import lru_cache
import json
import sys

NO, MAYBE, YES = 0, 1, 2
UNSEEN = None
WORDS = {"parent": ("father", "mother"), "child": ("son", "daughter"), "partner": ("husband", "wife"),
         "sibling": ("brother", "sister"), "grandparent": ("grandfather", "grandmother"),
         "grandchild": ("grandson", "granddaughter"), "parent_in_law": ("father-in-law", "mother-in-law"),
         "child_in_law": ("son-in-law", "daughter-in-law"), "aunt_uncle": ("uncle", "aunt"),
         "nephew_niece": ("nephew", "niece")}
ORDER = tuple(WORDS)


class Facts:
    """Every method answers "is x the ... of y?" with NO, MAYBE or YES."""

    def __init__(self, people):
        self.people = {p["name"]: p for p in people}
        for name in ("sibling", "aunt_uncle"):
            setattr(self, name, lru_cache(None)(getattr(self, name)))

    def _open(self, y):
        """May y have a parent who is not named as one?"""
        return y is UNSEEN or self.people[y]["parents"] is None or len(self.people[y]["parents"]) == 1

    def _parents(self, y):
        """Everybody who has to be tried as a parent of y."""
        known = [] if y is UNSEEN else self.people[y]["parents"] or []
        return [*known, UNSEEN] if self._open(y) else known

    def _partners(self, x):
        named = [q for q in self.people if q != x and self.partner(x, q) == YES]
        return [*named, UNSEEN] if x is UNSEEN or self.people[x]["partners"] is None else named

    def parent(self, x, y):
        if y is not UNSEEN and x in (self.people[y]["parents"] or ()):
            return YES
        return MAYBE if self._open(y) else NO

    def partner(self, x, y):
        lists = [UNSEEN if p is UNSEEN else self.people[p]["partners"] for p in (x, y)]
        if any(told is not None and other in told for told, other in zip(lists, (y, x))):
            return YES
        return NO if any(told is not None for told in lists) else MAYBE

    def sibling(self, x, y):
        if x == y and x is not UNSEEN:
            return NO
        return max((min(self.parent(p, x), self.parent(p, y)) for p in {*self._parents(x), *self._parents(y)}), default=NO)

    def grandparent(self, x, y):
        return max((min(self.parent(p, y), self.parent(x, p)) for p in self._parents(y)), default=NO)

    def aunt_uncle(self, x, y):
        by_blood = max((min(self.parent(p, y), self.sibling(x, p)) for p in self._parents(y)), default=NO)
        by_partner = max((min(self.parent(p, y), self.sibling(q, p)) for q in self._partners(x)
                          for p in self._parents(y) if p != x), default=NO)
        return max(by_blood, by_partner)

    def parent_in_law(self, x, y):
        return max((min(self.partner(y, q), self.parent(x, q)) for q in self._partners(y)), default=NO)

    def child(self, x, y):
        return self.parent(y, x)

    def grandchild(self, x, y):
        return self.grandparent(y, x)

    def child_in_law(self, x, y):
        return self.parent_in_law(y, x)

    def nephew_niece(self, x, y):
        return self.aunt_uncle(y, x)

    def descends(self, x, y):
        """Is x known to come from y?"""
        todo, seen = [x], set()
        while todo:
            for p in self.people[todo.pop()]["parents"] or ():
                if p == y:
                    return True
                if p not in seen:
                    seen.add(p)
                    todo.append(p)
        return False


def relation(facts, x, y):
    """(relation, reason). The relation is one of ORDER, ``other`` or ``unknown``."""
    found = {name: getattr(facts, name)(x, y) for name in ORDER}
    sure = [name for name in ORDER if found[name] == YES]
    if sure:
        return sure[0], "the facts say so"
    if facts.descends(x, y) or facts.descends(y, x):
        return "other", "one comes from the other, further apart than grandparents"
    maybe = [name for name in ORDER if found[name] == MAYBE]
    return ("unknown", "could be: " + ", ".join(maybe)) if maybe else ("other", "no word fits")


def answer(facts, x, y, decide=relation):
    name, why = decide(facts, x, y)
    if name in WORDS:
        sex = facts.people[x]["sex"]
        if sex is None:
            return "unknown", f"{name}, but the sex is not known"
        return WORDS[name][sex == "female"], why
    return name, why


def main(path, decide=relation):
    with open(path, encoding="utf-8") as file:
        family = json.load(file)
    facts = Facts(family["people"])
    for x, y in family["questions"]:
        word, why = answer(facts, x, y, decide)
        print(json.dumps({"question": [x, y], "answer": word, "why": why}))


if __name__ == "__main__":
    main(sys.argv[1])
