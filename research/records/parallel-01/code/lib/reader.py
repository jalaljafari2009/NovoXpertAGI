"""One reading per story with one frozen reader, in shards. python -B reader.py LANE_FOLDER PANEL_FOLDER READER_SEED
Wraps run19/read19.py unchanged: finished lines are kept, two threads. Each shard of 512 stories takes the heavy slot alone; at a border it waits while P01/PAUSE exists."""
from base import *
import heavy
SHARD = 512
READERS = {"21101": "a94606f4a7cf8653179c28dafdb68dcb60f7ad44f38238288d573bc6676f50bc", "22307": "e1d3cef6ee360d67631c6f401832f23c56cbe37fb12df4f9cccfbaffb353e63b", "23509": "36def3693fad675db0a27c18feaa41ad8e33c8f3cf8a7ecf5022d8cf5e24d2af"}


def checkpoint(seed):
    import read19
    p = Path(read19.HOME.format(seed))
    if sha(p) != READERS[seed]:
        raise SystemExit("The checkpoint is not the registered one")
    return p


def lines(path):
    return sum(l.endswith("\n") for l in open(path, encoding="utf-8")) if path.exists() else 0


def read(folder, seed, shard=SHARD):
    import read19
    folder, seed = Path(folder), str(seed)
    total, path, engine, real = len(load(folder / "items.json")), folder / f"panel-{seed}.jsonl", read19.engine, read19.load
    checkpoint(seed)
    kept = {}
    read19.engine = lambda s: kept.setdefault(s, None) or kept.__setitem__(s, engine(s)) or kept[s]        # one model per process
    try:
        while (n := lines(path)) < total:
            border = min(total, (n // shard + 1) * shard)
            read19.load = lambda p, b=border: real(p)[:b] if Path(p).name == "items.json" else real(p)
            with heavy.slot(f"read {folder.parent.name}/{folder.name} {seed} {n}-{border}"):
                read19.main(folder, seed)
    finally:
        read19.engine, read19.load = engine, real
    R = rows(path)
    bad = [k for k, f in (("not the same bits", lambda x: not x["same_bits"]), ("decoded differently", lambda x: not x["decode_agrees"])) if any(map(f, R))]
    out = dict(stories=len(R), seconds=round(sum(x["seconds"] for x in R), 1), largest_rebuild_error=max(x["rebuilt_error"] for x in R), problems=bad, sha256=sha(path))
    save(folder / f"read-{seed}.json", out)
    print(json.dumps(out), flush=True)
    if bad or [x["id"] for x in R] != [i["id"] for i in real(folder / "items.json")]:
        raise SystemExit("The reading is not faithful")
    return out


if __name__ == "__main__":
    bind("reader", sys.argv[1])
    read(sys.argv[2], sys.argv[3])
