# SPDX-License-Identifier: MIT
"""Run one Python program in which nothing may use the network.

  python -B offline_guard.py ATTEMPTS PROGRAM [ARGUMENTS ...]

Python itself reports every use of a socket to an audit hook. The hook writes the attempt to the
file ATTEMPTS and then refuses it, so an attempt counts even if the program hides the error.
A Python program that this one starts gets the same guard. Any other program is refused and
written down too, because nobody could see here what it does.

This finds a mistake. It is no sandbox: code that wants to get around it can, for example with ctypes.
"""
import os
import runpy
import subprocess
import sys

GUARD = os.path.abspath(__file__)
HARMLESS = {"socket.gethostname"}                    # Asks this computer only.
STARTS = ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.startfile")


def guard(attempts):
    """Refuse the network in this process from now on. An audit hook cannot be taken out again."""
    guarded = []                                     # Not empty while a program with this guard is being started.

    def refuse(event, detail):
        with open(attempts, "a", encoding="utf-8") as file:
            file.write(ascii((event, detail)) + "\n")
        raise ConnectionRefusedError(f"no network in this test: {event}")

    def hook(event, args):
        if event.startswith("socket.") and event not in HARMLESS:
            refuse(event, args[1:])                  # The first one is the socket.
        if event in STARTS and not guarded:
            refuse(event, args[:2])

    class Popen(subprocess.Popen):
        def __init__(self, args, *more, **options):
            command = [os.fspath(a) for a in args] if isinstance(args, (list, tuple)) else []
            program = next((n for n, a in enumerate(command) if n and not a.startswith("-")), None)
            if program and command[0] == sys.executable and not {"-c", "-m"} & set(command[:program]) and not options.get("shell"):
                args = [*command[:program], GUARD, attempts, *command[program:]]
                guarded.append(True)
            try:
                super().__init__(args, *more, **options)
            finally:
                guarded.clear()

    subprocess.Popen = Popen
    sys.addaudithook(hook)


def main():
    attempts, program = os.path.abspath(sys.argv[1]), sys.argv[2]
    sys.argv = sys.argv[2:]
    if not sys.flags.isolated:                       # As if Python had started the program itself.
        sys.path[0] = os.path.dirname(os.path.abspath(program))
    guard(attempts)
    runpy.run_path(program, run_name="__main__")


if __name__ == "__main__":
    main()
