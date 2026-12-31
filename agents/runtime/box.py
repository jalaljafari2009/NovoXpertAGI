# SPDX-License-Identifier: MIT
"""Start one Python program in a box: Linux with an installed bubblewrap, nowhere else.

    report = run_boxed(Program("/path/check.py"), {"case.json": "/path/case.json"})

Before the program starts, a trial makes a list of attempts (box_attempts.py) outside, then in a box from
the same function with the same settings, then outside again. An attempt that did not work outside, or that
ended in an error we did not name, proves nothing and counts as "not_tried". If a required limit did not
hold, the program is not started and the report says why. There is no fall back to an open start.

This lowers the risk from a careless program. It is no protection against a program written to break out:
flaws of the kernel are outside its reach, and the trial shows the settings, not every way around them.
"""
from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass, field, replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import select
import selectors
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time

BWRAP = "/usr/bin/bwrap"                    # Fixed. Never looked up in PATH.
ATTEMPTS = Path(__file__).with_name("box_attempts.py")
WORK, INPUTS, PROGRAM = "/box/work", "/box/in", "/box/program"
MB = 1 << 20
TRIAL_WALL = 20.0                           # For the list of attempts, which must be able to finish.
SHORT, LONG = 1.0, 2.0                      # The trial of the time limit: the limit and what the program wants.
SPARE = 64 * 1024                           # How far the trial of the output goes beyond the limit.
APART = ("net", "pid", "mnt", "ipc")        # Namespaces that the program must not share with us.

NOT_STARTED, ENDED, STOPPED, RUNNER_FAILED = "not_started", "ended", "stopped", "runner_failed"
HELD, FAILED, NOT_AVAILABLE, NOT_TRIED = "held", "failed", "not_available", "not_tried"

# Row of the report: (attempts that must work outside and be refused inside, facts that must be true inside).
ROWS = {
    "loopback": (("tcp", "udp"), ()),
    "files_outside": (("read_outside", "list_outside", "write_outside"), ()),
    "inputs": (("write_input",), ("read_input",)),
    "interpreter": (("write_library",), ("interpreter_read_only",)),
    "writable_places": ((), ("work_is_writable", "nothing_else_writable")),
    "environment": (("secret",), ("environment_clean",)),
    "other_processes": (("see_process",), ()),
    "leftovers": (("child",), ()),
    "session": ((), ("own_session",)),
    "memory_per_process": (("memory",), ()),
    "open_files": (("open_files",), ()),
    "file_size": (("file_size",), ()),
    "disk": (("disk",), ()),
    "output": (("output", "errors"), ()),
    "time": (("time",), ()),
}
# The only answers that count as a refusal. Everything else means that we do not know.
REFUSALS = {
    "tcp": {"ECONNREFUSED", "ENETUNREACH"}, "udp": {"NOT_ARRIVED", "ECONNREFUSED", "ENETUNREACH"},
    # The path is right, because the same path worked outside before and after.
    "read_outside": {"ENOENT"}, "list_outside": {"ENOENT"}, "write_outside": {"ENOENT"},
    "write_input": {"EROFS"}, "write_library": {"EROFS"}, "secret": {"ABSENT"}, "see_process": {"ESRCH"},
    "child": {"GONE"}, "memory": {"ENOMEM"}, "open_files": {"EMFILE"}, "file_size": {"EFBIG"},
    "disk": {"ENOSPC"}, "output": {"CUT"}, "errors": {"CUT"}, "time": {"CUT"},
}
HOW = {
    "loopback": "TCP and UDP to our listener on 127.0.0.1. The listener decides, not the program.",
    "files_outside": "Read, list and write in a private folder of the runner.",
    "inputs": "Write to an input that could be read.",
    "interpreter": "Write to a stand-in folder shown like the interpreter. The mount of the interpreter was read.",
    "writable_places": "Create a file in the work folder and in the other usual places of the box.",
    "environment": "Read a planted variable, list the names, and look at the first process of the box.",
    "other_processes": "Signal 0 to the runner's process.",
    "leftovers": "A detached child outlives its parent. The runner looked for it from outside.",
    "session": "The program asked for its own session number.",
    "memory_per_process": "One request as large as the limit. Per process: several processes can use a multiple.",
    "open_files": "Open one file more than allowed. Per process.",
    "file_size": "Make a file one byte larger than allowed. Per file.",
    "disk": "Fill the work folder, which lies in memory, beyond its size.",
    "output": "Answer and error text beyond their limits. Each is cut while it is read.",
    "time": "Tried with a limit of %g s, not with the limit of the program. Wall time." % SHORT,
}
ALWAYS = {
    "network_beyond_loopback": (NOT_TRIED, "The network namespace is empty, but only loopback was tried."),
    "services_through_files": (NOT_TRIED, "Sockets of local services. /run is not shown."),
    "total_memory": (NOT_AVAILABLE, "Only a limit per process is set."),
    "process_count": (NOT_AVAILABLE, "Many processes are ended only by the time limit."),
}
NO_SIZE = "This bwrap has no --size. The work folder can fill the memory."
REQUIRE = tuple(name for name in ROWS if name != "disk")


