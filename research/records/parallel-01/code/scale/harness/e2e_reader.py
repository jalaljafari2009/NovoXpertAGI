"""End to end: the command line route ``read`` with the local native reader, on a native file (B) and on an indexed file (C).
python -B e2e_reader.py run PANEL STORE_FOLDER OUT.jsonl [COUNT=24]      python -B e2e_reader.py summary OUT.json RUNG=OUT.jsonl ...
PANEL is the folder of an opened development panel; any other folder name is refused. NOVOX_ERGT_HOME and NOVOX_ERGT_PYTHON name the reader.
The same items are taken for every store: evenly by length, from short to long. Text goes in whole. Each arm works on its own copy, in alternating order,
under one heavy slot. A refusal, a fallback and an error are results. The output holds hashes, times and statuses, no text and no name.
An interrupted output is kept as OUT.jsonl.part-N and the rung starts again, because its copies are gone."""
import hashlib, json, os, shutil, sys, time
from pathlib import Path
from adapter import Store
from applications.cli import v3
from core.orchestration.reader import ENV, ENV_PYTHON

LANE = Path(__file__).resolve().parents[1]
SCOPE = "kinship_text/scale-0"
sha = lambda v: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()
now = time.perf_counter_ns


def allowed(panel):
    """Only the development panels of this study."""
    panel = Path(panel).resolve()
    if panel not in [(LANE.parent / lane / "dev").resolve() for lane in ("seed", "coll")]:
        raise SystemExit("not an opened development panel")
    return panel / "items.json"


def choose(items, count):
    if len(items) < count or count < 2 or len({i["id"] for i in items}) != len(items):
        raise SystemExit("bad item list")
    items = sorted(items, key=lambda i: (len(i["text"]), str(i["id"])))
    return [items[round(k * (len(items) - 1) / (count - 1))] for k in range(count)]


class Clock:
    """Counts the reader processes that were started and times them. The reader itself is not changed."""
    def __init__(self):
        self.calls, self.ns, self.text, self.real = 0, 0, None, v3.ErgtReader.read

    def __enter__(self):
        clock = self

        def read(reader, region, *a, **k):
            t = now()
            try:
                return clock.real(reader, region, *a, **k)
            finally:
                clock.calls, clock.ns, clock.text = clock.calls + 1, clock.ns + now() - t, region.text
        v3.ErgtReader.read = read
        return self

    def __exit__(self, *_):
        v3.ErgtReader.read = self.real


def one(item, world):
    """(row, the result without what describes the run, the reading alone)"""
    with Clock() as c:
        t, error = now(), None
        try:
            r = v3.handle(dict(v=1, op="read", task="kinship_text", text=item["text"], context=dict(genders=item["genders"], question=item["question"]), scope=SCOPE, world=world, timeout=3600))
        except Exception as e:                       # The kind only: a message could quote the text.
            r, error = {}, type(e).__name__
        total = now() - t
    p = r.get("profile") if isinstance(r.get("profile"), dict) else {}
    stored = r.get("stored") or {}
    row = dict(total_ns=total, reader_ns=c.ns, store_ns=total - c.ns, reader_calls=c.calls, error=error, status=r.get("status"), reason=r.get("reason"), refused=not r.get("usable", False), ok=r.get("ok", False),
               profile_requested=p.get("requested"), profile_used=p.get("used"), profile_reason=p.get("reason"), fallback=p.get("fallback"), truncated=c.text is not None and c.text != item["text"], links=len((r.get("reading") or {}).get("bindings", ())), stored=stored.get("imported"), store_status=stored.get("status"),
               answer=(r.get("answer") or {}).get("status"), proposal=(r.get("proposal") or {}).get("status"))
    same = {k: v for k, v in r.items() if k not in ("profile", "profile_note")}
    return dict(row, sha=sha(same)), same, r.get("reading")


