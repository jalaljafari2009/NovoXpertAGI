"""Cold start of a seed: one fresh guarded process with job.json (words, the table without the removed slots, read links of the validation cases) and seed.sqlite3 alone. python -B ask_integ.py UNIT_FOLDER
Copy of seed/code/ask_seed.py (frozen there, sha256 beb0c43e...) with one correction: the mirrored key of a learned rule is added only when the shared table has that key, that is when it is in the job's `removed` list.
The guard allows Seed's code folder, as in the original, and not this one."""
import os, sys
P01 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CODE = os.path.join(P01, "seed", "code")
sys.path[0:1] = [os.path.join(P01, "lib"), CODE]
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
inv, slot_keys = job["inverse"], set(map(tuple, job["removed"]))
for (a, b), v in load_seed.served(rules).items():
    table[a, b] = v
    if (inv[b], inv[a]) in slot_keys:
        table[inv[b], inv[a]] = inv[v]                                         # derived, never stored; slots without a mirrored key get none
answers = {u: solve(sorted(map(tuple, x["edges"])), *x["query"], table)["answer"] for u, x in job["cases"].items()}
print(json.dumps(dict(rules={k: [r["state"], r["value"], r["episodes"]] for k, r in rules.items()}, answers=answers, probes=probes, refused_during_import=at_start, attempts_while_answering=len(guarded.refused), hidden_keys_visible=hidden, cases=len(answers))))