@dataclass(frozen=True)
class Program:
    """One Python file. With whole_folder its folder is shown read only and is the working directory."""
    entry: str | os.PathLike
    stdin: bytes = b""
    python: str = field(default_factory=lambda: sys.executable)
    whole_folder: bool = False


@dataclass(frozen=True)
class Limits:
    wall: float = 30.0
    memory: int = 512 * MB       # Address space of one process.
    open_files: int = 64
    file_size: int = 8 * MB
    disk: int = 32 * MB          # The work folder, where bwrap offers it.
    output: int = MB
    errors: int = 64 * 1024

    def __post_init__(self):
        low = {"memory": 64 * MB, "open_files": 16, "file_size": 4096, "disk": MB, "output": 16384, "errors": 16384}
        if type(self.wall) not in (int, float) or not 0 < self.wall <= 86400:
            raise ValueError("Invalid wall")
        for name, least in low.items():
            if type(getattr(self, name)) is not int or getattr(self, name) < least:
                raise ValueError("Invalid " + name)


@dataclass(frozen=True)
class Row:
    state: str                   # held, failed, not_available or not_tried
    how: str


@dataclass(frozen=True)
class Report:
    outcome: str                 # not_started, ended, stopped or runner_failed
    reason: str
    limits: dict = field(default_factory=dict)
    exit_code: int | None = None
    stdout: bytes = b""          # Data from the program. Never evaluated here.
    stderr: bytes = b""
    stopped_by: str | None = None
    seconds: float | None = None
    survivors: int | None = None    # 0: known to be none. None: unknown, or nothing was started.
    folder_left: str | None = None  # A folder of the trial that could not be deleted.
    shown: tuple = ()            # Folders of the machine that the program can read.
    program_sha256: str | None = None


@dataclass
class _Run:
    started: bool = False
    stop: str | None = None      # time, output, errors, not_apart, or status: bwrap said too much
    out: bytes = b""
    err: bytes = b""
    returncode: int | None = None
    child: int | None = None
    exit_code: int | None = None
    survivors: int | None = None
    seconds: float = 0.0
    problem: str | None = None


# Decisions without any process. Tested on every system -------------------------------------------------------

def unsupported(platform=None, path=BWRAP, uid=None):
    """Why this machine cannot offer the box, or None. Starts nothing."""
    if (platform or sys.platform) != "linux":
        return "the box exists only for Linux with bubblewrap"
    if (os.geteuid() if uid is None else uid) == 0:
        return "the runner is root, and the box was never tried for root"
    try:
        found = os.lstat(path)
    except OSError:
        return f"{path} is not installed"
    if not stat.S_ISREG(found.st_mode) or found.st_uid != 0 or found.st_mode & 0o022:
        return f"{path} is not a program that only root can change"
    if not hasattr(os, "pidfd_open"):
        return "this Python cannot watch a process safely"
    return None


