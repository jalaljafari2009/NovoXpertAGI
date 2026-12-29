"""Admission of heavy steps: one at a time on this host, shared by every lane and by Scale. Standard library and Windows calls only.
    with heavy.slot("seed: read main"): ...
The lock is the folder P01/HEAVY.lock, made atomically, with info.json (owner, pid, process start time) inside. Nobody steals it: a lock is only taken over when its process no longer exists, and this is logged.
A descendant process of the holder may enter again (environment variable P01_HEAVY). No time limit anywhere.
python -B heavy.py status"""
import ctypes, json, os, shutil, sys, threading, time
from contextlib import contextmanager
from ctypes import wintypes
from pathlib import Path

P01 = Path(__file__).resolve().parent.parent
LOCK, PAUSE, LOG = P01 / "HEAVY.lock", P01 / "PAUSE", P01 / "HEAVY-LOG.jsonl"
GIB = 2 ** 30
NEED_MEMORY, NEED_DISK, MOST_TREE, LEAST_FREE, KEEP_DISK = 6 * GIB, 12 * GIB, 4 * GIB, 4 * GIB, 10 * GIB
_k = ctypes.WinDLL("kernel32", use_last_error=True)
_p = ctypes.WinDLL("psapi", use_last_error=True)
_k.OpenProcess.restype = wintypes.HANDLE
_k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_k.CloseHandle.argtypes = [wintypes.HANDLE]
_k.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
_k.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
_k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
_k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]


class _Entry(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("usage", wintypes.DWORD), ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t), ("module", wintypes.DWORD), ("threads", wintypes.DWORD), ("parent", wintypes.DWORD), ("base", ctypes.c_long), ("flags", wintypes.DWORD), ("name", ctypes.c_wchar * 260)]


class _Memory(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("load", wintypes.DWORD)] + [(n, ctypes.c_ulonglong) for n in ("total", "free", "a", "b", "c", "d", "e")]


class _Counters(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in ("peak", "now", "a", "b", "c", "d", "pagefile", "peak_pagefile", "private")]


_p.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Counters), wintypes.DWORD]
_k.Process32FirstW.argtypes = _k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Entry)]


def start_time(pid):
    """Creation time of a running process as an integer, 0 when it runs but may not be read, None when there is none."""
    h = _k.OpenProcess(0x1000, False, int(pid))
    if not h:
        return 0 if ctypes.get_last_error() == 5 else None
    try:
        code = wintypes.DWORD()
        if _k.GetExitCodeProcess(h, ctypes.byref(code)) and code.value != 259:
            return None
        t = [wintypes.FILETIME() for _ in range(4)]
        if not _k.GetProcessTimes(h, *map(ctypes.byref, t)):
            return 0
        return (t[0].dwHighDateTime << 32) + t[0].dwLowDateTime
    finally:
        _k.CloseHandle(h)


def free_memory():
    m = _Memory()
    m.size = ctypes.sizeof(m)
    _k.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.free


def tree(pid):
    """This process and all its descendants."""
    snap, parent, e = _k.CreateToolhelp32Snapshot(2, 0), {}, _Entry()
    e.size = ctypes.sizeof(e)
    ok = _k.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        parent[e.pid] = e.parent
        ok = _k.Process32NextW(snap, ctypes.byref(e))
    _k.CloseHandle(snap)
    out, more = {pid}, True
    while more:
        new = {p for p, q in parent.items() if q in out} - out
        out |= new
        more = bool(new)
    return out


def private_bytes(pids):
    total = 0
    for pid in pids:
        h = _k.OpenProcess(0x1000, False, pid)
        if h:
            c = _Counters()
            c.cb = ctypes.sizeof(c)
            if _p.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb):
                total += c.private
            _k.CloseHandle(h)
    return total


def log(**row):
    with open(LOG, "a", encoding="utf-8", newline="\n") as h:
        h.write(json.dumps(dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), **row)) + "\n")


