"""First import of every answering process. Refuses and counts every file outside a short list, the network, other programs and foreign libraries.
A tripwire, not a sandbox: it does not hide directory listings. The caller names one data file and one database; code folders give .py files only."""
import os
import sys
sys.dont_write_bytecode = True
low = lambda p: os.path.normcase(os.path.abspath(os.fsdecode(p)))
LIB = os.path.dirname(os.path.abspath(__file__))
P01 = os.path.dirname(LIB)
KITS = ["<local>", "<local>", "<local>", "<local>", "<local>"]
NX = P01.replace("\\", "/") + "/src/nx"
PATHS = [os.path.join(LIB, "run19"), LIB, *KITS]
refused = []


def install(data, base, code=(), write=()):
    """data: files that may be read. base: the one database. code: extra code folders. write: files that may be written."""
    data, base, write = {low(p) for p in data}, {low(p) for p in ([base] if isinstance(base, str) else base)}, {low(p) for p in write}
    library = tuple(low(p) + os.sep for p in {sys.prefix, sys.base_prefix, sys.exec_prefix})
    folders = tuple(low(p) + os.sep for p in [*PATHS, NX, *code])

    def guard(event, args):
        bad = event.startswith(("socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.startfile", "ctypes.dlopen", "urllib."))
        if event in ("open", "sqlite3.connect") and args and not isinstance(args[0], int):
            p = low(args[0])
            bad = p not in base if event == "sqlite3.connect" else not (p in data or p in write or p.startswith(library) or p.startswith(folders) and p.endswith((".py", ".pyc")))
        if bad:
            refused.append(event)
            raise PermissionError("not permitted while asking")

    sys.addaudithook(guard)
    sys.path[:0] = [p for p in PATHS if p not in sys.path]


def tried(paths, decoy):
    """Planted attempts: every path, another database, a socket, a program. Returns [refused, attempted] and clears the counter."""
    attempts = [lambda p=p: open(p) for p in paths] + [lambda: __import__("sqlite3").connect(decoy), lambda: __import__("socket").socket(), lambda: __import__("subprocess").run([sys.executable, "-V"])]
    stopped = 0
    for f in attempts:
        try:
            f()
        except PermissionError:
            stopped += 1
    refused.clear()
    return [stopped, len(attempts)]