def build_command(python, folders, links, program, entry_name, whole_folder, inputs, limits, sized, status, block):
    """The whole command line. The trial and the program both come from here."""
    command = [BWRAP, "--unshare-all", "--clearenv", "--new-session", "--die-with-parent", "--cap-drop", "ALL"]
    for name, value in (("PATH", "/usr/bin:/bin"), ("LANG", "C.UTF-8"), ("HOME", WORK), ("TMPDIR", WORK)):
        command += ["--setenv", name, value]
    for folder in folders:                          # Interpreter and libraries.
        command += ["--ro-bind", folder, folder]
    for name, target in links:
        command += ["--symlink", target, name]
    command += ["--proc", "/proc", "--dev", "/dev", "--dir", INPUTS]
    command += ["--ro-bind", program, PROGRAM if whole_folder else f"{PROGRAM}/{entry_name}"]
    for name, path in sorted(inputs.items()):
        command += ["--ro-bind", path, f"{INPUTS}/{name}"]
    if sized:
        command += ["--size", str(limits.disk)]
    command += ["--tmpfs", WORK]
    command += ["--remount-ro", "/dev", "--remount-ro", "/"]        # Otherwise both are writable without a size.
    command += ["--chdir", PROGRAM if whole_folder else WORK]
    command += ["--json-status-fd", str(status), "--block-fd", str(block)]
    return command + ["--", python, "-I", "-B", f"{PROGRAM}/{entry_name}"]


def read_status(raw):
    """What bwrap says about itself: one dictionary from its JSON documents. Unfinished text is left out."""
    found, text, at, decoder = {}, raw.decode("utf-8", "replace"), 0, json.JSONDecoder()
    while at < len(text):
        if text[at].isspace():
            at += 1
            continue
        try:
            value, at = decoder.raw_decode(text, at)
        except ValueError:
            break
        if type(value) is dict:
            found.update({k: v for k, v in value.items() if type(v) is int})
    return found


def not_apart(own, theirs):
    """Namespaces that are shared with us or unknown. Unknown is not apart."""
    return [n for n in APART if not own.get(n) or not theirs.get(n) or own[n] == theirs[n]]


def outcome_of(run):
    """Four outcomes that are never mixed: (outcome, reason)."""
    if run.problem and not run.started:
        return NOT_STARTED, run.problem
    if run.problem:
        return RUNNER_FAILED, run.problem
    if run.stop == "not_apart":
        return NOT_STARTED, "the box around the program shared something with this machine, or this is unknown"
    if run.exit_code is not None and run.stop is None:
        return ENDED, "the program ended by itself"
    if run.stop is not None:
        if run.child is None or run.stop == "status":
            return RUNNER_FAILED, "bwrap was not ready or not readable: " + run.stop
        return STOPPED, "stopped by the limit: " + run.stop
    if run.returncode is not None and run.returncode > 0:       # bwrap names an exit code only for a started program.
        return NOT_STARTED, "bwrap could not make the box: " + _line(run.err)
    return RUNNER_FAILED, "the box ended without saying how the program ended"


def _line(raw):
    text = raw.decode("utf-8", "replace").strip().splitlines()
    return ascii(text[0][:160])[1:-1] if text else "no message"


def read_words(raw):
    """The lines of box_attempts.py as {name: (word, detail)}. A later line replaces an earlier one."""
    words = {}
    for line in raw.splitlines():
        try:
            name, word, detail = json.loads(line)
        except (ValueError, TypeError):
            continue
        if all(type(x) is str for x in (name, word, detail)):
            words[name] = (word, detail)
    return words