def run(panel, folder, out, count):
    raw = allowed(panel).read_bytes()
    chosen, out = choose(json.loads(raw), count), Path(out).resolve()
    if not os.environ.get(ENV):
        raise SystemExit("no reader is configured")
    if out.exists():
        if json.loads(out.read_text().splitlines()[-1]).get("kind") == "end":
            return print("already finished")
        n = 1
        while (gone := out.with_name(out.name + f".part-{n}")).exists():
            n += 1
        out.rename(gone)
    out.parent.mkdir(parents=True, exist_ok=True)
    copies = {a: str(out.with_suffix(f".{a}.sqlite3")) for a in "BC"}
    with open(out, "w", encoding="utf-8", newline="\n") as h:
        def note(**row):
            h.write(json.dumps(row) + "\n")
            h.flush()
        for a, p in copies.items():
            shutil.copyfile(Path(folder) / f"{a}.sqlite3", p)
        note(kind="start", panel_sha256=hashlib.sha256(raw).hexdigest(), items_sha256=sha([[i[k] for k in ("id", "text", "genders", "question")] for i in chosen]), count=count, script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
        try:
            for k, item in enumerate(chosen):
                row, seen = dict(kind="item", k=k, item=sha(str(item["id"]))[:12], characters=len(item["text"]), people=len(item["genders"])), {}
                for a in ("BC" if k % 2 else "CB"):
                    row[a], *seen[a] = one(item, copies[a])
                note(**row, equal=seen["B"][0] == seen["C"][0] and row["B"]["error"] == row["C"]["error"], same_reading=seen["B"][1] == seen["C"][1])
            digest = {}
            for a, p in copies.items():                       # The whole scope afterwards, native code on both files, and the index of C.
                s = Store(p, a == "C", {})
                digest[a] = s.digest(SCOPE, native=True)
                if a == "C":
                    digest["C_index"] = s.digest(SCOPE)
                s.close()
            note(kind="end", stores_equal=len(set(digest.values())) == 1, digest=digest)
        finally:
            for p in copies.values():
                Path(p).unlink(missing_ok=True)


def summary(out, *named):
    at = lambda v, p: round(sorted(v)[-(-p * len(v) // 100) - 1] / 1e9, 3)
    result = {}
    for name, path in (n.split("=", 1) for n in named):
        first, *rows, end = [json.loads(l) for l in open(path, encoding="utf-8")]
        x = result[name] = dict(items=len(rows), items_sha256=first["items_sha256"], script_sha256=first["script_sha256"], rows_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(), equal=sum(r["equal"] for r in rows), same_reading=sum(r["same_reading"] for r in rows), stores_equal=end["stores_equal"], characters=[rows[0]["characters"], rows[-1]["characters"]])
        for a in "BC":
            v = [r[a] for r in rows]
            count = lambda k: {str(s): sum(str(r[k]) == str(s) for r in v) for s in sorted({str(r[k]) for r in v})}
            x[a] = {**{k: dict(p50=at([r[k + "_ns"] for r in v], 50), p95=at([r[k + "_ns"] for r in v], 95), sum=round(sum(r[k + "_ns"] for r in v) / 1e9, 1)) for k in ("reader", "store", "total")},
                    "reader_calls": sum(r["reader_calls"] for r in v), "refused": sum(r["refused"] for r in v), "fallbacks": sum(r["fallback"] is True for r in v), "truncated": sum(r["truncated"] for r in v), "errors": sum(r["error"] is not None for r in v),
                    "links_stored": sum(r["stored"] or 0 for r in v), **{k: count(k) for k in ("reason", "profile_requested", "profile_used", "profile_reason", "answer", "proposal")}}
    Path(out).write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "summary":
        summary(*sys.argv[2:])
    else:
        sys.path.insert(0, str(LANE.parent / "lib"))
        import heavy
        with heavy.slot("scale: reader " + Path(sys.argv[4]).stem, usage=LANE / "runs/USAGE.jsonl"):
            run(*sys.argv[2:5], int((sys.argv + [24])[5]))
