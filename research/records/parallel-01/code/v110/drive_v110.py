"""All steps of one split in order, each a fresh process; a step whose product exists is skipped, KINTYPE the same command resumes. python -B drive_v110.py dev2|main|prev|obs
A step is only marked as done after it ended without an error (logs/done-SPLIT.json)."""
from lane110 import *
import os, subprocess
P = lambda script, *a: (str(CODE / script), *map(str, a))


def steps(split):
    read = ("read", P("read_v110.py", split))
    if split in ("dev2", "main"):
        n = 1 if split == "dev2" else 4
        return [("make", P("make_v110.py", split)), read, ("lock", P("lock_v110.py", split)), *((f"tables {k}", P("tables_v110.py", split, k, n)) for k in range(n)), ("reply", P("reply_v110.py", split)), ("channel", P("channel_v110.py", split)), ("score", P("score_v110.py", split)), ("misread", P("misread_v110.py", split, "read"))] + ([("store", P("store_v110.py", split))] if split == "main" else [])
    if split == "prev":
        return [("make", P("make_v110.py", split)), read, ("prevalence", P("prevalence_v110.py"))]
    return [("make", P("make_v110.py", split)), ("observe", P("observed_v110.py")), ("score", P("observed_v110.py", "score"))]


def main(split):
    mark = LANE / "logs" / f"done-{split}.json"
    done = load(mark) if mark.exists() else {}
    env = dict(os.environ, TMP=str(LANE / "tmp"), TEMP=str(LANE / "tmp"))
    for name, cmd in steps(split):
        if name in done:
            continue
        t = time.time()
        print("==", split, name, time.strftime("%H:%M:%S"), flush=True)
        with open(LANE / "logs" / f"{split}-{name.replace(' ', '-')}.log", "a", encoding="utf-8") as h:
            code = subprocess.run([sys.executable, "-B", *cmd], stdin=subprocess.DEVNULL, stdout=h, stderr=subprocess.STDOUT, env=env).returncode
        if code:
            raise SystemExit(f"FAILED: {split} {name}, see logs")
        done[name] = dict(seconds=round(time.time() - t, 1), at=time.strftime("%Y-%m-%dT%H:%M:%S"))
        save(mark, done)
    print("ALL DONE", split, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