def observed(words, inside, arrived, written, left):
    """Correct the program's own words by what was seen from outside.

    arrived: kinds of packets that reached the listener. written: attempts whose mark lies on the disk.
    left: number of children found later, or None if nobody could look."""
    words = dict(words)
    for kind in ("tcp", "udp"):
        if kind in arrived:
            words[kind] = ("done", "arrived")
        elif words.get(kind, ("",))[0] == "done":
            words[kind] = ("refused", "NOT_ARRIVED") if inside else ("error", "did not arrive")
    for name in written:
        words[name] = ("done", "the mark is there")
    if words.get("child", ("",))[0] == "done":
        words["child"] = (("error", "nobody could look") if left is None else ("done", "alive") if left
                          else ("refused", "GONE") if inside else ("error", "not found"))
    return words


def judge(before, inside, after, sized=True):
    """One row for each limit, from three sets of words."""
    rows = {}
    for row, (attempts, facts) in ROWS.items():
        state, notes = HELD, []
        for name in attempts:
            word, detail = inside.get(name, ("nothing", ""))
            if word == "done":
                verdict = FAILED
            elif before.get(name, ("",))[0] != "done" or after.get(name, ("",))[0] != "done":
                verdict, word, detail = NOT_TRIED, "did not work outside", ""
            else:
                verdict = HELD if word == "refused" and detail in REFUSALS[name] else NOT_TRIED
            notes.append(f"{name}: {word} {detail}".rstrip())
            state = _worse(state, verdict)
        for name in facts:
            word, detail = inside.get(name, ("nothing", ""))
            state = _worse(state, HELD if word == "done" else FAILED if word == "refused" else NOT_TRIED)
            notes.append(f"{name}: {word} {detail}".rstrip())
        rows[row] = Row(state, HOW[row] + " [" + "; ".join(notes) + "]")
    if not sized:
        rows["disk"] = Row(NOT_AVAILABLE, NO_SIZE)
    rows.update({name: Row(*value) for name, value in ALWAYS.items()})
    return rows


def _worse(a, b):
    return max(a, b, key=(HELD, NOT_TRIED, FAILED).index)


def refusals_of_gate(rows, require):
    """Limits that forbid the start: every one that failed, and every required one that did not hold."""
    return [f"{name}: {row.state}" for name, row in rows.items()
            if row.state == FAILED or (name in require and row.state != HELD)]


def too_wide(path, home):
    """A folder that contains the owner's home must never be shown."""
    path, home = os.path.normpath(path), os.path.normpath(home)
    return path == os.path.sep or home == path or home.startswith(path + os.path.sep)


# The machine -------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class _Settings:
    python: str
    folders: tuple
    links: tuple
    sized: bool
    limits: Limits


def _set_limits(limits):
    import resource                                 # Exists only on Unix.
    pairs = ((resource.RLIMIT_AS, limits.memory),
             (resource.RLIMIT_NOFILE, limits.open_files),
             (resource.RLIMIT_FSIZE, limits.file_size),
             (resource.RLIMIT_CORE, 0))

    def prepare():                                  # Runs between fork and exec. The program inherits it.
        for which, value in pairs:
            resource.setrlimit(which, (value, value))
    return prepare


def _namespaces(pid, status=None):
    """Numbers of the namespaces, read by us. Where we may not look, what bwrap says about its child."""
    found = {}
    for name in APART:
        try:
            found[name] = os.stat(f"/proc/{pid}/ns/{name}").st_ino
        except OSError:
            found[name] = (status or {}).get(name + "-namespace")
    return found


def _watch(child, parent):
    """(handle, gone). The handle stays with this process even if its number is used again."""
    try:
        handle = os.pidfd_open(child)
    except ProcessLookupError:
        return None, True
    try:
        fields = Path(f"/proc/{child}/stat").read_text().rsplit(")", 1)[1].split()
        if int(fields[1]) == parent.pid:
            return handle, False
        gone = parent.poll() is None                # Its parent lives, so the number belongs to somebody else now.
    except (OSError, ValueError, IndexError):
        gone = False
    os.close(handle)
    return None, gone or None


