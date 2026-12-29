"""POST HOC corrected copy of code/ask_seed.py, not part of the frozen run. Cold start of a seed: one fresh guarded process with job.json (words, the table without the removed slots, read links of the validation cases) and seed.sqlite3 alone. python -B ask_seed.py UNIT_FOLDER"""
import os, sys
CODE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(CODE)), "lib"))
import guarded
FOLDER = os.path.abspath(sys.argv[1])
DATA, BASE = os.path.join(FOLDER, "job.json"), os.path.join(FOLDER, "seed.sqlite3")
guarded.install([DATA], BASE, code=[CODE])
import json
import load_seed, mini_kin
at_start = len(guarded.refused)
job = json.loads(open(DATA, encoding="utf-8").read())
probes = guarded.tried(job["probes"], job["decoy"])
WORDS = {w: tuple(x) for w, x in job["words"].items()}
solve = mini_kin.make(WORDS, {x: w for w, x in WORDS.items()})
if not os.path.exists(BASE):
    raise SystemExit("There is no store")
_, World = load_seed.store(guarded.NX)
with World(BASE) as w:
    rules = load_seed.live(w, job["scope"], job["semantics"])
table = {tuple(k.split("+")): v for k, v in job["partial"].items()}
hidden = sorted(k for k in map(tuple, job["removed"]) if k in table)
inv, removed = job["inverse"], set(map(tuple, job["removed"]))
for (a, b), v in load_seed.served(rules).items():
    table[a, b] = v
    if (inv[b], inv[a]) in removed and (inv[b], inv[a]) != (a, b):             # post hoc: only a mirrored key that the table really had
        table[inv[b], inv[a]] = inv[v]
answers = {u: solve(sorted(map(tuple, x["edges"])), *x["query"], table)["answer"] for u, x in job["cases"].items()}
print(json.dumps(dict(rules={k: [r["state"], r["value"], r["episodes"]] for k, r in rules.items()}, answers=answers, probes=probes, refused_during_import=at_start, attempts_while_answering=len(guarded.refused), hidden_keys_visible=hidden, cases=len(answers))))
