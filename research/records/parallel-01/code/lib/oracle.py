"""Evaluator only: replies to locked questions from sealed answers. One generator and one rule table stand behind every reply."""
from base import *
from score19 import raw, strict


class Oracle:
    def __init__(self, sealed, folder):
        self.answers, self.items = load(Path(sealed) / "answers.json"), {i["id"]: i for i in load(Path(folder) / "items.json")}

    def place(self, uid):
        i = self.items[uid]
        return tuple(i["people"].index(x) for x in i["question"])

    def entry(self, uid, query=None):
        a, b = query or self.place(uid)
        return self.answers[uid][f"{a},{b}"]

    def raw_reply(self, uid, query=None):
        """Acquisition: the family tree for people of the chain, the table on true links for others."""
        return raw(self.entry(uid, query))

    def strict_reply(self, uid, query=None):
        """A check: definite composition that the family tree does not deny."""
        return strict(self.entry(uid, query))
