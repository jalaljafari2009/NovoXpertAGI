"""The frozen steps of drive.py in the same order with the same marks; only the admission differs: light steps in the second slot, the torch reader in the first.
python -B pipeline.py main|comp [WAIT_FOR_FILE]"""
import json, subprocess, sys, time
from pathlib import Path
RUN = Path(__file__).resolve().parent
LANE = RUN.parent
P01, CODE, split = LANE.parent, LANE / "code", sys.argv[1]
F, SECOND = LANE / split, P01 / "checks/second_slot.py"


def do(done, *cmd, light=True):
    mark, log = F / "steps" / (done + ".ok"), LANE / f"logs/{split}.txt"
    if mark.exists():
        return
    t, full = time.time(), [sys.executable, "-B", *map(str, [SECOND, f"coll: {split} {done}", LANE, 400, "--", sys.executable, "-B"] if light else []), *map(str, cmd)]
    while True:
        with open(log, "a", encoding="utf-8", newline="\n") as h:
            h.write(f"--- {time.strftime('%H:%M:%S')} {done} {'second' if light else 'first'} slot\n")
            h.flush()
            start = h.tell()
            code = subprocess.run(full, stdin=subprocess.DEVNULL, stdout=h, stderr=h).returncode
        last = log.read_bytes()[start:].decode("utf-8", "replace").strip().splitlines()[-1:]
        if not (code and last and last[0].startswith("PermissionError") and last[0].rstrip("'").endswith("PAUSE")):
            break
        time.sleep(5)
    with open(LANE / "CLOCK.jsonl", "a", encoding="utf-8", newline="\n") as h:
        h.write(json.dumps(dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), split=split, what=done, seconds=round(time.time() - t, 1), exit=code)) + "\n")
    if code:
        raise SystemExit(f"{split}: {done} failed with {code}, see logs/{split}.txt")
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text("ok")


do("panel", CODE / "make_coll.py", split)
do("read", P01 / "lib/reader.py", LANE, F, "21101", light=False)
for step in ("lock", "recheck", "learn"):
    do(step, CODE / "drive_coll.py", step, split)
for k in range(4):
    do(f"tables-{k}", CODE / "tables_coll.py", split, k, 4)
print(split, "ready to score", flush=True)
