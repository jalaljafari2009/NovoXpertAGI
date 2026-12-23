# SPDX-License-Identifier: MIT
"""Windows only. Make a disposable, slowable Python for the E1 "cancel" phase.

The new folder gets a copy of this interpreter and a path file that puts one shim module
in front of the standard library. The shim logs each worker, waits SECONDS while a file
named "slow" exists, then hands over to the real module. The real worker process itself
is slowed, so ending it cannot leave a second process behind. The extension has no delay
hook. Set novoxpert.pythonPath to the printed path in a disposable test profile only."""
from pathlib import Path
import shutil
import sys

SHIM = r'''# Test-only shim, see tests/editor/make_slow_python.py
import json, os, sys, time
_here = os.path.dirname(os.path.abspath(__file__))
_home = os.path.dirname(_here)
def _log(event):
    with open(os.path.join(_home, "workers.log"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"event": event, "pid": os.getpid(), "ms": int(time.time() * 1000),
                            "slow": _slow, "argv": sys.orig_argv}) + "\n")
_slow = os.path.exists(os.path.join(_home, "slow"))
_log("start")
if _slow:
    time.sleep(SECONDS)
_log("continue")
sys.path.remove(_here)
del sys.modules["sqlite3"]
import sqlite3
'''


def create(folder, seconds):
    if sys.platform != "win32":
        raise SystemExit("Windows only")
    folder = folder.resolve()
    folder.mkdir(exist_ok=False)
    base = Path(sys.base_prefix)
    for item in [base / "python.exe", *base.glob("python3*.dll"), *base.glob("vcruntime*.dll")]:
        shutil.copy2(item, folder / item.name)
    (folder / "shim").mkdir()
    (folder / "shim" / "sqlite3.py").write_text(
        SHIM.replace("SECONDS", repr(seconds)), encoding="utf-8")
    paths = [folder / "shim", base / "DLLs", base / "Lib"]
    (folder / "python{}{}._pth".format(*sys.version_info)).write_text(
        "\n".join(map(str, paths)) + "\n", encoding="utf-8")
    print(folder / "python.exe")


if __name__ == "__main__":
    # Longer than a UI Automation press, shorter than the 6.5-second worker limit.
    create(Path(sys.argv[1]), 4.0)
