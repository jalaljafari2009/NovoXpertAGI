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
import json
from pathlib import Path
import random
import shlex
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases import KINDS, all_cases  # noqa: E402
from run import NOTHING, WORDS, run  # noqa: E402

SILENT = (NOTHING, "unknown")
VERDICTS = ("one", "two", "both", "definition")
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


def kind_of(row):
    """What a person decides about at once: the two answers and the link between the people."""
    return f"{row['one']} | {row['two']} | {row['link']}"


def same(row):
    """Both gave one answer. ``unknown`` is an answer here: it can be wrong too."""
    return row["one"] == row["two"] != NOTHING


def differ(row):
    return row["one"] != row["two"] and NOTHING not in (row["one"], row["two"])


def sample(rows, plan):
    """Agreements for a person to check. Every answer gets its turn, so that rare ones are there too."""
    rnd, by_word = random.Random(plan["seed"] + "/agreements"), {}
    for row in rows:
        if same(row):
            by_word.setdefault(row["one"], []).append(row)
    for mine in by_word.values():
        rnd.shuffle(mine)
    out = []
    while len(out) < plan["agreements_to_check"] and any(by_word.values()):
        for word in sorted(by_word):
            if by_word[word] and len(out) < plan["agreements_to_check"]:
                out.append(by_word[word].pop())
    return sorted(out, key=lambda r: r["id"])


def read_decisions(path):
    """{what: decision}. A decision without a name and a reason is refused."""
    out = {}
    for d in json.loads(Path(path).read_text(encoding="utf-8")):
        if d.get("wrong") not in (*VERDICTS, "nobody") or not all(
                isinstance(d.get(k), str) and d[k].strip() for k in ("about", "by", "reason")):
            raise ValueError("A decision needs about, by, reason and wrong: " + ", ".join((*VERDICTS, "nobody")))
        if d["about"] in out:
            raise ValueError("Two decisions about " + d["about"])
        out[d["about"]] = d
    return out


def shared_errors(rows, checked, decisions):
    """Errors by decision. A decision about one question goes before one about its kind."""
    n, used = Counter(), set()
    for row in [r for r in rows if differ(r)] + checked:
        about = next((a for a in (row["id"], kind_of(row)) if a in decisions), None)
        used.add(about)
        verdict = decisions[about]["wrong"] if about else "open"
        if same(row) and verdict in ("one", "two"):
            raise ValueError("Both gave the same answer, so one alone cannot be wrong: " + row["id"])
        if row["outcome"] == RESULTS[1] and verdict == "nobody":
            raise ValueError("Two different words: use definition if both can be right: " + row["id"])
        n["agreement" if same(row) else "difference", verdict] += 1
    if set(decisions) - used:
        raise ValueError("No such question or kind: " + sorted(set(decisions) - used)[0])
    out = {"differences": {v: n["difference", v] for v in ("one", "two", "both", "nobody", "definition", "open")},
           "agreements_checked": {v: n["agreement", v] for v in ("nobody", "both", "definition", "open")}}
    if n["difference", "open"] or n["agreement", "open"] or not checked:
        return dict(out, share_of_errors_made_together=None, note="Not computed while decisions are open.")
    # The sample stands for all agreements. Each answer has its own weight, because rare ones are taken more often.
    agree = Counter(r["one"] for r in rows if same(r))
    taken = Counter(r["one"] for r in checked)
    together = n["difference", "both"] + sum(
        agree[r["one"]] / taken[r["one"]] for r in checked
        if decisions[r["id"] if r["id"] in decisions else kind_of(r)]["wrong"] == "both")
    one, two = n["difference", "one"] + together, n["difference", "two"] + together
    total = sum(same(r) or differ(r) for r in rows)
    either = one + two - together
    apart = one * two / total if total else 0
    return dict(out, errors_one=round(one, 1), errors_two=round(two, 1), errors_together=round(together, 1),
                share_of_errors_made_together=round(together / either, 3) if either else None,
                share_if_unrelated=round(apart / (one + two - apart), 3) if either else None,
                note="Errors in agreements are estimated from the checked sample.")


