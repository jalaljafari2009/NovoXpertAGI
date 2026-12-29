"""Evaluator: replies to the locked questions only. python -B reply_seed.py SPLIT ROUTE"""
from lane import *


class Desk:
    """Refuses every question that the lock does not hold for that episode and arm."""

    def __init__(self, lock, oracle):
        if digest(lock["episodes"]) != lock.get("digest"):
            raise SystemExit("There is no valid lock")
        self.lock, self.oracle = lock["episodes"], oracle

    def ask(self, episode, arm, uid):
        x = self.lock[episode]
        if arm == "all24":
            lawful = set(x["order"])
        else:
            p = x["plans"][arm]
            lawful = {p["a"], p["b"]} if "a" in p else {p["first"], p["otherwise"], *p["second"].values()} - {None}
        if uid not in lawful:
            raise PermissionError("not a locked question")
        return self.oracle.raw_reply(uid)

    def run(self, episode, arm):
        """[(uid, reply)] in the order asked."""
        x = self.lock[episode]
        if arm == "all24":
            return [(u, self.ask(episode, arm, u)) for u in x["order"]]
        p = x["plans"][arm]
        if "a" in p:
            return [(u, self.ask(episode, arm, u)) for u in (p["a"], p["b"])]
        t = self.ask(episode, arm, p["first"])
        u = p["second"].get(t, p["otherwise"])
        return [(p["first"], t)] + ([(u, self.ask(episode, arm, u))] if u else [])


if __name__ == "__main__":
    from oracle import Oracle
    split, route = sys.argv[1:]
    s = begin(split)
    if not (r := s["folder"] / f"recheck-{route}.json").exists() or load(r)["different"]:
        raise SystemExit("The recheck of the lock has not passed")
    d, out = Desk(load(s["folder"] / f"locked-{route}.json"), Oracle(s["sealed"], s["folder"])), []
    for e in sorted(d.lock):
        for arm in ARMS[1:]:
            out += [dict(episode=e, arm=arm, step=i, uid=u, reply=t) for i, (u, t) in enumerate(d.run(e, arm))]
    write_rows(s["folder"] / f"receipts-{route}.jsonl", out)
    print(split, route, "receipts", len(out), "unknown", sum(r["reply"] is None for r in out))
