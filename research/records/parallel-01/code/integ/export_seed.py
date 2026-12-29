"""Snapshot of the candidate in the format of the Seed lane, by Seed's own store function and loader. A process of its own, because Seed's `lane` module must not meet Collective's.
python -B export_seed.py JOB.json SNAPSHOT_FOLDER       JOB: scope, receipts [event rows], candidates [rows]. Nothing sealed, no reply term: only what Seed's own events hold."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
P01 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(P01 / "seed/code"))
import json, shutil
import build_seed as B                                                     # imported unchanged; only its module variable SCOPE is pointed to this run's scope
import load_seed

job, folder = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2])
if not str(job["scope"]).startswith("kinship_text/p01-integ"):
    raise SystemExit("Another scope")
folder.mkdir(parents=True)
B.SCOPE = job["scope"]
xs = [dict(x, kind="receipt") for x in job["receipts"]]
for c in job["candidates"]:
    a, b = B.L.slots[c["slot"]][0]
    xs.append(dict(kind="candidate", episode=c["episode"], event=f"{c['episode']}/{B.rid(c['slot'])}", rid=B.rid(c["slot"]), first=a, second=b, value=c["value"], roots=sorted(c["roots"]), source_revision=1))
done = B.fill(folder / "seed.sqlite3", xs)
shutil.copyfile(P01 / "seed/code/load_seed.py", folder / "load_seed.py")
(folder / "events.jsonl").write_text("".join(json.dumps({k: v for k, v in x.items() if k not in ("first", "second", "value")}) + "\n" for x in xs), encoding="utf-8", newline="\n")
files = {p.name: dict(sha256=load_seed.sha(p), bytes=p.stat().st_size) for p in sorted(folder.iterdir())}
(folder / "MANIFEST.json").write_text(json.dumps(dict(name="integ-candidate", title="Candidate snapshot of the integrated milestone, one verification origin", classification="synthetic-quarantine", scope=job["scope"], semantics=B.SEMANTICS, episodes=1, eligible_for_durable_writes=False, files=files), indent=1), encoding="utf-8")
load_seed.verify(str(folder))
live = B.live(folder / "seed.sqlite3")
print(json.dumps(dict(outcomes=dict(done), semantics=B.SEMANTICS, rules={r: dict(state=x["state"], roots=x["roots"], supports=x["live_supports"]) for r, x in live.items()})))
