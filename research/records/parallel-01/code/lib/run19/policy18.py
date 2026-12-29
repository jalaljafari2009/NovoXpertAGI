"""What each lesson arm serves, as plain rule keys, and the commit rule G. Standard library only."""
from core17 import Obs, allowed, gate, key, maximal

ARMS = ("N", "U", "B", "D", "T", "V", "H", "R", "C", "Cv", "E", "E+", "G", "K", "R safe", "V safe")


def spare_only(arm, candidate):
    """E and E+, as in 01.7: if the live observations rule out one slot by itself, take away that slot only. Nothing checks the slot that stays."""
    if arm["status"] != "DISPUTED" or "EXCLUDED" not in arm["flags"].values():
        return arm["served"]
    return {**{j: v for j, v in arm["lesson"].items() if arm["flags"][j] != "EXCLUDED"}, **candidate}


def commit(W, obs, flags, held):
    """G. A value is committed only if every maximal consistent set of the live observations gates it; in each set two origins support it whose own story is not in doubt (held)
    and whose cheapest proofs use no excluded slot; no live observation excludes it; and all committed values hold together in one surviving world.
    Returns the committed values and, for every value that some set gates, why it was refused."""
    terms = lambda s: [(o.donor, o.value) for o in s if o.mode in ("TERM", "YES")]
    sets = [gate(W, terms(s)) for s in maximal(sorted(obs, key=lambda o: (o.role, o.donor.root)), lambda s: allowed(W, s))]
    out = [int(j) for j, f in flags.items() if f == "EXCLUDED"]
    root = {o.donor.root: o.donor for o in obs}
    good, why = {}, {}
    for j, v in sorted({(j, v) for r, _, _ in sets for j, v in r.items()}):
        if not all(r.get(j) == v for r, _, _ in sets):
            why[j] = "not in every consistent set"
        elif any(sum(d not in held and not any(set(root[d].slots[i]) & set(out) for i in alive) for d in s[j]) < 2 for _, s, alive in sets):
            why[j] = "fewer than two origins left without a doubtful story or an excluded slot"
        elif not any(W[i][j] == v for i in allowed(W, obs)):
            why[j] = "excluded by the live observations"
        else:
            good[j] = v
    if good and not any(all(W[i][j] == v for j, v in good.items()) for i in allowed(W, obs)):
        why.update({j: "not together in one surviving world" for j in good})
        good = {}
    return good, why


def observations(desk, snap, arm):
    return [Obs(desk.standard[u], "TERM", a, "receipt") for u, a in snap["receipts"]] + [Obs(desk.find(u), m, v, "challenge") for u, m, v in arm["challenges"]]


def policies(desk, snap, got, held=frozenset()):
    """{arm: rule key}; safe views are lists of keys. got is the result of core17.play; held names the origins whose own story is in doubt."""
    v = {a: x["view"] for a, x in got.items()}
    out = {a: key(v[a]["served"]) for a in ("D", "T", "V", "H", "R", "C", "Cv")}
    out.update({"N": "", "U": key(v["U"]["lesson"]), "K": key(v["U"]["lesson"]), "B": "" if got["B"].get("removed") else key(v["U"]["lesson"]), "E": key(spare_only(v["T"], {})), "E+": key(spare_only(v["R"], v["R"]["candidate"]))})
    good, why = commit(desk.W, observations(desk, snap, got["R"]), v["R"]["flags"], held)
    out["G"] = key(good)
    for a in "RV":
        out[a + " safe"] = sorted({key(b) for b in v[a]["branches"]}) or [""]
    return out, {str(j): w for j, w in why.items()}
