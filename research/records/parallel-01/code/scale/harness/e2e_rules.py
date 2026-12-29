"""SUPPLEMENTARY (step 1b), designed after step 1 was seen. The rules that the 24 stories need, and what arm A expects from them.
python -B e2e_rules.py OUT.json      Reads the opened development panel with its earlier reading by the same checkpoint, and the public rule table of the generator.
It opens no answer. A rule is needed when a chain of at most four read links between the two people of the question looks it up and the table has it."""
import json, sys
from pathlib import Path
from replay_a import View
LANE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANE.parent / "lib"))
from base import K, RULES  # noqa: E402
from e2e_reader import allowed, choose, sha  # noqa: E402


def view(links, table):
    """Arm A's own search over these links and rules, all supported."""
    row = lambda key, kind, p: ("x/" + key, dict(key=json.dumps(["o", "x", "s", key, 1]), store="x", kind=kind, payload=p), "supported")
    live = [row(f"link{i}", "observation", dict(head=a, relation=w, tail=b, source="s", contested=False)) for i, (a, b, w) in enumerate(links)]
    live += [row("/".join(k), "lesson", dict(compose=list(k), result=r, depends_on=[])) for k, r in table.items()]
    return View(live, set(), set(), set())


everything = {(a, b): r for a in K.WORDS for b in K.WORDS if (r := K.compose(a, b, RULES))}
panel = allowed(LANE.parent / "seed/dev").parent
read = {r["id"]: r["edges"] for r in map(json.loads, open(panel / "panel-21101.jsonl", encoding="utf-8"))}
items, need, used = choose(json.loads((panel / "items.json").read_text(encoding="utf-8")), 24), set(), {}
views = []
for i in items:
    q = [i["people"].index(x) for x in i["question"]]
    v = view(read[i["id"]], everything)
    # Pairs of the table that some derivation of some part of a chain uses.
    words, stack = set(), [((), (q[0],))]
    while stack:
        path, seen = stack.pop()
        if seen[-1] == q[1]:
            cell = {(n, n + 1): {w} for n, w in enumerate(path)}
            for size in range(2, len(path) + 1):
                for a in range(len(path) - size + 1):
                    cell[a, a + size] = set()
                    for c in range(a + 1, a + size):
                        for x in cell[a, c]:
                            for y in cell[c, a + size]:
                                if (x, y) in everything:
                                    words.add((x, y))
                                    cell[a, a + size].add(everything[x, y])
        elif len(path) < 4:
            stack += [(path + (w,), seen + (t,)) for w, t, _, _ in v.out.get(seen[-1], ()) if t not in seen]
    need |= words
    views.append((read[i["id"]], q))
table = {k: everything[k] for k in sorted(need)}
before = [view(e, table).ask(*q)[0] for e, q in views]
after = {k: [view(e, {x: r for x, r in table.items() if x != k}).ask(*q)[0] for e, q in views] for k in table}
answered = lambda rs: [r["status"] == "answered" for r in rs]
lost = {k: sum(b and not a for b, a in zip(answered(before), answered(after[k]))) for k in table}
gone = max(sorted(lost), key=lambda k: lost[k])
expect = lambda rs: [[r["status"], r["relation"]] for r in rs]
out = dict(label="SUPPLEMENTARY, designed after step 1 was seen", items_sha256=sha([[i[k] for k in ("id", "text", "genders", "question")] for i in items]), type_rules_in_the_public_table=len(RULES), rules=[[*k, r] for k, r in table.items()],
           expected=expect(before), expected_answered=sum(answered(before)), withdrawn=list(gone), expected_after=expect(after[gone]), expected_lost=lost[gone], expected_kept=sum(answered(after[gone])))
Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
print({k: v for k, v in out.items() if k not in ("rules", "expected", "expected_after")}, len(table))
