# SPDX-License-Identifier: MIT
"""Take away one guard of the box at a time. A test must turn red each time, for the reason that we name.

  python -B tests/unit/box_faults.py pure     decisions only, on every system
  python -B tests/unit/box_faults.py linux    the box itself, on Linux with a working bubblewrap

Everything happens in a temporary copy. The checkout is not changed."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FILES = ("agents/__init__.py", "agents/runtime/box.py", "agents/runtime/box_attempts.py", "core/__init__.py",
         "core/orchestration/reader.py", "tests/unit/test_box.py", "tests/unit/test_box_real.py",
         "tests/unit/box_hostile.py")
BOX, READER = "agents/runtime/box.py", "core/orchestration/reader.py"
HELD, KILLED = "test_a_harmless_program_ends_and_every_limit_held", "test_the_box_ends_when_the_runner_is_killed"
NO_PID = '"--unshare-user-try", "--unshare-ipc", "--unshare-net", "--unshare-uts", "--unshare-cgroup-try"'

# name: (test that must turn red, text that its output must contain, (file, old, new) ...)
LINUX = {
    "network shared": (HELD, "loopback: failed", (BOX, '"--unshare-all"', '"--unshare-all", "--share-net"')),
    "temporary folder shown": (HELD, "files_outside: failed",
                               (BOX, "for folder in folders:   ", "for folder in (*folders, tempfile.gettempdir()):   ")),
    "inputs writable": (HELD, "inputs: failed", (BOX, '["--ro-bind", path,', '["--bind", path,')),
    "interpreter writable": (HELD, "interpreter: failed", (BOX, '["--ro-bind", folder, folder]', '["--bind", folder, folder]')),
    "root of the box writable": (HELD, "writable_places: failed",
                                 (BOX, 'command += ["--remount-ro", "/dev", "--remount-ro", "/"]', "pass")),
    "environment passed on": (HELD, "environment: failed", (BOX, '"--clearenv", ', ""),
                              (BOX, "env={} if boxed else environ", "env=environ")),
    "processes shared": (HELD, "leftovers: failed", (BOX, '"--unshare-all"', NO_PID)),
    "session shared": (HELD, "session: failed", (BOX, '"--new-session", ', "")),
    "no memory limit": (HELD, "memory_per_process: failed", (BOX, "(resource.RLIMIT_AS, limits.memory),", "")),
    "no limit of open files": (HELD, "open_files: failed", (BOX, "(resource.RLIMIT_NOFILE, limits.open_files),", "")),
    "no limit of file size": (HELD, "file_size: failed", (BOX, "(resource.RLIMIT_FSIZE, limits.file_size),", "")),
    "output not cut": (HELD, "output: failed", (BOX, "most = room.get(name, SPARE)", "most = 1 << 40")),
    "no time limit": (HELD, "time: failed", (BOX, "if drain is None and now - begin >= wall:", "if False:")),
    "box outlives its runner": (KILLED, "the box outlived its runner", (BOX, ', "--die-with-parent"', "")),
}
PURE = {
    "gate open": ("test_one_open_limit_and_the_program_is_not_started", "FAIL", (BOX, "        if missing:\n", "        if False:\n")),
    "any error is a refusal": ("test_only_a_named_error_is_a_refusal", "FAIL", (BOX, "detail in REFUSALS[name]", "detail")),
    "outside not asked": ("test_an_attempt_that_did_not_work_outside_proves_nothing", "FAIL",
                          (BOX, 'elif before.get(name, ("",))[0] != "done" or after.get(name, ("",))[0] != "done":', "elif False:")),
    "listener not asked": ("test_the_observer_outside_decides", "FAIL", (BOX, "if kind in arrived:", "if False:")),
    "unknown is zero": ("test_the_observer_outside_decides", "FAIL", (BOX, "if left is None else", "if False else")),
    "own box not looked at": ("test_all_held_and_the_program", "FAIL", (BOX, "inputs, guard=True)", "inputs, guard=False)")),
    "unknown namespace is apart": ("test_namespaces_must_differ_and_be_known", "FAIL",
                                   (BOX, "if not own.get(n) or not theirs.get(n) or own[n] == theirs[n]]", "if own.get(n) == theirs.get(n)]")),
    "other systems let in": ("test_every_other_system_starts_nothing", "FAIL",
                             (BOX, '(platform or sys.platform) != "linux"', "False")),
    "reader starts openly": ("test_no_silent_fall_back", "FAIL", (READER, "if self._box is not None:", "if False:")),
    "handles closed first": ("test_a_box_that_shares_something", "FAIL", (BOX, "    finally:\n        # First end everything,",
                             "    finally:\n        for handle in handles:\n            os.close(handle)\n        # First end everything,")),
    "folder kept": ("test_an_error_of_the_runner_is_not_called_not_started", "FAIL", (BOX, "shutil.rmtree(folder, ignore_errors=True)", "pass")),
}


def run(module, test, changes=()):
    with tempfile.TemporaryDirectory(prefix="novox-faults-") as folder:
        for name in FILES:
            (Path(folder) / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, Path(folder) / name)
        for name, old, new in changes:
            path = Path(folder) / name
            text = path.read_text(encoding="utf-8")
            if text.count(old) != 1:
                raise SystemExit(f"The fault no longer fits: {old!r} occurs {text.count(old)} times")
            path.write_text(text.replace(old, new), encoding="utf-8")
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/unit", "-p", module, "-k", test],
                              cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              env={**os.environ, "NOVOX_BOX_REQUIRED": "1"}, timeout=600)
        return done.returncode, done.stdout.decode("utf-8", "replace")


def main(which):
    module, faults = {"pure": ("test_box.py", PURE), "linux": ("test_box_real.py", LINUX)}[which]
    missed = []
    for test in sorted({fault[0] for fault in faults.values()}):
        code, text = run(module, test)
        if code or "Ran 0 tests" in text or "skipped" in text:
            raise SystemExit(f"{test} is not green without a fault, so a red one would say nothing:\n{text}")
    for name, (test, expected, *changes) in faults.items():
        code, text = run(module, test, changes)
        red = code != 0 and "FAIL: " in text and expected in text
        print(f"{'red ' if red else 'MISSED'} {name}", flush=True)
        if not red:
            missed.append(name)
            print(text, flush=True)
    print(f"{len(faults) - len(missed)} of {len(faults)} planted faults turned a test red.")
    return bool(missed)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("pure", "linux"):
        raise SystemExit(__doc__)
    raise SystemExit(main(sys.argv[1]))