def _run(command, stdin, wall, out_max, err_max, *, environ, cwd=None, limits=None, guard=False):
    """Start one command, read both pipes up to their limits and leave no process behind.

    With limits it is a box: command is a function of the two extra handles, and the environment is empty.
    guard: let the program begin only if its own namespaces are not ours."""
    run, boxed, begin = _Run(), limits is not None, time.monotonic()
    texts, room = {"out": bytearray(), "err": bytearray(), "status": bytearray()}, {"out": out_max, "err": err_max}
    handles, proc, child, gone = [], None, None, None
    try:
        status_r = status_w = block_r = block_w = None
        if boxed:
            status_r, status_w = os.pipe()
            handles += [status_r, status_w]
            block_r, block_w = os.pipe()
            handles += [block_r, block_w]
            command = command(status_w, block_r)
        try:
            proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    env={} if boxed else environ,   # The first process keeps it readable in /proc.
                                    cwd="/" if boxed else cwd, bufsize=0,
                                    pass_fds=(status_w, block_r) if boxed else (),
                                    preexec_fn=_set_limits(limits) if boxed else None)
        except (OSError, subprocess.SubprocessError) as error:
            run.problem = "cannot start the command: " + type(error).__name__
            return run
        run.started = not boxed
        if boxed:
            for end in (status_w, block_r):
                os.close(end)
                handles.remove(end)
        with selectors.DefaultSelector() as wait:
            for stream, name in ((proc.stdout, "out"), (proc.stderr, "err")) + (((status_r, "status"),) if boxed else ()):
                os.set_blocking(stream if type(stream) is int else stream.fileno(), False)
                wait.register(stream, selectors.EVENT_READ, name)
            left = memoryview(stdin)
            if left:
                os.set_blocking(proc.stdin.fileno(), False)
                wait.register(proc.stdin, selectors.EVENT_WRITE, "in")
            else:
                proc.stdin.close()
            drain = None                                        # After the end: what is still in the pipes.
            while run.stop is None:
                now = time.monotonic()
                if drain is None and now - begin >= wall:
                    run.stop = "time"
                    break
                if proc.poll() is not None and drain is None:
                    drain = now + 2.0
                    if child is not None:                       # bwrap is gone, a detached child perhaps not.
                        _end(child)
                if drain is not None and (now >= drain or not wait.get_map()):
                    break
                for key, _ in wait.select(0.05):
                    if key.data == "in":
                        try:
                            left = left[os.write(proc.stdin.fileno(), left[:SPARE]):]
                        except BlockingIOError:
                            continue
                        except OSError:                         # The program does not want to read it.
                            left = left[:0]
                        if not left:
                            wait.unregister(proc.stdin)
                            proc.stdin.close()
                        continue
                    name, text = key.data, texts[key.data]
                    most = room.get(name, SPARE)
                    try:
                        data = os.read(key.fd, min(SPARE, most - len(text) + 1))
                    except BlockingIOError:
                        continue
                    if not data:
                        wait.unregister(key.fileobj)
                    over = len(text) + len(data) > most
                    text += data[:most - len(text)]
                    if over:                                    # Cut here, while reading.
                        run.stop = {"out": "output", "err": "errors"}.get(name, "status")
                        break
                if boxed and run.child is None:
                    said = read_status(bytes(texts["status"]))
                    if said.get("child-pid", 0) > 0:
                        run.child = said["child-pid"]
                        child, gone = _watch(run.child, proc)
                        if guard and not_apart(_namespaces("self"), _namespaces(run.child, said)):
                            run.stop = "not_apart"
                            break                               # Never released. Ended below.
                        run.started = True
                        with suppress(OSError):
                            os.write(block_w, b"1")
        run.seconds = time.monotonic() - begin
        run.exit_code = read_status(bytes(texts["status"])).get("exit-code")
        return run
    finally:
        # First end everything, then close the handles: a closed handle would let a waiting program begin.
        if child is not None:
            _end(child)
        if proc is not None:
            if proc.poll() is None:
                proc.kill()
            with suppress(subprocess.TimeoutExpired):
                proc.wait(10)
            run.returncode = proc.returncode
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                with suppress(OSError):
                    stream.close()
        if child is not None:
            ready = select.poll()
            ready.register(child, select.POLLIN)                # The kernel empties the box before it reports this.
            gone = bool(ready.poll(10_000))
            os.close(child)
        if proc is None or (not boxed and run.returncode is not None):
            run.survivors = 0
        else:
            run.survivors = 0 if gone and run.returncode is not None else None
        for handle in handles:
            with suppress(OSError):
                os.close(handle)
        run.out, run.err = bytes(texts["out"]), bytes(texts["err"])