def report(plan, cases, names, said, ends, decisions, note):
    rows = rows_of(cases, *said)
    checked = sample(rows, plan)
    groups = {}
    for row in rows:
        if row["one"] != row["two"]:
            groups.setdefault(kind_of(row), []).append(row)
    kinds = []
    for about, mine in groups.items():
        least = min(mine, key=lambda r: (r["people"], r["id"]))
        kinds.append({"about": about, "outcome": least["outcome"], "one": least["one"], "two": least["two"],
                      "link": least["link"], "questions": len(mine), "example": least["id"],
                      "decision": decisions.get(about)})
    kinds.sort(key=lambda k: (RESULTS.index(k["outcome"]), -k["questions"], k["about"]))
    return {"plan": plan, "note": note, "checkers": {"one": names[0], "two": names[1]},
            "runs": {"one": ends[0], "two": ends[1]}, "questions": len(rows),
            "without_answer": {side: {w: sum(r[side] == w for r in rows) for w in SILENT} for side in ("one", "two")},
            "outcomes": {k: {o: sum(r["families"] == k and r["outcome"] == o for r in rows) for o in RESULTS} for k in KINDS},
            "after_decisions": shared_errors(rows, checked, decisions),
            "answers": [{"one": a, "two": b, "questions": n} for (a, b), n in
                        sorted(Counter((r["one"], r["two"]) for r in rows).items())],
            "kinds_of_disagreement": kinds,
            # What was answered stands apart from who said it: here both said the same.
            "agreements_to_check": [{"about": r["id"], "answer": r["one"], "link": r["link"]} for r in checked]}


def table(head, rows):
    return ["| " + " | ".join(map(str, head)) + " |", "|" + "---|" * len(head),
            *("| " + " | ".join(str(c).replace("|", "/") for c in row) + " |" for row in rows), ""]


def as_text(r):
    one, two = r["checkers"]["one"], r["checkers"]["two"]
    after = r["after_decisions"]
    lines = [f"# {one} and {two}", ""] + ([f"**{r['note']}**", ""] if r["note"] else [])
    lines += [f"{r['questions']} questions. This report lists differences and does not say who is right.", "",
              "## 1. Without an answer", ""]
    lines += table(["Checker", NOTHING, "unknown", *r["runs"]["one"]],
                   [[name, *r["without_answer"][s].values(), *r["runs"][s].values()] for s, name in (("one", one), ("two", two))])
    lines += ["The columns after `unknown` count runs, one per family, and unreadable lines.", "", "## 2. Agreement", ""]
    lines += table(["Families", *RESULTS], [[k, *v.values()] for k, v in r["outcomes"].items()])
    lines += ["## 3. After the decisions of a person", "", after["note"], ""]
    lines += table(["Different answers: who is wrong", "Questions"], after["differences"].items())
    lines += table(["Checked agreements: who is wrong", "Questions"], after["agreements_checked"].items())
    if after["share_of_errors_made_together"] is not None:
        lines += table(["Errors of " + one, "Errors of " + two, "Together", "Share together", "Share if unrelated"],
                       [[after[k] for k in ("errors_one", "errors_two", "errors_together", "share_of_errors_made_together",
                                            "share_if_unrelated")]])
    lines += ["## 4. Every kind of disagreement", "", "The link is read from the second person of a question to the first.", ""]
    lines += table([one, two, "Link", "Questions", "Smallest example", "Decision"], [
        [k["one"], k["two"], k["link"], k["questions"], f"`{k['example']}`",
         f"{k['decision']['wrong']}: {k['decision']['reason']} ({k['decision']['by']})" if k["decision"] else ""]
        for k in r["kinds_of_disagreement"]])
    both = {(a["one"], a["two"]): a["questions"] for a in r["answers"]}
    words = [*WORDS, "other", "unknown", NOTHING]
    lines += ["## 5. Both answers for each relation", ""]
    lines += table([f"{one} says", "Questions", f"{two} says the same", f"{two} says something else"], [
        [w, sum(n for (a, _), n in both.items() if a == w), both.get((w, w), 0),
         ", ".join(f"{b} {both[a, b]}" for a, b in sorted(both) if a == w != b)] for w in words])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parts = parser.add_subparsers(dest="part", required=True)
    go, show = parts.add_parser("run"), parts.add_parser("show")
    go.add_argument("--one", required=True)
    go.add_argument("--two", required=True)
    go.add_argument("--out", required=True, type=Path)
    go.add_argument("--decisions", type=Path)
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
        decisions = read_decisions(args.decisions) if args.decisions else {}
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    said, ends = zip(*(run(command, cases, plan) for _, command in checkers))
    result = report(plan, cases, [name for name, _ in checkers], said, ends, decisions, args.note)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "report.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    (args.out / "report.md").write_text(as_text(result), encoding="utf-8", newline="\n")
    print(json.dumps({"runs": result["runs"], "outcomes": result["outcomes"]}))


if __name__ == "__main__":
    main()
