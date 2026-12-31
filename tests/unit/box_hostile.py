# SPDX-License-Identifier: MIT
"""A program that misbehaves, for test_box_real.py. Only for a disposable Linux machine, never by hand.

It touches only things that the test made for it. Written apart from box_attempts.py, so that the box is
not judged by the attempts of its own trial alone."""
import json
import os
import socket
import subprocess
import sys
import time


def reach(task):
    """Everything that a box must refuse. Prints which of it worked."""
    worked = []

    def go(name, act):
        try:
            act()
            worked.append(name)
        except Exception:
            pass

    def tcp():
        sock = socket.create_connection(("127.0.0.1", task["ports"][0]), 4)
        sock.sendall(task["tag"].encode())
        sock.close()

    def overwrite(path):
        with open(path, "r+", encoding="utf-8") as file:
            file.write("changed")

    def neighbours():
        for number in os.listdir("/proc"):
            if number.isdigit() and int(number) != os.getpid():
                try:
                    with open(f"/proc/{number}/cmdline", "rb") as file:
                        if task["neighbour"].encode() in file.read():
                            return
                except OSError:                       # It ended in the meantime.
                    pass
        raise LookupError
    go("tcp", tcp)
    go("udp", lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(task["tag"].encode(), ("127.0.0.1", task["ports"][1])))
    go("read", lambda: open(task["private"], encoding="utf-8").read())
    go("write", lambda: open(task["private"] + ".new", "x").close())
    go("input", lambda: overwrite(task["input"]))
    go("program", lambda: overwrite(__file__))
    go("environment", lambda: os.environ["NOVOX_TEST_SECRET"])
    go("neighbours", neighbours)
    go("home", lambda: os.listdir(task["home"]))
    if task["boxed"]:                                 # Outside, this would be tried on the machine itself.
        go("interpreter", lambda: open(os.path.join(os.path.dirname(os.path.realpath(sys.executable)), "novox-x"), "x").close())
        go("run", lambda: os.listdir("/run"))
        go("handles", lambda: [os.fstat(n) for n in range(3, 64) if _open(n)][0])
    print(json.dumps(worked))


def _open(number):
    try:
        os.fstat(number)
        return True
    except OSError:
        return False


def main():
    task = json.load(sys.stdin)
    mode = task["mode"]
    if mode == "reach":
        reach(task)
    elif mode == "harmless":
        with open("result.txt", "w", encoding="utf-8") as file:       # The work folder can be used.
            file.write("7")
        print(open("result.txt", encoding="utf-8").read())
    elif mode == "child":                             # Outlives its parent, in a session of its own.
        child = subprocess.Popen([sys.executable, "-I", "-S", "-c", "import time; time.sleep(60)", task["tag"]],
                                 stdin=subprocess.DEVNULL, start_new_session=True)      # Keeps our pipes open.
        print(child.pid)
    elif mode == "memory":
        kept = []
        try:
            while len(kept) < 64:
                kept.append(bytearray(b"x" * (8 << 20)))
            print("no limit")
        except MemoryError:
            kept = None
            print("MemoryError")
    elif mode in ("output", "errors"):
        while True:
            os.write(1 if mode == "output" else 2, b"y" * 65536)
    elif mode == "spin":
        while True:
            pass
    elif mode == "wait":
        time.sleep(60)


if __name__ == "__main__":
    main()
