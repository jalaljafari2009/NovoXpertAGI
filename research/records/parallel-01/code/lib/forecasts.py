"""What a chooser may see: forecasts of the listed donors from read links only. No label."""
from base import *
from policy import Prediction


def desk(ep, stories, registry, uids, other=False, fixed=None, route="21101-B"):
    """ep: pair, domains. Gives dict(worlds, standard={uid: [uid, root, terms, traces]}); with other=True also up to 24 other endpoints per donor (`other`, `where`)."""
    W, pair = tuple(product(*ep["domains"])), tuple(ep["pair"])
    plain = lambda d: [d.uid, d.root, list(d.ans), [sorted(s) for s in d.slots]]
    out = dict(worlds=[list(w) for w in W], standard={})
    if other:
        from lock19 import other_questions
        out.update(other={}, where={}, searched={})
    for u in uids:
        e, q, sex = story = stories(u)
        out["standard"][u] = plain(forecast(u, registry[u], e, q, pair, W))
        if other:
            got, out["searched"][u] = other_questions(u, story, route, fixed)
            for v, ab, direct in got:
                out["other"][v] = [v, registry[u], [None] * len(W), [[] for _ in W]] if direct else plain(forecast(v, registry[u], e, ab, pair, W))
                out["where"][v] = [u, *ab]
    return out


def to_policy(row):
    """A forecast row as the kit's Prediction."""
    return Prediction(row[0], row[1], tuple(row[2]), tuple(map(frozenset, row[3])))
