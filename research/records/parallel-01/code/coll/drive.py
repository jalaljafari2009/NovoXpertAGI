"""One panel from generation to answers; finished steps are skipped, the same command resumes. python -B drive.py dev|main|comp|mech"""
import json, os, subprocess, sys, time
sys.dont_write_bytecode = True
from pathlib import Path
CODE = Path(__file__).resolve().parent
LANE, LIB, split = CODE.parent, CODE.parent.parent / "lib", sys.argv[1]
F, PARTS = LANE / split, 4


def do(done, *cmd):
    mark = F / "steps" / (done + ".ok")
    if mark.exists():
        return
    t, log = time.time(), LANE / f"logs/{split}.txt"
    while True:
        with open(log, "a", encoding="utf-8", newline="\n") as h:
            h.write(f"--- {time.strftime('%H:%M:%S')} {done}\n")
            h.flush()
            start = h.tell()
            code = subprocess.run([sys.executable, "-B", *map(str, cmd)], stdin=subprocess.DEVNULL, stdout=h, stderr=h, env=env).returncode
        with open(log, "rb") as h:
            h.seek(start)
            last = h.read().decode("utf-8", "replace").strip().splitlines()[-1:]
        if not (code and last and last[0].startswith("PermissionError") and last[0].rstrip("'").endswith("PAUSE")):
            break
        time.sleep(5)                                                        # two waiters removed the shared pause file at the same moment; every step resumes
    with open(LANE / "CLOCK.jsonl", "a", encoding="utf-8", newline="\n") as h:
        h.write(json.dumps(dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), split=split, what=done, seconds=round(time.time() - t, 1), exit=code)) + "\n")
    if code:
        raise SystemExit(f"{split}: {done} failed with {code}, see logs/{split}.txt")
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text("ok")


env = dict(os.environ)
if split == "mech":
    M = LANE / "mech"
    F = M
    for g in ("invented", "real"):
        do(g, CODE / "drive_mech.py", g, M)
    do("summary", CODE / "drive_mech.py", "summary", M)
    raise SystemExit
do("panel", CODE / "make_coll.py", split)
do("read", LIB / "reader.py", LANE, F, "21101")
do("lock", CODE / "drive_coll.py", "lock", split)
do("recheck", CODE / "drive_coll.py", "recheck", split)
do("learn", CODE / "drive_coll.py", "learn", split)
for k in range(PARTS):
    do(f"tables-{k}", CODE / "tables_coll.py", split, k, PARTS)
print(split, "ready to score", flush=True)
