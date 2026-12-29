"""Question policies of Brain 01.9 as complete decision trees, and what every arm serves after given replies. Standard library only. No label, no file, no reader.
A tree holds the first question, the second for every possible first reply and the third for every pair of replies, KINTYPE that all choices are fixed before a reply is opened.
Policy functions of the kit (pair19.py) are imported unchanged."""
from collections import namedtuple
from fractions import Fraction
from hashlib import sha256
from core17 import Donor, Obs, digest, gate, key, surviving, tie, view
from pair19 import evidence, first, probes_for, propose, target_followup
from policy18 import commit, spare_only

UNKNOWN, OTHER = "?", "*"                          # branch names: no reply; a definite term that no world of the menu predicts
Case = namedtuple("Case", "episode snapshot W lesson receipts standard expanded doubt")
# receipts: [(probe, term)]; standard, expanded: probes (uid, family, forecasts, proof slots); expanded contains standard
# doubt: {uid: worlds in which the read graph and its reciprocal part answer differently}


def make_case(episode, snapshot, W, rules, receipts, standard, expanded, doubt=None):
    f = lambda p: (p[0], p[1], list(p[2]), [sorted(s) for s in p[3]])
    return Case(episode, snapshot, [tuple(w) for w in W], {int(j): v for j, v in rules.items()}, [(f(p), t) for p, t in receipts], [f(p) for p in standard], [f(p) for p in expanded], {u: set(v) for u, v in (doubt or {}).items()})


def spent(case):
    return {p[1] for p, _ in case.receipts}


def donor(p):
    return Donor(p[0], p[1], tuple(p[2]), tuple(frozenset(s) for s in p[3]))


def branches(p):
    return [UNKNOWN, OTHER, *sorted({a for a in p[2] if a is not None})]


def term(z):
    return None if z == UNKNOWN else z


def branch(p, t):
    return UNKNOWN if t is None else t if t in p[2] else OTHER


def recovery(case, p, z, probes):
    """Second question after a contradiction, the 01.8 rule: expected number of lesson slots that earn two fresh origins, over the worlds left by the first reply. Whole pool, best first."""
    if z not in p[2]:
        return []
    d, out = donor(p), []
    A = surviving(tuple(case.W), d, "TERM", z)
    kept = {}
    for q in probes:
        if q[1] in spent(case) or q[1] == p[1]:
            continue
        n, dq = 0, donor(q)
        for i in A:
            y = q[2][i]
            if y is not None:
                if (q[0], y) not in kept:
                    kept[q[0], y] = len(set(gate(tuple(case.W), [(d, z), (dq, y)])[0]) & set(case.lesson))
                n += kept[q[0], y]
        if n:
            out.append((-Fraction(n, len(A)), sha256(("NX017-v1|" + q[0]).encode()).hexdigest(), q[0]))
    return [u for _, _, u in sorted(out)]


def cover_rest(case, p, untested, probes):
    """Second question after an agreement or no reply: a lawful question of another family that exposes most untested lesson slots, then separated worlds, then the fixed digest."""
    lawful, out = probes_for(case.W, case.lesson, probes, spent(case) | {p[1]}), []
    for u, (_, _, sep, single) in lawful.items():
        n = sum(bool(single[j]) for j in untested)
        if n:
            out.append((-n, -len(sep), sha256(("B016-v1|" + u).encode()).digest(), u))
    return [r[-1] for r in sorted(out)]


def uniform_key(case, obs, u):
    return tie("uniform19", case.episode, case.snapshot, [[p[0], branch(p, t)] for p, t in obs], u)


def third(case, obs):
    """The targeted follow-up of the kit, the prelocked uniform draw from the same eligible list, and ours: the same rule on stories that are not in doubt in any world still alive.
    Without a question the reason is named."""
    pick, eligible, unused = target_followup(case.W, case.lesson, case.expanded, spent(case), obs)
    live, fixed, _, two = evidence(case.W, obs)
    if pick is None:
        if not live:
            why = "conflict"
        elif any(all(case.W[h][j] == v for j, v in case.lesson.items()) for h in live):
            why = "lesson not contradicted"
        elif not any(fixed.get(j) == v and j not in two for j, v in case.lesson.items()):
            why = "no forced value without two families"
        else:
            why = "no unspent family" if not unused else "no question can earn support"
        return dict(target=None, why=why)
    calm = [u for u in eligible if not case.doubt.get(u, set()) & set(live)]                          # target_followup lists the eligible questions best first
    return dict(target=pick, uniform=min(eligible, key=lambda u: uniform_key(case, obs, u)), calm=calm[0] if calm else pick, eligible=eligible, unused=sorted(unused))


def node(index, case, uid, rows):
    p = index[uid]
    return dict(ask=uid, family=p[1], expected=rows[uid][1], separates=len(rows[uid][2]), exposes=sorted(j for j, s in rows[uid][3].items() if s), next={})


