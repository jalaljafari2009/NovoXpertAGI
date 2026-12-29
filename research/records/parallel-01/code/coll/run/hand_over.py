"""Ready records of the frozen site code for the integration lane. Research adapter, synthetic quarantine, no durable writes."""
import sys
sys.path.insert(0, "<local>")
import ready
from pathlib import Path
LANE = Path("<local>")
for n in ("node", "packet", "courier", "tripwire", "procs", "reference"):
    r = ready.publish("integ", "collective-01", "coll", n, LANE / f"code/{n}.py", inputs=[LANE / "FROZEN.json"], validated=True)
    ready.verify(Path("<local>") / f"coll.{n}.py.ready.json" if False else next(Path("<local>").glob(f"coll.{n}.py.ready.json")), "collective-01")
    print(r["file"], r["sha256"][:16])