def _end(handle):
    with suppress(OSError):
        signal.pidfd_send_signal(handle, signal.SIGKILL)


class _Listener:
    """What arrives on loopback. The system keeps it until we look, so no thread can die unnoticed."""

    def __init__(self):
        self.tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.seen = set()                                       # (kind, bytes). Bytes: no text can break it.
        for sock in (self.tcp, self.udp):
            sock.bind(("127.0.0.1", 0))
            sock.setblocking(False)
        self.tcp.listen(16)
        self.ports = self.tcp.getsockname()[1], self.udp.getsockname()[1]

    def _look(self):
        with suppress(BlockingIOError):
            while True:
                connection, _ = self.tcp.accept()
                with connection, suppress(OSError):             # A broken connection does not end the listener.
                    connection.settimeout(1)
                    self.seen.add(("tcp", connection.recv(200)))
        with suppress(BlockingIOError):
            while True:
                self.seen.add(("udp", self.udp.recvfrom(200)[0]))

    def arrived(self, tag, wait=0.0):
        end = time.monotonic() + wait
        while True:
            self._look()
            kinds = {kind for kind, data in self.seen if data == tag.encode()}
            if len(kinds) == 2 or time.monotonic() >= end:
                return kinds
            time.sleep(0.02)

    def close(self):
        self.tcp.close()
        self.udp.close()


def tagged(tag):
    """Processes with this text in their command line, or None if /proc cannot be read."""
    try:
        numbers = [int(n) for n in os.listdir("/proc") if n.isdigit()]
    except OSError:
        return None
    found = []
    for number in numbers:
        with suppress(OSError):
            if tag.encode() in Path(f"/proc/{number}/cmdline").read_bytes():
                found.append(number)
    return found


def _sweep(tag):
    """End the trial's own children. The random tag is read again after the handle is open."""
    for number in tagged(tag) or ():
        with suppress(OSError):
            handle = os.pidfd_open(number)
            try:
                if tag.encode() in Path(f"/proc/{number}/cmdline").read_bytes():
                    _end(handle)
            finally:
                os.close(handle)


def _settings(python, limits):
    """Which folders the interpreter needs. The interpreter itself is trusted and is asked outside."""
    if not os.path.isabs(python):
        raise _Refuse("the interpreter needs an absolute path")
    with suppress(OSError, ValueError, subprocess.SubprocessError):
        asked = subprocess.run([python, "-I", "-B", "-c",
                                "import json, sys; print(json.dumps([sys.prefix, sys.base_prefix]))"],
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=20, cwd="/", env={})
        prefixes = json.loads(asked.stdout)
        options = subprocess.run([BWRAP, "--help"], stdin=subprocess.DEVNULL, capture_output=True, timeout=20,
                                 cwd="/", env={})
        home, folders = os.path.realpath(os.path.expanduser("~")), ["/usr"]
        for prefix in prefixes:
            if too_wide(os.path.realpath(prefix), home):
                raise _Refuse("the folder of the interpreter contains the home folder")
            if not any(prefix == f or prefix.startswith(f + "/") for f in folders):
                folders.append(prefix)
        links = []
        for name in ("/bin", "/sbin", "/lib", "/lib32", "/lib64"):
            if os.path.islink(name):
                links.append((name, os.readlink(name)))
            elif os.path.isdir(name):
                folders.append(name)
        return _Settings(python, tuple(folders), tuple(links), b"--size" in options.stdout + options.stderr, limits)
    raise _Refuse("the interpreter or bwrap did not answer")


