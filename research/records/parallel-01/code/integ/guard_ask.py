"""Verifies the snapshot against its manifest, then starts the guarded answering process (ask_integ.py, the corrected copy of Seed's) on a copy. python -B guard_ask.py SNAPSHOT UNIT NX
UNIT holds job.json. The answering process sees job.json and seed.sqlite3 alone."""
import subprocess, sys
sys.dont_write_bytecode = True
import json, os, shutil
from pathlib import Path
SEED = Path(__file__).resolve().parents[2] / "seed/code"
sys.path.insert(0, str(SEED))
import load_seed
snapshot, unit = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
m = load_seed.verify(str(snapshot))                                        # one byte off: refused here
job = json.loads((unit / "job.json").read_text(encoding="utf-8"))
if (m["scope"], m["semantics"]) != (job["scope"], job["semantics"]) or m["eligible_for_durable_writes"] is not False:
    raise SystemExit("The snapshot is not the one this job expects")
shutil.copyfile(snapshot / "seed.sqlite3", unit / "seed.sqlite3")
p = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve().parent / "ask_integ.py"), str(unit)], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", cwd=unit)
if p.returncode:
    raise SystemExit("cold start failed\n" + p.stderr[-2000:])
print(p.stdout.splitlines()[-1])