def cover(case, old_recovery=False):
    """COVER: expanded menu, slot coverage first; contradiction -> recovery; otherwise a slot that is still untested; then the conditional third question.
    old_recovery: sensitivity only, the recovery question from the standard bank first as in 01.8; it leaves more for a third question."""
    index = {p[0]: p for p in case.expanded}
    rows = probes_for(case.W, case.lesson, case.expanded, spent(case))
    a = first(case.W, case.lesson, case.expanded, spent(case))
    if a is None:
        return None
    top = node(index, case, a, rows)
    p = index[a]
    for z in branches(p):
        against = z != UNKNOWN and z != top["expected"]
        if against:
            pool = old_recovery and recovery(case, p, z, case.standard) or recovery(case, p, z, case.expanded)
        else:
            pool = cover_rest(case, p, [j for j in case.lesson if z == UNKNOWN or j not in top["exposes"]], case.expanded)
        one = [(p, term(z))]
        step = dict(why="recovery" if against else "untested slot", ask=pool[0] if pool else None, pool=len(pool), next={})
        if pool:
            q = index[pool[0]]
            step["expected"] = None if against else rows[q[0]][1]
            for y in branches(q):
                step["next"][y] = third(case, one + [(q, term(y))])
        else:
            step["third"] = third(case, one)
        top["next"][z] = step
    return top


def historical(case):
    """The question flow of 01.8 for R and E+: world count, standard bank, other endpoints only when the standard bank has nothing lawful; a second question only after a contradiction."""
    index = {p[0]: p for p in case.expanded}
    a, menu = first(case.W, case.lesson, case.standard, spent(case), False), case.standard
    if a is None:
        a, menu = first(case.W, case.lesson, case.expanded, spent(case), False), case.expanded
    if a is None:
        return None
    top, p = node(index, case, a, probes_for(case.W, case.lesson, menu, spent(case))), index[a]
    top["fallback"] = menu is case.expanded
    for z in branches(p):
        step = dict(why="agreement", ask=None, pool=0, next={})
        if z not in (UNKNOWN, top["expected"]):
            pool = recovery(case, p, z, case.standard)
            back = not pool
            pool = pool or recovery(case, p, z, case.expanded)
            step = dict(why="recovery", ask=pool[0] if pool else None, pool=len(pool), fallback=back, next={})
        top["next"][z] = step
    return top


def firsts(case):
    """The 2 by 2 of the first question, with every lawful option KINTYPE that a miss can be explained later."""
    out = {}
    for name, menu in (("standard", case.standard), ("expanded", case.expanded)):
        rows = probes_for(case.W, case.lesson, menu, spent(case))
        out[name] = dict(options=[dict(uid=u, family=r[0][1], expected=r[1], separates=len(r[2]), exposes=sorted(j for j, s in r[3].items() if s)) for u, r in sorted(rows.items())],
                         count=first(case.W, case.lesson, menu, spent(case), False), slots=first(case.W, case.lesson, menu, spent(case), True))
    return out


# What the arms serve ------------------------------------------------------------
def obs_of(case, asked):
    return [Obs(donor(p), "TERM", t, "receipt") for p, t in case.receipts] + [Obs(donor(p), "UNKNOWN" if t is None else "TERM", t, "challenge") for p, t in asked]


def serve(case, asked, held=frozenset()):
    """Rules of every retention arm on one transcript. asked: [(probe, term or None)]."""
    W, lesson = tuple(case.W), case.lesson
    obs = obs_of(case, asked)
    v, plain = view(W, obs), view(W, obs, False)
    arm = dict(status=v["status"], flags=v["flags"], lesson=v["lesson"], served=v["served"])
    out = {"N": {}, "U": lesson, "V": plain["served"], "R": v["served"], "E+": spare_only(arm, v["candidate"])}
    for name, mode in (("W", "forced"), ("W1", "one"), ("W2", "fresh2")):
        status, rules = propose(case.W, lesson, asked, "relearn" if mode == "fresh2" else mode)
        out[name] = rules
    out["G"] = commit(W, obs, v["flags"], held)[0]
    out["D"] = {} if v["status"] in ("DISPUTED", "CONFLICT") else lesson
    live, fixed, roots, _ = evidence(case.W, asked) if asked else (list(range(len(W))), {}, {}, {})
    note = dict(status=v["status"], flags=v["flags"], branches=[key(b) for b in v["branches"]], candidate=v["candidate"], fresh_families={j: len(roots.get(j, ())) for j in lesson}, forced=[j for j in lesson if fixed.get(j) == lesson[j]])
    return {a: key(r) for a, r in out.items()}, note


def follow(case, asked):
    """Rules after a third question: the two-origin gate on all live fresh observations, every slot, as in the 01.8 view. A conflict or an unsupported value leaves the slot open."""
    return key(evidence(case.W, asked)[3])


def same_gate(case, asked):
    """The kit's evidence() against the archived positive_gate on the same observations."""
    live, fixed, roots, two = evidence(case.W, asked)
    rules, support, alive = gate(tuple(case.W), [(donor(p), t) for p, t in asked if t is not None])
    known = any(t is not None for _, t in asked)
    return not known and rules == {} == two or sorted(alive) == live and rules == two and all(set(support[j]) == set(roots[j]) for j in fixed if alive)


def paths(case, tree):
    """Every reachable list of observations of a tree, third questions of all three choosers included."""
    index = {p[0]: p for p in case.expanded}
    for z, step in (tree or dict(next={}))["next"].items():
        one = [(index[tree["ask"]], term(z))]
        yield one
        for y, last in step["next"].items():
            two = one + [(index[step["ask"]], term(y))]
            yield two
            for u in (last or {}).get("eligible", ()):
                for x in branches(index[u]):
                    yield two + [(index[u], term(x))]