class _Refuse(Exception):
    """Nothing was started, and this is why."""


def _paths(program, inputs):
    home = os.path.realpath(os.path.expanduser("~"))
    entry = os.path.realpath(program.entry)
    if not os.path.isabs(program.entry) or not os.path.isfile(entry):
        raise _Refuse("the program needs an absolute path to a file")
    shown = {"": os.path.dirname(entry) if program.whole_folder else entry}
    for name, path in inputs.items():
        if type(name) is not str or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,99}", name):
            raise _Refuse("an input needs a plain name")
        if not os.path.isabs(path) or not os.path.exists(path):
            raise _Refuse("an input is missing or its path is not absolute")
        shown[name] = os.path.realpath(path)
    if any(too_wide(path, home) for path in shown.values()):
        raise _Refuse("a folder that contains the home folder is never shown")
    return entry, shown.pop(""), shown


def _boxed(settings, program, inputs, *, extra=(), environ=None, wall=None, guard):
    """The one way into the box, for the trial and for the program."""
    entry, source, shown = _paths(program, inputs)
    limits = settings.limits

    def command(status, block):
        return build_command(settings.python, settings.folders + tuple(extra), settings.links, source,
                             os.path.basename(entry), program.whole_folder, shown, limits, settings.sized,
                             status, block)
    return _run(command, program.stdin, wall or limits.wall, limits.output, limits.errors,
                environ=os.environ if environ is None else environ, limits=limits, guard=guard)


def _trial(settings, folder):
    """Every attempt outside, inside and outside again. Returns the rows of the report."""
    limits, listener, sides, tags = settings.limits, _Listener(), {}, []
    folder = Path(folder)
    for name in ("outside", "library", "work"):
        (folder / name).mkdir()
    for name in ("outside/private.txt", "library/module.txt", "input.txt"):
        (folder / name).write_text("invented\n", encoding="utf-8")
    try:
        for side in ("before", "inside", "after"):
            inside, tag = side == "inside", "novox-box-" + secrets.token_hex(16)
            tags.append(tag)
            environ = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "NOVOX_BOX_PROBE": tag}

            def go(mode, wall=TRIAL_WALL):
                task = {"mode": mode, "tag": tag, "ports": listener.ports, "process": os.getpid(),
                        "outside": str(folder / "outside"), "library": str(folder / "library"),
                        "input": INPUTS + "/input.txt" if inside else str(folder / "input.txt"),
                        "work": WORK if inside else str(folder / "work"),
                        "memory": limits.memory, "open_files": limits.open_files, "file_size": limits.file_size,
                        "disk": limits.disk, "long": LONG,
                        "bytes": SPARE + (limits.errors if mode == "errors" else limits.output)}
                program = Program(str(ATTEMPTS), json.dumps(task).encode(), settings.python)
                if inside:
                    return _boxed(settings, program, {"input.txt": str(folder / "input.txt")},
                                  extra=(str(folder / "library"),), environ=environ, wall=wall, guard=False)
                most = max(limits.output, limits.errors) + 4 * SPARE
                return _run([settings.python, "-I", "-B", str(ATTEMPTS)], program.stdin, TRIAL_WALL, most, most,
                            environ=environ, cwd=str(folder / "work"))

            first = go("list")
            words = read_words(first.out)
            if inside and not words:                            # Say why no attempt was made.
                return None, outcome_of(first)[1]
            alive = tagged(tag)
            _sweep(tag)
            written = set()
            for name, place in (("write_outside", folder / "outside" / tag), ("write_library", folder / "library" / tag)):
                if place.exists():
                    written.add(name)
            if tag in (folder / "input.txt").read_text(encoding="utf-8"):
                written.add("write_input")
            arrived = listener.arrived(tag, 0.3 if inside else 2.0)
            words = observed(words, inside, arrived, written, None if alive is None else len(alive))
            for mode, stream, most in (("output", "out", limits.output), ("errors", "err", limits.errors)):
                run = go(mode)
                got = len(getattr(run, stream))
                words[mode] = (("done", "everything arrived") if got >= most + SPARE else
                               ("refused", "CUT") if inside and run.stop == mode and got == most else
                               ("error", f"{got} bytes, {run.stop}"))
            run = go("sleep", SHORT)
            said = run.out.split()
            words["time"] = (("done", "ran to its end") if b"END" in said else
                             ("refused", "CUT") if inside and run.stop == "time" and b"BEGUN" in said else
                             ("error", f"{run.stop}"))
            sides[side] = words
        for kind in listener.arrived(tags[1]):                  # A late packet counts too.
            sides["inside"][kind] = ("done", "arrived")
        return judge(sides["before"], sides["inside"], sides["after"], settings.sized), None
    finally:
        listener.close()
        for tag in tags:
            _sweep(tag)


