"""The frozen mechanics for the two unfinished real base cases at the same time, one process each. Nothing of drive_mech.py is changed; a process only skips the other cases.
python -B mech_two.py            both       python -B mech_two.py one NAME"""
import subprocess, sys
from pathlib import Path
RUN = Path(__file__).resolve().parent
LANE = RUN.parent
if sys.argv[1:2] == ["one"]:
    sys.path.insert(0, str(LANE / "code"))
    import drive_mech as M
    every, name = M.real, sys.argv[2]
    M.real = lambda: (x for x in every() if x[0] == name)
    M.main("real", LANE / "mech")
else:
    ps = [subprocess.Popen([sys.executable, "-B", __file__, "one", n], stdin=subprocess.DEVNULL, stdout=open(LANE / f"logs/mech-{n}.txt", "a"), stderr=subprocess.STDOUT) for n in ("real-1", "real-2")]
    sys.exit(max(abs(p.wait()) for p in ps))
