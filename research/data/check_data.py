"""Checks this folder and recomputes the headline number of every study from its rows.

    python check_data.py              digests, JSON, fields, headline numbers (about half a minute)
    python check_data.py --files      only digests, JSON and fields
    python check_data.py --numbers    only the headline numbers

Python 3.10 or later, standard library only, no network. Changes nothing. The exit code is 1 if anything fails.
The numbers are computed here from the rows and compared with the published records. They are not read from result files.
"""
import gzip
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from itertools import combinations
from math import ceil, floor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "brain-01.7" / "code"))
import mini_kin

FAILED = []


def content(name):
    raw = (HERE / name).read_bytes()
    return gzip.decompress(raw) if name.endswith(".gz") else raw


def rows(name):
    return [json.loads(line) for line in content(name).decode("utf-8").splitlines()]


def table(name):
    return json.loads(content(name))


def expect(what, got, published):
    good = got == published
    if not good:
        FAILED.append(what)
    print(f"  {'ok  ' if good else 'FAIL'} {what}: {got}" + ("" if good else f", published {published}"), flush=True)


# ---------------------------------------------------------------- files

def files():
    print("Files")
    listed = {}
    for line in (HERE / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        listed[name] = digest
    skip = lambda p: {"__pycache__", ".git"} & set(p.relative_to(HERE).parts)
    here = {p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file() and not skip(p)} - {"SHA256SUMS"}
    expect("files missing or not listed in SHA256SUMS", sorted(here ^ set(listed)), [])
    expect("files with another digest", sorted(n for n in here & set(listed) if hashlib.sha256((HERE / n).read_bytes()).hexdigest() != listed[n]), [])
    parts = re.split(r"(?m)^## ", (HERE / "FIELDS.md").read_text(encoding="utf-8"))
    known = {p.split("\n", 1)[0].strip(): set(re.findall(r"`([^`\n]+)`", p)) for p in parts}
    count, broken, unknown, uneven = 0, [], set(), []
    for name in sorted(n for n in here if ".json" in n):
        study = name.split("/")[0]
        try:
            if ".jsonl" in name:
                got = rows(name)
                count += len(got)
                keys = [set(r) for r in got]
                unknown |= {f"{study}: {k}" for k in set().union(*keys) if k not in known.get(study, set()) and k not in known["Common terms"]}
                if not set.intersection(*keys):
                    uneven.append(name)
            else:
                table(name)
        except (ValueError, OSError) as error:
            broken.append(f"{name}: {type(error).__name__}")
    expect("files that are not valid JSON", broken, [])
    expect("row files without one field shared by all rows", uneven, [])
    expect("row fields that FIELDS.md does not explain", sorted(unknown), [])
    print(f"  {len(here)} files, {count} rows read")


# ---------------------------------------------------------------- a small world: labels, inverses, solver

V = table("vocabulary-aliases.json")
WORDS = {w: tuple(x) for w, x in V["words"].items()}
WORD_OF = {x: w for w, x in WORDS.items()}
RULES = {tuple(k.split("+")): v for k, v in V["rules"].items()}
SOLVE = mini_kin.make(WORDS, WORD_OF)
number = lambda person: int(person[1:])


def inverse(link, sexes):
    a, b, w = link
    return b, a, WORD_OF[V["inverse"][WORDS[w][0]], sexes[a]]


def after_replies(links, replies):
    """The links of a story after checked replies {claim: True or False}. NO removes the claim, YES keeps or adds it."""
    yes = [claim for claim, r in replies.items() if r]
    places = {e[:2] for claim in yes for e in claim}
    gone = {e for claim, r in replies.items() if not r for e in claim}
    return {e for e in links if e not in gone and e[:2] not in places} | {e for claim in yes for e in claim}


def grade(reference, answer):
    if reference is None:
        return "quiet" if answer is None else "accepted"
    return "open" if answer is None else "right" if answer == reference else "wrong"


def net(items):
    """Right answers gained minus right answers lost."""
    return sum((r["after"] == r["reference"]) - (r["before"] == r["reference"]) for r in items if r["reference"] is not None)


# ---------------------------------------------------------------- one function per study

def brain_011():
    print("Brain 01.1")
    true = {r["story"]: ({(number(a), w, number(b)) for a, w, b in r["value"]["edges"]}, r["value"]["target"]) for r in rows("brain-01.1/fg-true-relations.jsonl.gz")}
    right, flagged_false, flagged_true, false = Counter(), 0, 0, 0
    for r in rows("brain-01.1/fg-scored.jsonl.gz"):
        links, target = true[r["id"]]
        for arm, x in r["arms"].items():
            right[arm] += x["answer"][0] == target
        read = {tuple(e) for e in r["arms"]["C"]["rel"]}
        flagged = read - {tuple(e) for e in r["arms"]["G-down"]["rel"]}
        flagged_false += len(flagged - links)
        flagged_true += len(flagged & links)
        false += len(read - links)
    expect("right answers of 900: no memory, contrast rule F, rereading G", [right["C"], right["F"], right["G"]], [846, 846, 846])
    expect("a missing or incompatible inverse as an error flag: precision and recall in %", [round(100 * flagged_false / (flagged_false + flagged_true)), round(100 * flagged_false / false)], [75, 65])


def stories(study):
    out = {}
    for r in rows(f"{study}/stories.jsonl.gz"):
        out[r["story"]] = dict(question=tuple(map(number, r["question"])), sexes=[p["gender"] for p in r["people"]])
    for r in rows(f"{study}/readings.jsonl.gz"):
        out[r["id"]]["links"] = {tuple(e) for e in r["edges"]}
        out[r["id"]]["reader_answer"] = r["status"][0]
    return out


def brain_012():
    print("Brain 01.2T, every answer solved again from links and replies")
    S = stories("brain-01.2T")
    target = {r["story"]: r["value"]["target"] for r in rows("brain-01.2T/true-relations.jsonl.gz")}
    solve = lambda s, replies: SOLVE(sorted(after_replies(s["links"], replies)), *s["question"], RULES)["answer"]
    base = {i: solve(s, {}) for i, s in S.items()}
    expect("stories where this solver differs from the study's solver", sum(base[i] != s["reader_answer"] for i, s in S.items()), 0)
    asked = defaultdict(lambda: defaultdict(dict))
    for r in rows("brain-01.2T/replies.jsonl.gz"):
        asked[r["arm"]][r["story"]][frozenset(map(tuple, r["group"]))] = r["reply"]
    got = [sum(base[i] == target[i] for i in S)]
    for arm in ("H", "T"):
        end = dict(base, **{i: solve(S[i], replies) for i, replies in asked[arm].items()})
        got.append(sum(end[i] == target[i] for i in S))
    expect("right answers of 400: no question, suspicion H, decision trace T", got, [371, 382, 393])


def brain_013():
    print("Brain 01.3, every answer solved again from links and replies")
    S = stories("brain-01.3")
    target = {r["story"]: r["value"]["answers"][0] for r in rows("brain-01.3/hidden-questions.jsonl.gz")}
    claims = {r["claim"]: frozenset(map(tuple, r["links"])) for r in rows("brain-01.3/claims.jsonl.gz")}

    def solve(s, replies):
        links = after_replies(s["links"], replies)
        answer = SOLVE(sorted(links), *s["question"], RULES)["answer"]
        if answer is None:                                       # free rule of this study: fill reverse links that are missing and not refuted
            have, refuted = {e[:2] for e in links}, {e for claim, r in replies.items() if not r for e in claim}
            more = {f for e in links if (f := inverse(e, s["sexes"]))[:2] not in have and inverse(f, s["sexes"]) == e and f not in refuted}
            if more:
                answer = SOLVE(sorted(links | more), *s["question"], RULES)["answer"]
        return answer

    base = {i: solve(s, {}) for i, s in S.items()}
    logs = defaultdict(lambda: defaultdict(dict))
    for r in rows("brain-01.3/replies.jsonl.gz"):
        if r["error_rate"] == 0.05 and r["arm"] in ("H", "T", "W") and r["end"] <= 25 and r["applied"] is not None:
            logs[r["arm"], r["replica"]][r["story"]][claims[r["uid"]]] = r["applied"]
    right = defaultdict(list)
    for (arm, _), log in logs.items():
        end = dict(base, **{i: solve(S[i], replies) for i, replies in log.items()})
        right[arm].append(sum(end[i] == target[i] for i in S))
    expect("right answers of 400, 25 checks per 200 stories, 5 % false replies: none, H, T, W",
           [sum(base[i] == target[i] for i in S)] + [round(sum(right[a]) / len(right[a]), 1) for a in "HTW"], [374, 378.6, 387.1, 388.4])


def brain_014():
    print("Brain 01.4")
    X = [r for r in rows("brain-01.4/scores.jsonl.gz")]
    pick = lambda arm, condition: [r for r in X if r["arm"] == arm and r["condition"] == condition]
    T = pick("trace", "warm-clean")
    gained = sum(r["reference"] is not None and r["before"] != r["reference"] == r["after"] for r in T)
    expect("one question, then new families: gained, net", [gained, net(T)], [41, 40])
    expect("net without a question, with rules removed again, with every hidden rule known",
           [net(pick("none", "warm-clean")), net(r for r in X if r["condition"] == "warm-clean/rules removed on a copy"), net(pick("full rules", "ceiling"))], [0, 0, 58])


def brain_015():
    print("Brain 01.5")
    L = rows("brain-01.5/lifecycle-repair.jsonl.gz")
    expect("learned rules alive after their source is withdrawn: before, old code, repaired code",
           [sum(r["live_before"] for r in L), sum(r["old_code"]["live_after"] for r in L), sum(r["live_after_withdrawal"] for r in L)], [16, 16, 0])
    X = rows("brain-01.5/scores.jsonl.gz")
    expect("net gain on new families, one question", net(r for r in X if r["arm"] == "trace" and r["condition"] == "accept"), 38)
    total, n = Counter(), 0
    for r in rows("brain-01.5/clashes.jsonl.gz"):
        if r["clash"] and r["track"] == "natural":
            n += 1
            for o in r["outcomes"]:
                if o["checker"] == "right":                       # a deferred case keeps the old answer
                    total[o["policy"]] += o.get("right", 0) + o.get("deferred", 0) * (r["old"] == r["reference"])
    expect("a rule contradicts an old answer: cases, right with keep, accept, ask else keep", [n] + [round(total[p], 1) for p in ("keep", "accept", "alert_first")], [25, 13.0, 11.0, 18.5])


def brain_016():
    print("Brain 01.6")
    X = rows("brain-01.6/snapshot-outcomes.jsonl.gz")
    stress = {r["snapshot"] for r in X if "both, adaptive" in r["kinds"] and r["grade"] in ("wrong", "mixed")}
    S = [r for r in rows("brain-01.6/scores.jsonl.gz") if r["condition"] in stress and r["arm"] == "accept"]
    level = lambda field: sum({"right": 1, "wrong": -1, "accepted": -1}.get(grade(r["reference"], r[field]), 0) for r in S)
    asked = sum(r["net"] for r in X if r["snapshot"] in stress and r["arm"] == "rule: joint" and r["readout"] == "accept" and r["checker"] == "right")
    expect("14 false lessons, right minus wrong: not learned, learned unchecked, one question", [len(stress), level("before"), level("after"), round(asked)], [14, 86, 22, 61])


def lesson_scores(study):
    out = Counter()
    for r in rows(f"{study}/rows/scores.jsonl.gz"):
        out[r["lesson_grade"], r["arm"], r["outcome"]] += 1
    return out


def brain_017():
    print("Brain 01.7")
    n = lesson_scores("brain-01.7")
    expect("mixed lessons, right and wrong: relearning R, both observations without replacement V",
           [n["mixed", a, g] for a in "RV" for g in ("right", "wrong")], [274, 41, 234, 39])


def brain_018():
    print("Brain 01.8")
    n = lesson_scores("brain-01.8")
    expect("two wrong slots, wrong answers served: unchecked U, E+, R", [n["stress", a, "wrong"] for a in ("U/A", "E+/A", "R/A")], [164, 70, 6])
    expect("mixed lessons, wrong answers served: U, E+, R", [n["mixed", a, "wrong"] for a in ("U/A", "E+/A", "R/A")], [83, 73, 73])


def brain_019():
    print("Brain 01.9, primary route")
    folder, gold = "brain-01.9/data", table("brain-01.9/data/evaluator/gold.json.gz")["stories"]
    served, histories = defaultdict(list), []
    for k in range(4):
        for r in rows(f"{folder}/tables-21101.{k}.jsonl.gz"):
            g = grade(gold[r["case"]]["answer"], r["by"]["B"])
            served[r["episode"], r["rules"]].append((g == "right") - (g in ("wrong", "accepted")))
        histories += rows(f"{folder}/histories-21101-B.{k}.jsonl.gz")
    first = {}
    for h in histories:                                           # the first mixed history of every episode, in an order fixed before the run
        if h["panel"] == "challenge" and h.get("stratum") in ("mixed", "two wrong"):
            key, rank = (h["episode"], h["stratum"]), (min(h["tiers"]) if h["stratum"] == "two wrong" else 0, h["order"])
            if key not in first or rank < first[key][0]:
                first[key] = rank, h
    use = lambda h, arm: sum(p * sum(served[h["episode"], rules]) / 48 for rules, p in h["conditions"]["truthful"][arm].items())
    mean = lambda x: sum(x) / len(x)

    def pairs(stratum, value):
        by = defaultdict(list)
        for (_, s), (_, h) in first.items():
            if s == stratum:
                by[h["twin"], h["episode"]].append(value(h))
        twins = defaultdict(list)
        for (t, _), v in by.items():
            twins[t].append(mean(v))
        return [round(mean(twins[t]), 12) for t in sorted(twins)]

    def contrast(stratum, a, b):
        x = pairs(stratum, lambda h: use(h, a) - use(h, b))
        rng = random.Random(f"brain-019/bootstrap/{len(x)}")
        draws = sorted(mean([x[i] for i in rng.choices(range(len(x)), k=len(x))]) for _ in range(10000)) if any(x) else [0.0]
        return [len(x), round(mean(x), 3), round(draws[floor(.025 * len(draws))], 3), round(draws[ceil(.975 * len(draws)) - 1], 3)]

    expect("targeted against random third question: pairs, mean, 95 % interval", contrast("mixed", "F3", "UNI"), [11, 0.0, 0.0, 0.0])
    expect("mixed lessons where a third question was possible, of all", [sum(h["counts"]["truthful"].get("third", 0) > 0 for (_, s), (_, h) in first.items() if s == "mixed"), sum(s == "mixed" for _, s in first)], [2, 17])
    expect("E+ against R, one wrong slot", contrast("mixed", "E+-matched", "R-matched"), [11, 0.117, 0.057, 0.18])
    expect("E+ against R, two wrong slots", contrast("two wrong", "E+-matched", "R-matched"), [7, -0.086, -0.15, -0.031])


def grouped(name, *keys):
    out = defaultdict(list)
    for r in rows(name):
        out[tuple(r[k] for k in keys)].append(r)
    return out


def learn_01():
    print("LEARN01")
    for prefix, wording, published, title in (("", "unseen", [50, 68, 52, 68], "fresh stories"), ("legacy-", None, [36, 44, 36, 44], "old stories")):
        S = {r["story"]: r for r in rows(f"learn01/{prefix}stories.jsonl.gz")}
        G = {r["story"]: r["value"] for r in rows(f"learn01/{prefix}gold.jsonl.gz")}
        A = grouped(f"learn01/{prefix}answers.jsonl.gz", "arm", "rule", "state")
        decision = lambda arm, rule, state: {r["story"]: (r["value"]["status"], r["value"]["relation"]) for r in A[arm, rule, state]}
        rules = sorted({rule for _, rule, _ in A})
        right = lambda d, i: G[i]["target"] is not None and d == ("answered", G[i]["target"])
        won, per, lost, new_wrong, total, plain = Counter(), {}, 0, 0, 0, 0
        for arm in ("as_read", "gold_graph"):
            for rule in rules:
                before = decision(arm, rule, "before")
                after = decision(arm, rule, "graph-after") or before
                need = [i for i in before if S[i]["group"] != "donor" and rule in G[i]["need"] and G[i]["target"] is not None and wording in (None, S[i]["wording"])]
                gained = sum(right(after[i], i) and not right(before[i], i) for i in need)
                won[arm], won[arm, "n"] = won[arm] + gained, won[arm, "n"] + len(need)
                if arm == "as_read":
                    per[rule] = [gained, len(need)]
                    for i in (i for i in before if S[i]["group"] != "donor"):
                        total += 1
                        lost += right(before[i], i) and not right(after[i], i)
                        wrong = lambda d: d[0] == "answered" and not right(d, i)
                        new_wrong += wrong(after[i]) and not wrong(before[i])
                    for r in A[arm, rule, "graph-plain-after"]:
                        plain += tuple(r["value"]) != after[r["story"]]
        expect(f"{title}: gained of the decisions that need the removed rule, as read, then with true links", [won["as_read"], won["as_read", "n"], won["gold_graph"], won["gold_graph", "n"]], published)
        expect(f"{title}: gained for each rule", sorted(per.values()), [[1, 18], [16, 16], [16, 16], [17, 18]] if not prefix else [[0, 8], [6, 6], [15, 15], [15, 15]])
        if prefix:
            continue
        expect("lost, newly wrong, all decisions, decisions where a plain table differs", [lost, new_wrong, total, plain], [0, 0, 448, 0])
        reads = {r["source"]: r for r in rows("learn01/readings.jsonl.gz")}
        exact = sum({(b["head"], b["relation"], b["tail"]) for b in reads[i]["reading"]["bindings"]} == {tuple(e) for e in G[i]["edges"]} for i in S if S[i]["group"] != "donor")
        expect("scored stories read exactly", [exact, sum(s["group"] != "donor" for s in S.values())], [103, 112])
        picks = [r for r in rows("learn01/choices.jsonl.gz") if r["arm"] == "as_read" and len(r["value"]["candidates"]) > 1 and r["rule"] in G[r["story"]]["need"]]
        hit = lambda k: sum(r["value"][k] == r["rule"].split("+") for r in picks)
        expect("first question right: graph, better frequency rule, all", [hit("graph"), max(hit("frequency_story"), hit("frequency_journal")), len(picks)], [30, 37, 71])


CHECKPOINTS = ("21101", "22307", "23509", "24733")


def learn_02():
    print("LEARN02")
    G = {r["story"]: r["value"] for r in rows("learn02/gold.jsonl.gz")}
    scored = [i for i, g in G.items() if g["group"] != "donor"]
    primary = ("L05+L16", "L19+L07", "L13+L10", "L11+L05")
    cells = {(r["reader"], r["rule"]): r for r in rows("learn02/cells.jsonl.gz")}
    before = {(r["reader"], r["rule"], r["story"]): tuple(r["value"]) for r in rows("learn02/decisions-before.jsonl.gz")}
    after = {(r["reader"], r["rule"], r["lesson"]): r["after"] for r in rows("learn02/lessons.jsonl.gz")}
    good = lambda d, i: G[i]["target"] is not None and tuple(d) == ("answered", G[i]["target"])
    wrong = lambda d, i: d[0] == "answered" and not good(d, i)

    def gains(reader, rule, lesson):
        """The stories that need the rule and become right with the lesson."""
        new = after[reader, rule, lesson] if lesson != "nothing" else {}
        return {i for i in new if rule in G[i]["need"] and good(new[i], i) and not good(before[reader, rule, i], i)}

    name = lambda lesson: "+".join(lesson) if lesson else "nothing"
    need = {r: [i for i in scored if r in G[i]["need"]] for r in primary}
    for reader, published in (("ergt_identity-21101", [84, 86, 4, 0, 1, 560]), ("gold", [86, 86, 4, None, None, 560])):
        count = Counter()
        for r in primary:
            c = cells[reader, r]
            lesson = name(c["arms"]["two"]["lesson"])
            count["gained"] += len(gains(reader, r, lesson))
            count["found"] += c["arms"]["two"]["lesson"] == c["truth"]
            for i, d in (after[reader, r, lesson] if lesson != "nothing" else {}).items():
                count["lost"] += good(before[reader, r, i], i) and not good(d, i)
                count["wrong"] += wrong(d, i) and not wrong(before[reader, r, i], i)
        got = [count["gained"], sum(map(len, need.values())), count["found"], count["lost"], count["wrong"], len(scored) * 4]
        expect(f"{reader}: gained, needed, rules found, lost, newly wrong, decisions", [g if p is not None else None for g, p in zip(got, published)], published)
    rate = lambda reader: round(100 * sum(n for r in primary for k, n in cells[reader, r]["orders"]["permuted_two"].items() if k != "nothing") / 800, 1)
    expect("a rule admitted from permuted answers, % of 800 runs: reader, true links", [rate("ergt_identity-21101"), rate("gold")], [11.6, 12.4])

    def level(reader):
        """Mean share gained over 200 orders of the donors. Stories count equally inside a rule and rules count equally."""
        share = []
        for r in primary:
            orders = cells[reader, r]["orders"]["two"]
            share.append(sum(times * len(gains(reader, r, lesson)) for lesson, times in orders.items()) / sum(orders.values()) / len(need[r]))
        return sum(share) / 4

    levels = {k: [level(f"{k}-{s}") for s in CHECKPOINTS] for k in ("ergt_identity", "ergt_identity_noedge", "ergt", "arm_a_s3", "arm_b")}
    mean = lambda x: sum(x) / len(x)

    def permutation(a, b):
        both, seen = a + b, abs(mean(a) - mean(b))
        split = [abs(mean([both[i] for i in p]) - mean([both[i] for i in range(8) if i not in p])) for p in combinations(range(8), 4)]
        return round(sum(d >= seen - 1e-12 for d in split) / len(split), 3)

    expect("mean share gained, four seeds: with edges, trained without", [round(mean(levels[k]), 3) for k in ("ergt_identity", "ergt_identity_noedge")], [0.957, 0.748])
    expect("exact p: with against without edges, against one Transformer reader, against the other", [permutation(levels["ergt_identity"], levels[k]) for k in ("ergt_identity_noedge", "arm_a_s3", "arm_b")], [0.029, 0.371, 0.057])
    expect("each seed: trained without edges, neighbour transport, Transformer arm_a_s3, Transformer arm_b", [[round(x, 3) for x in levels[k]] for k in ("ergt_identity_noedge", "ergt", "arm_a_s3", "arm_b")],
           [[0.714, 0.926, 0.872, 0.481], [0.988, 0.964, 0.943, 0.988], [0.942, 0.939, 0.964, 0.939], [0.215, 0.939, 0.321, 0.743]])


def learn_02b():
    print("LEARN02-B")
    E = grouped("learn02b/episodes.jsonl.gz", "reader")
    reversal = lambda reader: [r for r in E[reader,] if r["kind"] == "reversal"]
    hits = lambda arm: sum(r["picks"][arm] == r["wants"] for r in reversal("gold"))
    stops = lambda arm: sum(r["picks"][arm] is None for r in E["gold",] if r["kind"] != "reversal")
    expect("true links, question changes with the evidence: state, narrow, of; stops when nothing helps: state, narrow, of",
           [hits("state"), hits("narrow"), len(reversal("gold")), stops("state"), stops("narrow"), len(E["gold",]) - len(reversal("gold"))], [48, 48, 48, 12, 4, 12])
    net_gain = lambda reader: sum(r["arms"]["state"]["net"] for r in reversal(reader))
    expect("net gain of four seeds: own edges, shuffled edges, trained without edges",
           [[net_gain(f"ergt_identity-{s}") for s in CHECKPOINTS], [net_gain(f"ergt_identity-{s}-shuffled") for s in CHECKPOINTS], [net_gain(f"ergt_identity_noedge-{s}") for s in CHECKPOINTS]],
           [[228, 204, 228, 180], [0, 0, 0, 0], [228, 198, 210, 132]])
    J, G = rows("learn02b/journal.jsonl.gz"), {r["story"]: r["value"] for r in rows("learn02b/gold.jsonl.gz")}
    checks = [v for r in J for e in r["episodes"] for v in e["checks"].values()] + [e["right"] for r in J for e in r["episodes"]]
    moved = 0
    for r in J:
        good = []
        for e in (e for e in r["episodes"] if e["kind"] == "reversal"):
            by = defaultdict(list)
            for i, d in e["answers"].items():
                by[G[i]["group"]].append(d == ["answered", G[i]["target"]] if G[i]["group"] in ("need", "reverse", "noneed") else d[0] != "answered")
            good.append(sum(by["need"]) >= 5 and all(v for k, x in by.items() if k != "need" for v in x))
        moved += bool(good) and all(good)
    expect("rules that transfer, of; checks of the journal that hold, of", [moved, len(J), sum(checks), len(checks)], [4, 4, 68, 68])
    T = [r for r in rows("learn02b/stream.jsonl.gz") if r["reader"] == "ergt_identity-21101"]
    total = lambda mode, k: sum(r.get(k, 0) for r in T if r["mode"] == mode)
    expect("stream: questions with memory and without, right answers with memory and without", [total("carried", "requests"), total("reset", "requests"), total("carried", "correct"), total("reset", "correct")], [8, 53, 36, 36])


def parallel_01():
    print("Parallel-01, simulated replies; no story or reader is needed for these numbers")
    at = "parallel-01/"
    value = dict(right=1, wrong=-1, open=0, accepted=-1, quiet=0)
    harmful = {("right", "wrong"), ("right", "open"), ("open", "wrong"), ("quiet", "accepted")}

    def contrast(name):
        """Net points, harmful moves, mean per target and the registered 95 % interval over blocks."""
        by, harm = defaultdict(list), 0
        for r in rows(f"{at}{name}.jsonl.gz"):
            a, b = grade(r["gold"], r["control"]), grade(r["gold"], r["candidate"])
            by[r["block"]].append(value[b] - value[a])
            harm += (a, b) in harmful
        size = {len(v) for v in by.values()}
        assert len(size) == 1, "blocks of unequal size"
        x, n, rng = [sum(by[b]) for b in sorted(by)], len(by) * size.pop(), random.Random(104729)
        means = sorted(sum(rng.choices(x, k=len(x))) for _ in range(10000))
        return [sum(x), harm, *(round(v / n, 4) for v in (sum(x), means[250], means[9749]))]

    expect("seed, pair minus split: net, harmful moves, mean, interval", contrast("seed/main/paired-21101-B-pair-minus-split"), [74, 10, 0.0321, 0.0135, 0.0534])
    expect("seed, split minus no lesson", contrast("seed/main/paired-21101-B-split-minus-no_lesson"), [295, 2, 0.1280, 0.0924, 0.1658])
    expect("seed, second reader, pair minus split", contrast("seed/main/paired-22307-B-pair-minus-split"), [57, 1, 0.0247, 0.0095, 0.0421])
    registered, corrected = table(at + "seed/build/cold-answers.json"), table(at + "seed/build/supplement/cold-answers.json")
    reference = {r["case"]: r["gold"] for r in rows(at + "seed/valid/reference.jsonl.gz")}
    expect("persistent seed: answers of the registered cold start that differ from the corrected copy, of", [sum(corrected[u] != a for u, a in registered.items()), len(registered)], [4, 144])
    count = Counter(grade(g, corrected[u]) for u, g in reference.items())
    expect("persistent seed, corrected copy: right, wrong, open", [count["right"], count["wrong"], count["open"]], [99, 2, 7])
    for p, published in (("0.05", 0.0149), ("0.20", 0.0551)):
        harm = defaultdict(dict)
        for r in rows(at + "v110/main/expected-21101-B.jsonl.gz"):
            if (r["menu"], r["arm"], r["kind"], r["policy"], r["p"]) == ("standard", "A+B", "clean", "W", p):
                harm[r["block"]][r["rho"]] = r["expected"]["harm"][0] / r["expected"]["harm"][1] / 48
        d = [x["1"] - x["0"] for x in harm.values()]
        expect(f"Brain 01.10, harm avoided in the channel model at p = {p}: mean, blocks above, below, at 0", [round(sum(d) / len(d), 4), sum(v > 1e-12 for v in d), sum(v < -1e-12 for v in d), sum(abs(v) <= 1e-12 for v in d)], [published, 7, 0, 2])
    expect("collective, shared graph minus local learning", contrast("coll/main/paired-primary"), [1, 139, 0.0004, -0.0373, 0.0369])
    stale, kept = Counter(), Counter()
    gold = {(r["block"], r["case"]): r["gold"] for r in rows(at + "coll/main/paired-primary.jsonl.gz")}
    for r in rows(at + "coll/main/episodes.jsonl.gz"):
        A = r["arms"]
        if A["shared_graph"]["without_first"]["sent"]:
            for arm in ("shared_flat", "shared_graph"):
                late = {u: v for u, v in A[arm]["without_first"]["answers"].items() if v != A["no_lesson"]["answers"][u]}
                stale[arm] += len(late)
                kept.update(grade(gold[r["block"], u], v) for u, v in late.items())
    expect("collective, answers that outlive their support: flat table, graph", [stale["shared_flat"], stale["shared_graph"]], [342, 0])
    expect("collective, those answers: still true, wrong, answer to an unanswerable question", [kept["right"], kept["wrong"], kept["accepted"]], [336, 5, 1])
    M = rows(at + "coll/mech/rows.jsonl.gz")
    expect("collective, mechanics: cells, runs, failed runs", [len({(r["case"], r["type"]) for r in M}), len(M), sum(bool(r["failures"]) for r in M)], [102, 10200, 0])
    for n, published in ((1000, [84, 264]), (10000, [88, 1056]), (100000, [138, 13899])):
        took = defaultdict(list)
        for order in (1, 2, 3):
            for r in rows(f"{at}scale/measured/{n}-{order}/rows.jsonl.gz"):
                if r["kind"] == "event" and not r["probe"] and r["cls"] != "shared_rule":
                    took[r["cls"].startswith("hub")].append(r["C"]["ns"])
        expect(f"Scale, {n} records: 95th percentile in ms of a local and of a hub change", [round(sorted(took[h])[ceil(0.95 * len(took[h])) - 1] / 1e6) for h in (False, True)], published)
    late = [r for n in (1000, 10000, 100000) for r in rows(f"{at}scale/e2e1b/{n}.jsonl.gz") if r["kind"] == "ask after the check was withdrawn"]
    expect("Scale, answers left after the check behind their rule was withdrawn, three sizes", sum(r["status"] == "answered" for r in late), 9)
    moves = Counter((grade(r["gold"], r["control"]), grade(r["gold"], r["candidate"])) for r in rows(at + "integ/main/rows.jsonl.gz") if r["view"] == "candidate")
    expect("integration: open to right, open to wrong, targets", [moves["open", "right"], moves["open", "wrong"], sum(moves.values())], [9, 1, 48])


def main():
    if "--numbers" not in sys.argv:
        files()
    if "--files" not in sys.argv:
        for study in (learn_01, learn_02, learn_02b, brain_011, brain_012, brain_013, brain_014, brain_015, brain_016, brain_017, brain_018, brain_019, parallel_01):
            study()
    print("ALL CHECKS PASSED" if not FAILED else f"{len(FAILED)} CHECKS FAILED")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