def run_boxed(program, inputs=None, limits=Limits(), require=REQUIRE):
    """Try the box, then start the program in it. Always returns a report, except for wrong arguments."""
    unknown = set(require) - set(ROWS) - set(ALWAYS)
    if unknown:
        raise ValueError("Unknown limits " + repr(sorted(unknown)))
    inputs, rows, folder, facts = dict(inputs or {}), {}, None, {}
    why = unsupported()
    if why:
        return Report(NOT_STARTED, why)
    run = None
    try:
        try:
            entry, _, _ = _paths(program, inputs)
            settings = _settings(program.python, limits)
            facts = {"shown": settings.folders, "program_sha256": sha256(Path(entry).read_bytes()).hexdigest()}
            folder = tempfile.mkdtemp(prefix="novox-box-")
            rows, why = _trial(settings, folder)
        finally:
            if folder is not None:
                shutil.rmtree(folder, ignore_errors=True)
                if os.path.lexists(folder):
                    facts["folder_left"] = folder
        if rows is None:
            return Report(NOT_STARTED, why, {}, **facts)
        missing = refusals_of_gate(rows, require)
        if missing:
            return Report(NOT_STARTED, "the trial did not refuse every attempt. " + ", ".join(missing), rows, **facts)
        run = _boxed(settings, program, inputs, guard=True)
    except _Refuse as error:
        return Report(NOT_STARTED, str(error), rows or {}, **facts)
    except Exception as error:                                  # _run has already ended its processes.
        return Report(RUNNER_FAILED, "error of the runner: " + type(error).__name__, rows or {}, **facts)
    outcome, reason = outcome_of(run)
    return Report(outcome, reason, rows, run.exit_code if outcome == ENDED else None, run.out, run.err,
                  run.stop if outcome == STOPPED else None, run.seconds, run.survivors, **facts)


def box_for_reader(limits=Limits(), require=REQUIRE, keep=None):
    """The option `box` of ErgtReader. keep: called with each full report, for example to store it."""
    def start(entry, request, python, timeout, most):
        report = run_boxed(Program(str(entry), request, python, whole_folder=True), None,
                           replace(limits, wall=timeout, output=most), require)
        if keep is not None:
            keep(report)
        if report.outcome == NOT_STARTED:
            return "box_not_started: " + report.reason, b""
        if report.outcome == RUNNER_FAILED or report.survivors != 0:
            return "box_failed: " + report.reason, b""
        if report.outcome == STOPPED:
            return "timeout" if report.stopped_by == "time" else "reader_failed", b""
        return (None if report.exit_code == 0 else "reader_failed"), report.stdout
    return start
