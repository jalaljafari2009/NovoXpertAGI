"""The decision on durable writes, as code. Standard library and the kit's receipt type. A lesson from two families of one checker is a scoped provisional candidate and nothing more."""
from itertools import combinations


def disjoint(a, b):
    """Two receipts of different families and mechanisms with declared, disjoint ancestry. Unknown ancestry never counts as disjoint."""
    return bool(a.pred.root and b.pred.root and a.pred.root != b.pred.root and a.mechanism and b.mechanism and a.mechanism != b.mechanism and a.dependencies and b.dependencies and not a.dependencies & b.dependencies)


def provisional_ok(receipts):
    return len({r.pred.root for r in receipts if r.reply is not None}) >= 2


def durable_ok(receipts, conflict=True, replayed=False, replaces=False, authority=False, application_test=False):
    """First installation or repair: two mechanisms, two families, disjoint ancestry, no open conflict, a complete withdrawal replay. A replacement also needs explicit authority and an application test.
    The defaults refuse: what is not shown is not assumed."""
    live = [r for r in receipts if r.reply is not None]
    return bool(any(disjoint(a, b) for a, b in combinations(live, 2)) and not conflict and replayed and (not replaces or authority and application_test))


def after_withdrawal(receipts, root):
    """An authentic withdrawal disables its own source at once; it needs no second vote."""
    return [r for r in receipts if r.pred.root != root]