def _info():
    try:
        return json.loads((LOCK / "info.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _abandoned(info):
    """True only when the named process is gone, or its number now belongs to a process with another start time."""
    now = start_time(info["pid"])
    return now is None or now != 0 and info.get("started") not in (None, 0) and now != info["started"]


def paused():
    return PAUSE.exists()


def wait_for_room(name):
    told = False
    while True:
        if shutil.disk_usage(P01).free < NEED_DISK:
            raise SystemExit("Less than 12 GiB of free disk")
        if paused():
            text = PAUSE.read_text(encoding="utf-8") if PAUSE.exists() else ""
            if text.startswith("watcher") and free_memory() >= NEED_MEMORY:          # set by a watcher, the pressure is over
                PAUSE.unlink(missing_ok=True)
                log(event="pause ended", name=name)
                continue
        elif free_memory() >= NEED_MEMORY:
            return
        if not told:
            told = True
            log(event="waiting for memory or pause", name=name, free=free_memory())
        time.sleep(5)


class Watcher(threading.Thread):
    def __init__(self, name):
        super().__init__(daemon=True)
        self.what, self.peak, self.least, self.stop, self.tripped = name, 0, free_memory(), threading.Event(), False

    def look(self):
        used, free = private_bytes(tree(os.getpid())), free_memory()
        self.peak, self.least = max(self.peak, used), min(self.least, free)
        if (used > MOST_TREE or free < LEAST_FREE or shutil.disk_usage(P01).free < KEEP_DISK) and not PAUSE.exists():
            self.tripped = True
            PAUSE.write_text(f"watcher of {self.what}: tree {used}, free {free}", encoding="utf-8")
            log(event="pause set", name=self.what, tree=used, free=free)

    def run(self):
        while not self.stop.wait(5):
            self.look()


@contextmanager
def slot(name, usage=None):
    """usage: a file that also gets the row with seconds and peak memory (default USAGE.jsonl of the bound lane)."""
    if os.environ.get("P01_HEAVY"):
        yield None                                                       # a descendant of the holder
        return
    asked, me = time.time(), dict(owner=name, pid=os.getpid(), started=start_time(os.getpid()), at=time.strftime("%Y-%m-%dT%H:%M:%S"))
    while True:
        wait_for_room(name)
        try:
            os.mkdir(LOCK)
            break
        except FileExistsError:
            info = _info()
            if info and _abandoned(info):
                again = _info()                                          # still the same dead owner
                if again == info:
                    grave = LOCK.with_name(f"HEAVY.dead-{info['pid']}-{os.getpid()}")
                    try:
                        os.rename(LOCK, grave)                           # atomic: only one of several waiters can do this
                    except OSError:
                        continue
                    log(event="lock of a dead process taken over", name=name, dead=info)
                    shutil.rmtree(grave, ignore_errors=True)
                    continue
            time.sleep(3)
        except PermissionError:                                          # the folder is being removed right now
            time.sleep(1)
    (LOCK / "info.json.part").write_text(json.dumps(me), encoding="utf-8")
    os.replace(LOCK / "info.json.part", LOCK / "info.json")
    os.environ["P01_HEAVY"] = name
    began, w = time.time(), Watcher(name)
    w.look()
    w.start()
    failed = True
    try:
        yield w
        failed = False
    finally:
        w.stop.set()
        w.join()
        w.look()
        os.environ.pop("P01_HEAVY", None)
        if _info() == me:
            for _ in range(50):
                try:
                    shutil.rmtree(LOCK)
                    break
                except OSError:
                    time.sleep(.2)
        row = dict(what="slot: " + name, waited=round(began - asked, 1), seconds=round(time.time() - began, 1), peak_tree_mb=round(w.peak / 2 ** 20, 1), least_free_mb=round(w.least / 2 ** 20, 1), failed=failed)
        log(event="done", **row)
        if usage is None and "base" in sys.modules and sys.modules["base"].STATE["lane"]:
            usage = sys.modules["base"].STATE["lane"] / "USAGE.jsonl"
        if usage:
            with open(usage, "a", encoding="utf-8", newline="\n") as h:
                h.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    print(json.dumps(dict(lock=_info(), held=LOCK.exists(), pause=paused(), free_gib=round(free_memory() / GIB, 2), disk_gib=round(shutil.disk_usage(P01).free / GIB, 2))))
