# SPDX-License-Identifier: MIT
"""Invented families in which every relation is known, to test "A's FIRST's SECOND is A's RESULT".

Kinds:
  one_side    who marries in has no relatives. Rules that only look true look true here.
  both_sides  both partners have relatives of their own. One marriage each.
  blended     also half-siblings, earlier partners with their own relatives, unmarried parents.

Siblings share at least one parent. Not modelled: adoption, marriage between relatives,
same-sex couples. The counts describe this generator and not real people.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import random

KINDS = ("one_side", "both_sides", "blended")
# type -> (word for a man, word for a woman)
WORDS = {"parent": ("father", "mother"), "child": ("son", "daughter"), "sibling": ("brother", "sister"),
         "spouse": ("husband", "wife"), "grandparent": ("grandfather", "grandmother"),
         "grandchild": ("grandson", "granddaughter"), "parent-in-law": ("father-in-law", "mother-in-law"),
         "child-in-law": ("son-in-law", "daughter-in-law"), "aunt or uncle": ("uncle", "aunt"),
         "nephew or niece": ("nephew", "niece")}
TYPE = {word: kind for kind, pair in WORDS.items() for word in pair}


class Family:
    def __init__(self, seed, kind):
        self.rnd, self.kind = random.Random(f"{seed}/{kind}"), kind
        self.male, self.parents, self.spouse, self.kids = [], {}, {}, defaultdict(list)
        founders = 1 if kind == "one_side" else self.rnd.randint(2, 4)
        level = [kid for _ in range(founders) for kid in self.children(*self.couple())]
        for _ in range(3 if kind == "one_side" else 2):
            if level and len(self.male) <= 45:
                level = self.marry_in(level) if kind == "one_side" else self.marry_each_other(level)

    def person(self, male):
        self.male.append(male)
        return len(self.male) - 1

    def marry(self, a, b):
        self.spouse[a], self.spouse[b] = b, a

    def couple(self):
        pair = self.person(True), self.person(False)
        self.marry(*pair)
        return pair

    def children(self, father, mother, least=1):
        born = []
        for _ in range(self.rnd.randint(least, 3)):
            kid = self.person(self.rnd.random() < .5)
            self.parents[kid] = (father, mother)
            self.kids[father].append(kid)
            self.kids[mother].append(kid)
            born.append(kid)
        return born

    def ancestors(self, person):
        found, todo = {person}, [person]
        while todo:
            for parent in self.parents.get(todo.pop(), ()):
                if parent not in found:
                    found.add(parent)
                    todo.append(parent)
        return found

    def marry_in(self, level):
        born = []
        for person in level:
            if self.rnd.random() < .75:
                other = self.person(not self.male[person])
                self.marry(person, other)
                born += self.children(*((person, other) if self.male[person] else (other, person)))
        return born

    def earlier_partner(self, male):
        """Someone with parents, brothers and sisters of their own."""
        father, mother = self.couple()
        self.children(father, mother, 0)
        partner = self.person(male)
        self.parents[partner] = (father, mother)
        self.kids[father].append(partner)
        self.kids[mother].append(partner)
        return partner

    def marry_each_other(self, level):
        men, women, born = [p for p in level if self.male[p]], [p for p in level if not self.male[p]], []
        self.rnd.shuffle(men)
        self.rnd.shuffle(women)
        for man in men:
            woman = next((w for w in women if not self.ancestors(w) & self.ancestors(man)), None)
            if woman is None:
                continue
            women.remove(woman)
            blended = self.kind == "blended"
            if blended and self.rnd.random() < .5:
                born += self.children(man, self.earlier_partner(False))
            if blended and self.rnd.random() < .3:
                born += self.children(self.earlier_partner(True), woman)
            if not (blended and self.rnd.random() < .2):       # otherwise they stay unmarried
                self.marry(man, woman)
            born += self.children(man, woman, 0 if blended else 1)
        return born

    def relations(self, by_marriage=True):
        """{person: {word: people}}. by_marriage: the partner of an aunt or uncle is one too."""
        everyone = range(len(self.male))
        parents = {p: set(self.parents.get(p, ())) for p in everyone}
        kids = {p: set(self.kids[p]) for p in everyone}
        spouse = {p: {self.spouse[p]} if p in self.spouse else set() for p in everyone}

        def of(people, relation):
            return {q for p in people for q in relation[p]}
        siblings = {p: of(parents[p], kids) - {p} for p in everyone}
        out = {}
        for p in everyone:
            aunts, nephews = of(parents[p], siblings), of(siblings[p], kids)
            if by_marriage:
                aunts |= of(aunts, spouse)
                nephews |= of(of(spouse[p], siblings), kids)
            who = {"parent": parents[p], "child": kids[p], "sibling": siblings[p], "spouse": spouse[p],
                   "grandparent": of(parents[p], parents), "grandchild": of(kids[p], kids),
                   "parent-in-law": of(spouse[p], parents), "child-in-law": of(kids[p], spouse),
                   "aunt or uncle": aunts - parents[p], "nephew or niece": nephews - kids[p]}
            mine = defaultdict(set)
            for kind, people in who.items():
                for q in people - {p}:
                    mine[WORDS[kind][0 if self.male[q] else 1]].add(q)
            out[p] = dict(mine)
        return out


def cases(relations):
    """Every (a, first, b, second, c) with three different people."""
    for a, mine in relations.items():
        for first, people in mine.items():
            for b in people:
                for second, others in relations[b].items():
                    for c in others:
                        if c != a:
                            yield a, first, b, second, c


def words_for(relations, a, c):
    return {word for word, people in relations[a].items() if c in people}


def count(kind, by_marriage, families, seed):
    """{(first, second): (cases, {result: cases in which it is true})}"""
    total, true = Counter(), defaultdict(Counter)
    for n in range(families):
        relations = Family(f"{seed}/{n}", kind).relations(by_marriage)
        known = {}
        for a, first, _, second, c in cases(relations):
            total[first, second] += 1
            if (a, c) not in known:
                known[a, c] = words_for(relations, a, c)
            true[first, second].update(known[a, c])
    return {pair: (total[pair], dict(true[pair])) for pair in total}


def always(counted):
    """The rules without a single exception."""
    return {(*pair, result) for pair, (total, true) in counted.items() for result, n in true.items() if n == total}
