# SPDX-License-Identifier: MIT
"""Do two checkers make the same mistakes? Run both on the same families and report.

  python -B compare.py run --one "NAME=command" --two "NAME=command" --out FOLDER [--decisions FILE] [--note TEXT]
  python -B compare.py show blended-003          the family file behind an example

A command gets the path of one family file as its last argument. ``{python}`` stands for this
Python and ``{here}`` for this folder. Nothing is judged here, see README.md for decisions.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random
import shlex
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases import KINDS, all_cases  # noqa: E402
from run import ANSWERS, NOTHING, WORDS, run  # noqa: E402

SILENT = (NOTHING, "unknown")
RESULTS = ("same answer", "different answers", "only one answers", "neither answers")


def command_of(text):
    name, _, command = text.partition("=")
    if not name or not command.strip():
        raise ValueError("Give each checker as NAME=command")
    return name, [part.format(python=sys.executable, here=HERE.as_posix()) for part in shlex.split(command)]


def outcome(one, two):
    silent = (one in SILENT) + (two in SILENT)
    return RESULTS[3] if silent == 2 else RESULTS[2] if silent else RESULTS[one != two]


def rows_of(cases, one, two):
    rows = []
    for case in cases:
        for n, (question, link) in enumerate(zip(case["family"]["questions"], case["links"])):
            a, b = one[case["id"]][n], two[case["id"]][n]
            rows.append({"id": f"{case['id']}/{'-'.join(question)}", "families": case["kind"], "people": len(case["family"]["people"]),
                         "link": link, "one": a, "two": b, "outcome": outcome(a, b)})
    return rows


def same(row):
    """Both gave one answer. ``unknown`` is an answer here: it can be wrong too."""
    return row["one"] == row["two"] != NOTHING


def differ(row):
    return row["one"] != row["two"] and NOTHING not in (row["one"], row["two"])


def name_of(text):
    """The name of a case. It does not tell whether the checkers agreed."""
    return "case-" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]


def disagreements(rows):
    """[(name, rows)]: the same two answers, the same link, and facts complete or not."""
    groups = {}
    for row in rows:
        if row["one"] != row["two"]:
            gaps = row["families"] == "unknown_facts"
            groups.setdefault(name_of(json.dumps([row["one"], row["two"], row["link"], gaps])), []).append(row)
    return {name: sorted(mine, key=lambda r: (r["people"], r["id"])) for name, mine in groups.items()}


def sample(rows, plan):
    """{name: row}: a plain random sample of the agreements. Only so does the upper limit hold for all of them."""
    agreed = [r for r in rows if same(r)]
    rnd = random.Random(plan["seed"] + "/agreements")
    return {name_of(r["id"]): r for r in rnd.sample(agreed, min(len(agreed), plan["agreements_to_check"]))}


def sheet(rows, plan):
    """What a person gets: the questions in mixed order, without any answer of a checker."""
    ask = {**{name: mine[0] for name, mine in disagreements(rows).items() if differ(mine[0])}, **sample(rows, plan)}
    return [{"about": name, "family": ask[name]["id"].split("/")[0], "question": ask[name]["id"].split("/")[1].split("-"),
             "link": ask[name]["link"], "right": [], "by": "", "reason": ""} for name in sorted(ask)]


def read_decisions(paths):
    """{case: [decision]}. One decision per person and case, each with a name, a reason and the right answers."""
    out = {}
    for path in paths:
        for d in json.loads(Path(path).read_text(encoding="utf-8")):
            if d.get("right") == [] and not d.get("by"):
                continue                                    # A line of the sheet that is still empty.
            if not all(isinstance(d.get(k), str) and d[k].strip() for k in ("about", "by", "reason")):
                raise ValueError("A decision needs about, by and reason")
            if type(d.get("right")) is not list or not d["right"] or set(d["right"]) - ANSWERS:
                raise ValueError("Give at least one right answer from the list of words: " + d["about"])
            if d["by"].strip().casefold() in {e["by"].strip().casefold() for e in out.get(d["about"], ())}:
                raise ValueError(f"Two decisions by {d['by']} about {d['about']}")
            out.setdefault(d["about"], []).append(d)
    for about, given in out.items():
        if sum(bool(d.get("settles")) for d in given) > 1 or sum(not d.get("settles") for d in given) > 2:
            raise ValueError("Two people decide, and one more may settle: " + about)
    return out


def verdict(row, given):
    """Who is wrong: one, two, both or nobody. ``open`` with less than two people, ``disputed`` if they differ."""
    def wrong(d):
        a, b = row["one"] not in d["right"], row["two"] not in d["right"]
        return "both" if a and b else "one" if a else "two" if b else "nobody"
    settled = [wrong(d) for d in given if d.get("settles")]
    said = [wrong(d) for d in given if not d.get("settles")]
    if len(said) < 2:
        return "open"
    return said[0] if said[0] == said[1] else settled[0] if settled else "disputed"


def upper_limit(k, n):
    """95 %, one-sided and exact: the largest share that still gives k or fewer in n. About 3/n for k = 0."""
    if k >= n:
        return 1.0
    low, high = k / n, 1.0
    for _ in range(60):
        p = (low + high) / 2
        if sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1)) > .05:
            low = p
        else:
            high = p
    return high


def after_decisions(rows, plan, decisions):
    groups, checked = {n: m for n, m in disagreements(rows).items() if differ(m[0])}, sample(rows, plan)
    if set(decisions) - set(groups) - set(checked):
        raise ValueError("No such case: " + sorted(set(decisions) - set(groups) - set(checked))[0])
    different, agreed = Counter(), Counter()
    for name, mine in groups.items():
        different[verdict(mine[0], decisions.get(name, ()))] += len(mine)
    for name, row in checked.items():
        agreed[verdict(row, decisions.get(name, ()))] += 1
    names = ("one", "two", "both", "nobody", "disputed", "open")
    n, total = len(checked), sum(map(same, rows))
    out = {"people": sorted({d["by"] for given in decisions.values() for d in given}),
           "differences": {v: different[v] for v in names}, "agreements": total, "agreements_checked": n,
           "checked": {v: agreed[v] for v in ("both", "nobody", "disputed", "open")}, "errors": None}
    if not n or any(c[v] for c in (different, agreed) for v in ("open", "disputed")):
        return out
    most = upper_limit(agreed["both"], n)
    alone, seen = different["one"] + different["two"], different["both"]
    together, at_most = seen + agreed["both"] / n * total, seen + most * total
    one, two = different["one"] + together, different["two"] + together
    apart = one * two / (total + sum(different.values()))

    def share(part, rest):
        return round(part / (part + rest), 3) if part + rest else None
    return dict(out, errors={
        "one": round(one, 1), "two": round(two, 1), "together": round(together, 1), "either": round(together + alone, 1),
        "share_together": share(together, alone), "share_if_unrelated": share(apart, one + two - 2 * apart),
        "agreements_wrong_at_most": round(most, 4), "together_at_most": round(at_most, 1),
        "share_together_at_most": share(at_most, alone)})


def report(plan, cases, names, said, ends, decisions, note):
    rows = rows_of(cases, *said)
    kinds = [{"case": name, "outcome": mine[0]["outcome"], "one": mine[0]["one"], "two": mine[0]["two"], "link": mine[0]["link"],
              "facts_missing": mine[0]["families"] == "unknown_facts", "questions": len(mine), "example": mine[0]["id"],
              "wrong": verdict(mine[0], decisions.get(name, ())) if differ(mine[0]) else None,
              "decisions": [{k: d[k] for k in ("by", "right", "reason")} for d in decisions.get(name, ())]}
             for name, mine in disagreements(rows).items()]
    kinds.sort(key=lambda k: (RESULTS.index(k["outcome"]), -k["questions"], k["case"]))
    return {"plan": plan, "note": note, "checkers": {"one": names[0], "two": names[1]},
            "runs": {"one": ends[0], "two": ends[1]}, "questions": len(rows),
            "without_answer": {side: {w: sum(r[side] == w for r in rows) for w in SILENT} for side in ("one", "two")},
            "outcomes": {k: {o: sum(r["families"] == k and r["outcome"] == o for r in rows) for o in RESULTS} for k in KINDS},
            "after_decisions": after_decisions(rows, plan, decisions),
            "answers": [{"one": a, "two": b, "questions": n} for (a, b), n in
                        sorted(Counter((r["one"], r["two"]) for r in rows).items())],
            "kinds_of_disagreement": kinds}


def table(head, rows):
    return ["| " + " | ".join(map(str, head)) + " |", "|" + "---|" * len(head),
            *("| " + " | ".join(str(c).replace("|", "/") for c in row) + " |" for row in rows), ""]


def errors_as_text(after, one, two):
    lines = table(["Different answers", "Questions"], zip(
        (f"{one} wrong", f"{two} wrong", "both wrong", "both can be right", "disputed", "open"), after["differences"].values()))
    lines += table([f"Same answer, {after['agreements_checked']} of {after['agreements']} checked", "Questions"], zip(
        ("both wrong", "right", "disputed", "open"), after["checked"].values()))
    e, n = after["errors"], after["agreements_checked"]
    if e is None:
        return [*lines, "Errors are counted when two people have decided every case and no case is disputed.", ""]
    lines += ["Decided by " + ", ".join(after["people"]) + ".", ""]
    if not after["checked"]["both"]:
        lines += [f"**No shared error was found in {n} checked agreements. That does not mean that there is none:** up to "
                  f"{e['agreements_wrong_at_most']:.1%} of all agreements can still be wrong (95 %).", ""]
    if not e["either"] and not e["together_at_most"]:
        return lines

    def part(value):
        return "none" if value is None else f"{value:.1%}"
    return lines + table(["Errors", "Questions", "Share of all questions with an error"], [
        [one, e["one"], ""], [two, e["two"], ""], ["At least one of them", e["either"], ""],
        ["**Both together**, estimated", e["together"], part(e["share_together"])],
        ["Both together, at most (95 %)", e["together_at_most"], part(e["share_together_at_most"])],
        ["Both together, if errors were unrelated", "", part(e["share_if_unrelated"])]])


def as_text(r):
    one, two = r["checkers"]["one"], r["checkers"]["two"]
    lines = [f"# {one} and {two}", ""] + ([f"**{r['note']}**", ""] if r["note"] else [])
    lines += [f"{r['questions']} questions. This report lists differences and does not say who is right.", "",
              "## 1. Without an answer", ""]
    lines += table(["Checker", NOTHING, "unknown", *r["runs"]["one"]],
                   [[name, *r["without_answer"][s].values(), *r["runs"][s].values()] for s, name in (("one", one), ("two", two))])
    lines += ["The columns after `unknown` count runs, one per family, and unreadable lines.", "", "## 2. Agreement", ""]
    lines += table(["Families", *RESULTS], [[k, *v.values()] for k, v in r["outcomes"].items()])
    lines += ["## 3. After the decisions of two people", "", *errors_as_text(r["after_decisions"], one, two)]
    lines += ["## 4. Every kind of disagreement", "", "The link is read from the second person of a question to the first.", ""]
    lines += table([one, two, "Link", "Facts missing", "Questions", "Smallest example", "Decision"], [
        [k["one"], k["two"], k["link"], "yes" if k["facts_missing"] else "", k["questions"], f"`{k['example']}`",
         "; ".join([f"wrong: {k['wrong']}"] + [f"{d['by']}: {d['reason']}" for d in k["decisions"]]) if k["decisions"] else ""]
        for k in r["kinds_of_disagreement"]])
    both = {(a["one"], a["two"]): a["questions"] for a in r["answers"]}
    lines += ["## 5. Both answers for each relation", ""]
    lines += table([f"{one} says", "Questions", f"{two} says the same", f"{two} says something else"], [
        [w, sum(n for (a, _), n in both.items() if a == w), both.get((w, w), 0),
         ", ".join(f"{b} {both[a, b]}" for a, b in sorted(both) if a == w != b)] for w in [*WORDS, "other", "unknown", NOTHING]])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parts = parser.add_subparsers(dest="part", required=True)
    go, show = parts.add_parser("run"), parts.add_parser("show")
    go.add_argument("--one", required=True)
    go.add_argument("--two", required=True)
    go.add_argument("--out", required=True, type=Path)
    go.add_argument("--decisions", type=Path, action="append", default=[], help="Repeat it for the file of each person")
    go.add_argument("--note", default="")
    show.add_argument("family")
    args = parser.parse_args()
    plan = json.loads((HERE / "plan.json").read_text(encoding="utf-8"))
    cases = all_cases(plan)
    if args.part == "show":
        found = next((c for c in cases if c["id"] == args.family.split("/")[0]), None)
        if found is None:
            parser.error("No such family")
        print(json.dumps(found["family"], indent=1))
        return
    try:
        checkers = [command_of(args.one), command_of(args.two)]
        decisions = read_decisions(args.decisions)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    said, ends = zip(*(run(command, cases, plan) for _, command in checkers))
    result = report(plan, cases, [name for name, _ in checkers], said, ends, decisions, args.note)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "report.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    (args.out / "sheet.json").write_text(json.dumps(sheet(rows_of(cases, *said), plan), indent=1) + "\n", encoding="utf-8", newline="\n")
    (args.out / "report.md").write_text(as_text(result), encoding="utf-8", newline="\n")
    print(json.dumps({"runs": result["runs"], "outcomes": result["outcomes"]}))


if __name__ == "__main__":
    main()
