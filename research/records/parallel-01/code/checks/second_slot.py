"""A second admission slot for LIGHT steps, opened by the coordinator on 29 Dec after the owner gave this study more processor time and memory.
lib/heavy.py is imported unchanged; only this process uses another lock folder and another start line for free memory.
    python -B second_slot.py NAME LANE_FOLDER PEAK_MB_EXPECTED -- COMMAND...
Rules: expected process tree at most 700 MB, no torch reader, no Scale store of 100,000. One light step at a time beside the one heavy step.
Start only with 5 GiB of free memory and no PAUSE; the watcher of heavy.py sets PAUSE below 4 GiB as before. The command inherits P01_HEAVY, KINTYPE its own slots pass."""
import os, subprocess, sys, time
from pathlib import Path
P01 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(P01 / "lib"))
import heavy

name, lane, peak, sep, command = sys.argv[1], Path(sys.argv[2]).resolve(), int(sys.argv[3]), sys.argv[4], sys.argv[5:]
if sep != "--" or not command or peak > 700:
    raise SystemExit("usage, or not a light step")
heavy.LOCK = P01 / "HEAVY-2.lock"
heavy.NEED_MEMORY = 5 * heavy.GIB
wait = heavy.wait_for_room


def patient(n):                                   # two waiters may remove PAUSE at once; same wait again
    while True:
        try:
            return wait(n)
        except PermissionError as e:
            if Path(e.filename or "").name != "PAUSE":
                raise
            time.sleep(1)


heavy.wait_for_room = patient
code = 1
with heavy.slot("second: " + name, lane / "USAGE.jsonl") as w:
    code = subprocess.run(command, stdin=subprocess.DEVNULL).returncode
sys.exit(code)
