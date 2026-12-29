"""Before any reply: lessons for every world of the menu, and the probes that would check each. python -B lock_v110.py dev2|main
Uses read links, the register and the menus only; opens nothing below sealed. For each of the nine worlds up to six receipt sets are locked (lessons_v110.lessons_of), KINTYPE the lock does not say which world is the true one.
Probes: pair19.choose_pair on the standard questions of all unspent families; four: two more families by pair19.first."""
from lane110 import *
import heavy, forecasts
from lessons_v110 import lessons_of
from pair19 import choose_pair, first, probes_for
from tree19 import donor


def probe(p):
    return (p[0], p[1], list(p[2]), [sorted(s) for s in p[3]])


def plan(name, D, bank, world, uids):
    """One lesson and its locked checks."""
    W = tuple(map(tuple, D["worlds"]))
    receipts = sorted([u, D["standard"][u][2][world]] for u in uids)
    rules, support, alive = gate(W, [(donor(D["standard"][u]), a) for u, a in receipts])
    if rules != dict(enumerate(W[world])):
        raise SystemExit("A locked lesson is not the one of its world")
    spent = {D["standard"][u][1] for u in uids}
    bank = sorted(u for u in bank if u not in uids)
    std = [probe(D["standard"][u]) for u in bank]
    pick, lawful = list(choose_pair(W, rules, std, spent)), probes_for(W, rules, std, spent)
    four, gone = list(pick), set(spent) | {D["standard"][u][1] for u in pick}
    while 2 <= len(four) < 4 and (u := first(W, rules, std, gone)):
        four.append(u)
        gone.add(D["standard"][u][1])
    families = [D["standard"][u][1] for u in four]
    if len(spent) != len(uids) or set(families) & spent or len(set(families)) != len(families):
        raise SystemExit("A probe shares a family with the lesson or with another probe")
    return dict(id=tie("snapshot", name, sorted(map(tuple, receipts)))[:12], world=world, receipts=receipts, rules={str(j): v for j, v in rules.items()}, support={str(j): sorted(v) for j, v in support.items()}, alive=sorted(alive), bank=bank, four=four,
                checks=dict(standard=dict(lawful=len(lawful), probes=pick, expected=[lawful[u][1] for u in pick], rivals=[sorted(lawful[u][2]) for u in pick], targets=[sorted(j for j, h in lawful[u][3].items() if h) for u in pick])))


def episode(ep, stories, reg):
    D = forecasts.desk(ep, stories, reg, ep["order"])
    W, F, out, order, looked = tuple(map(tuple, D["worlds"])), {u: donor(p) for u, p in D["standard"].items()}, {}, {}, {}
    for w in range(len(W)):
        sets, looked[w] = lessons_of(W, w, F, ep["episode"], SETS)
        order[w] = []
        for uids in sets:
            s = plan(ep["episode"], D, ep["order"], w, uids)
            out[s["id"]] = s
            order[w].append(s["id"])
    return dict(episode=ep["episode"], kind=kind_of(ep["episode"]), twin=ep["twin"], pair=ep["pair"], domains=ep["domains"], order=ep["order"], seen=D, by_world=order, sets_looked_at=looked, lessons=out)


def main(split):
    s = begin(split)
    folder, out, began = s["folder"], {}, time.time()
    target, part = folder / f"locked-{ROUTE}.json", folder / f"locking-{ROUTE}.jsonl"
    if target.exists():
        print("locked already")
        return
    stories, reg = view_of(folder, ROUTE), load(folder / "registry.json")
    if part.exists():
        out = {r["episode"]: r for r in [json.loads(l) for l in open(part, encoding="utf-8") if l.endswith("\n")]}
        write_rows(part, out.values())
    with heavy.slot("v110: lock " + split), open(part, "a", encoding="utf-8", newline="\n") as h:
        for ep in load(folder / "episodes.json"):
            if ep["episode"] in out:
                continue
            out[ep["episode"]] = x = json.loads(json.dumps(episode(ep, stories, reg)))
            h.write(json.dumps(x) + "\n")
            h.flush()
            print(ep["episode"], x["kind"], "worlds with a lesson", sum(bool(v) for v in x["by_world"].values()), "lessons", len(x["lessons"]), "with two probes", sum(len(z["checks"]["standard"]["probes"]) == 2 for z in x["lessons"].values()), round(time.time() - began, 1), "s", flush=True)
    print("locked", len(out), seal(target, out)[:12])
    part.unlink()


if __name__ == "__main__":
    main(sys.argv[1])
