"""Repeats the library's wait when another waiter removes P01/PAUSE at the same moment (WinError 32 on that file). The library file stays unchanged; its memory, disk and lock rules are those of the same function, called again from its start.
import patience                         protects heavy.slot in this process
python -B patience.py SCRIPT ARGS...    runs a library script under the same protection"""
import runpy, sys, time
sys.dont_write_bytecode = True
from pathlib import Path
_lib = str(Path(__file__).resolve().parent.parent.parent / "lib")
if _lib not in sys.path:
    sys.path.insert(0, _lib)
import heavy

if not hasattr(heavy.wait_for_room, "inner"):
    def wait_for_room(name):
        while True:
            try:
                return wait_for_room.inner(name)
            except PermissionError as e:
                if e.winerror != 32 or not e.filename or Path(e.filename) != heavy.PAUSE:
                    raise
                heavy.log(event="wait repeated after a collision on PAUSE", name=name)
                time.sleep(1)
    wait_for_room.inner = heavy.wait_for_room
    heavy.wait_for_room = wait_for_room

if __name__ == "__main__":
    script = Path(sys.argv[1]).resolve()
    sys.argv = [str(script), *sys.argv[2:]]
    sys.path[0] = str(script.parent)
    runpy.run_path(str(script), run_name="__main__")
