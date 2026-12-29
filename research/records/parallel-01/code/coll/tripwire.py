"""First import of every site and of the courier. Files only in the own folder, the Python library and .py files of the code folders; only the own database; no socket, no program.
A tripwire, not a sandbox: refusals are counted, directory listings are not hidden, code in the process could go around it."""
import os, sys
sys.dont_write_bytecode = True
CODE = os.path.dirname(os.path.abspath(__file__))
P01 = os.path.dirname(os.path.dirname(CODE))
KITS = ["<local>", "<local>", "<local>", "<local>", "<local>"]
NX, TOOLS = P01.replace("\\", "/") + "/src/nx", os.path.join(P01, "kit", "NovoXpertAGI-Parallel-01", "tools")
PATHS = [CODE, os.path.join(P01, "lib", "run19"), *KITS, TOOLS, NX]
low = lambda p: os.path.normcase(os.path.abspath(os.fsdecode(p)))
refused = []


def install(folders, bases=(), only=()):
    folders, bases = tuple(low(f) + os.sep for f in folders), {low(b) for b in bases}
    library, code = tuple(low(p) + os.sep for p in {sys.prefix, sys.base_prefix, sys.exec_prefix}), tuple(low(p) + os.sep for p in PATHS)

    def guard(event, args):
        bad = event.startswith(("socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.startfile", "ctypes.dlopen", "urllib."))
        if event in ("open", "sqlite3.connect") and args and not isinstance(args[0], int):
            p = low(args[0])
            mine = p.startswith(folders) and p not in bases and (not only or os.path.basename(os.path.dirname(p)) in only)
            bad = p not in bases if event == "sqlite3.connect" else not (mine or p.startswith(library) or p.startswith(code) and p.endswith((".py", ".pyc")))
        if bad:
            refused.append(event)
            raise PermissionError("not permitted at this site")

    sys.addaudithook(guard)
    sys.path[:0] = [p for p in PATHS if p not in sys.path]


def tried(paths, bases):
    """Planted attempts. [refused, attempted, counted by the hook]"""
    attempts = [lambda p=p: open(p) for p in paths] + [lambda b=b: __import__("sqlite3").connect(b) for b in bases] + [lambda: __import__("socket").socket(), lambda: __import__("subprocess").run([sys.executable, "-V"])]
    before, stopped = len(refused), 0
    for f in attempts:
        try:
            f()
        except PermissionError:
            stopped += 1
    n = len(refused) - before
    del refused[before:]
    return [stopped, len(attempts), n]
