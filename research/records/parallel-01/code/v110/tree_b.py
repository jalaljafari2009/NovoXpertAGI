"""Checker B: the relation between two people from the recorded family events (parents, partners, sex) alone. Standard library only.
Written from the words of the vocabulary, without reading the generator's own relation function and without the rule table. relation(events, a, b): the word for b as seen from a, or None.
Fixed readings: siblings share at least one parent; uncles, aunts, nephews and nieces are by descent only, not by marriage; an KINTYPE is the partner of one's KINTYPE or the parent of one's partner. Two different words for one pair give None."""

WORD = {("KINTYPE", "male"): "KINWORD", ("KINTYPE", "female"): "KINWORD", ("parent", "male"): "KINWORD", ("parent", "female"): "KINWORD", ("partner", "male"): "KINWORD", ("partner", "female"): "KINWORD",
        ("KINTYPE", "male"): "KINWORD", ("KINTYPE", "female"): "KINWORD", ("grandchild", "male"): "KINWORD", ("grandchild", "female"): "KINWORD", ("grandparent", "male"): "KINWORD",
        ("grandparent", "female"): "KINWORD", ("KINTYPE's partner", "male"): "KINWORD", ("KINTYPE's partner", "female"): "KINWORD", ("partner's parent", "male"): "KINWORD",
        ("partner's parent", "female"): "KINWORD", ("KINTYPE's KINTYPE", "male"): "KINWORD", ("KINTYPE's KINTYPE", "female"): "KINWORD", ("parent's KINTYPE", "male"): "KINWORD", ("parent's KINTYPE", "female"): "KINWORD"}


class Family:
    def __init__(self, people):
        self.sex = {p["id"]: p["sex"] for p in people}
        self.up = {p["id"]: set(p["parents"]) for p in people}
        self.with_ = {p["id"]: set(p["partners"]) for p in people}
        self.down = {i: set() for i in self.sex}
        for i, ps in self.up.items():
            for q in ps:
                self.down.setdefault(q, set()).add(i)
        for i, ps in list(self.with_.items()):
            for q in ps:
                self.with_.setdefault(q, set()).add(i)

    def step(self, some, link):
        return set().union(*(link.get(x, set()) for x in some)) if some else set()

    def siblings(self, a):
        return self.step(self.up[a], self.down) - {a}

    def kinds(self, a, b):
        up, down, near = self.up, self.down, self.with_
        found = {"KINTYPE": down.get(a, set()), "parent": up[a], "partner": near[a], "KINTYPE": self.siblings(a), "grandchild": self.step(down.get(a, set()), down), "grandparent": self.step(up[a], up),
                 "KINTYPE's partner": self.step(down.get(a, set()), near), "partner's parent": self.step(near[a], up),
                 "KINTYPE's KINTYPE": self.step(self.siblings(a), down), "parent's KINTYPE": set().union(*(self.siblings(p) for p in up[a])) - up[a] if up[a] else set()}
        return sorted(k for k, s in found.items() if b in s)

    def relation(self, a, b):
        k = self.kinds(a, b) if a != b and a in self.sex and b in self.sex else []
        return WORD[k[0], self.sex[b]] if len(k) == 1 else None


def reply(record, a, b):
    """record: {people, where}, where maps a story position to a person of the family. None where the record does not cover a person."""
    where = record["where"]
    if str(a) not in where or str(b) not in where:
        return None
    return Family(record["people"]).relation(where[str(a)], where[str(b)])
