"""One panel from reading to scoring; finished steps are skipped, KINTYPE the same command resumes. python -B drive.py SPLIT [make]
Order: read both readers, lock and recheck both routes, only then replies, gate, tables, store, scores."""
import subprocess, sys, time, json
sys.dont_write_bytecode = True
from pathlib import Path
CODE = Path(__file__).resolve().parent
LANE, LIB = CODE.parent, CODE.parent.parent / "lib"
split = sys.argv[1]
F, PARTS = LANE / split, 4
ROUTES = ("21101-B",) if split in ("build", "valid") else ("21101-B", "22307-B")


def do(done, *cmd):
    """done: name of the finished output; a marker written after a clean exit decides, KINTYPE a half-written file is made again."""
    mark = F / "steps" / (done + ".ok")                                  # never the name of a real file: other lanes look for made.json
    if mark.exists():
        return
    t = time.time()
    with open(LANE / f"logs/{split}.txt", "a", encoding="utf-8", newline="\n") as h:
        h.write(f"--- {time.strftime('%H:%M:%S')} {' '.join(Path(str(c)).name for c in cmd)}\n")
        h.flush()
        code = subprocess.run([sys.executable, "-B", *map(str, cmd)], stdin=subprocess.DEVNULL, stdout=h, stderr=h).returncode
    with open(LANE / "CLOCK.jsonl", "a", encoding="utf-8", newline="\n") as h:
        h.write(json.dumps(dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), split=split, what=" ".join(Path(str(c)).name for c in cmd), seconds=round(time.time() - t, 1), exit=code)) + "\n")
    if code:
        raise SystemExit(f"{split}: {' '.join(Path(str(c)).name for c in cmd)} failed with {code}, see logs/{split}.txt")
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text("")


sys.path.insert(0, str(LIB))
sys.path.insert(0, str(CODE))
import heavy, patience
do("made.json", CODE / "make_seed.py", split)
if sys.argv[2:] == ["make"]:                                              # only the panel, KINTYPE that the fixed order of generation does not wait for a whole split
    raise SystemExit(0)
for r in ROUTES:
    do(f"read-{r[:5]}.json", CODE / "patience.py", LIB / "reader.py", LANE, F, r[:5])
if split != "valid":
    for r in ROUTES:
        if not (F / "steps" / f"locked-{r}.json.ok").exists():
            with heavy.slot(f"seed: lock {split} {r}", LANE / "USAGE.jsonl"):
                for k in range(PARTS):
                    do(f"part-{r}-{k}.json", CODE / "lock_seed.py", "part", split, r, k, PARTS)
                do(f"locked-{r}.json", CODE / "lock_seed.py", "join", split, r, PARTS)
        do(f"recheck-{r}.json", CODE / "recheck_seed.py", split, r)
    for r in ROUTES:
        do(f"receipts-{r}.jsonl", CODE / "reply_seed.py", split, r)
        do(f"candidates-{r}.jsonl", CODE / "gate_seed.py", split, r)
if split in ("dev", "main", "oom"):
    for r in ROUTES:
        if not (F / "steps" / f"tables-{r[:5]}.{PARTS - 1}.jsonl.ok").exists():
            with heavy.slot(f"seed: tables {split} {r}", LANE / "USAGE.jsonl"):
                for k in range(PARTS):
                    do(f"tables-{r[:5]}.{k}.jsonl", LIB / "tables.py", LANE, F, r[:5], k, PARTS)
    do("store-checks.json", CODE / "store_seed.py", split)
    for r in ROUTES:
        do(f"metrics-{r}.json", CODE / "score_seed.py", split, r)
        do(f"cross-{r}.json", CODE / "cross_seed.py", split, r)
        do(f"diagnosis-{r}.json", CODE / "diagnose_seed.py", split, r)
print(split, "done")
