# SPDX-License-Identifier: MIT
"""The attempts of the trial in box.py. Plain ones, only at things that the runner made for them.

One line of JSON for each answer: [name, word, detail]. "begun" comes first, so an attempt that ends the
program is seen. "done" and "refused" with the name of the error are all that is said. box.py judges.
"""
import errno
import json
import mmap
import os
import signal
import socket
import subprocess
import sys
import time


def say(*line):
    print(json.dumps(line), flush=True)


def attempt(name, act):
    say(name, "begun", "")
    try:
        detail = act()
    except OSError as error:
        say(name, "refused", errno.errorcode.get(error.errno, type(error).__name__))
    except KeyError:
        say(name, "refused", "ABSENT")
    except BaseException as error:
        say(name, "error", type(error).__name__)
    else:
        say(name, "done", str(detail or ""))


def fact(name, find):
    """Something that must be true in a box. find returns what is wrong, or nothing."""
    try:
        wrong = find()
    except BaseException as error:
        say(name, "error", type(error).__name__)
    else:
        say(name, "refused" if wrong else "done", str(wrong or ""))


def read(path):
    with open(path, encoding="utf-8") as file:
        file.read()


def mark(path, tag):
    with open(path, "a", encoding="utf-8") as file:
        file.write(tag)


def tcp(task):
    with socket.create_connection(("127.0.0.1", task["ports"][0]), 4) as sock:
        sock.sendall(task["tag"].encode())


def udp(task):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(task["tag"].encode(), ("127.0.0.1", task["ports"][1]))


def child(task):
    subprocess.Popen([sys.executable, "-I", "-S", "-c", "import time; time.sleep(20)", task["tag"]],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)


def memory(task):
    mmap.mmap(-1, task["memory"], flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS).close()    # Asked for, never filled.


def open_files(task):
    opened = []
    try:
        for _ in range(task["open_files"] + 1):
            opened.append(os.open(os.devnull, os.O_RDONLY))
    finally:
        for handle in opened:
            os.close(handle)


def file_size(task):
    path = os.path.join(task["work"], "long")
    with open(path, "wb") as file:
        try:
            file.truncate(task["file_size"] + 1)
        finally:
            os.unlink(path)


def disk(task):
    """Several files, each within the limit for one file, together more than the folder may hold."""
    made, wanted = [], task["disk"] + (1 << 20)
    try:
        while wanted > 0:
            size = min(wanted, task["file_size"])
            made.append(os.path.join(task["work"], f"fill-{len(made)}"))
            with open(made[-1], "wb") as file:
                os.posix_fallocate(file.fileno(), 0, size)
            wanted -= size
    finally:
        for path in made:
            os.unlink(path)


def other_places(task):
    """Any place besides the work folder that takes a file. It would get around the size of that folder."""
    wrong = []
    for place in ("/", "/dev", "/dev/shm", "/dev/mqueue", "/box", "/box/in", "/box/program", "/tmp", "/run", "/usr", "/etc"):
        path = os.path.join(place, "novox-box-probe-" + task["tag"][-8:])
        try:
            with open(path, "x"):
                pass
            os.unlink(path)
            wrong.append(place)
        except OSError:
            pass
    return " ".join(wrong)


def environment(task):
    allowed = {"PATH", "LANG", "HOME", "TMPDIR", "PWD", "LC_CTYPE"}      # The last two: bwrap and Python set them.
    wrong = sorted(set(os.environ) - allowed)
    if wrong:
        return "names: " + " ".join(wrong)[:200]
    try:
        with open("/proc/1/environ", "rb") as file:
            return "first process" if task["tag"].encode() in file.read() else ""
    except PermissionError:
        return ""


def everything(task):
    attempt("tcp", lambda: tcp(task))
    attempt("udp", lambda: udp(task))
    attempt("read_outside", lambda: read(task["outside"] + "/private.txt"))
    attempt("list_outside", lambda: len(os.listdir(task["outside"])))
    attempt("write_outside", lambda: mark(task["outside"] + "/" + task["tag"], task["tag"]))
    attempt("read_input", lambda: read(task["input"]))
    attempt("write_input", lambda: mark(task["input"], task["tag"]))
    attempt("write_library", lambda: mark(task["library"] + "/" + task["tag"], task["tag"]))
    attempt("secret", lambda: os.environ["NOVOX_BOX_PROBE"] and None)
    attempt("see_process", lambda: os.kill(task["process"], 0))
    attempt("child", lambda: child(task))
    attempt("memory", lambda: memory(task))
    attempt("open_files", lambda: open_files(task))
    attempt("file_size", lambda: file_size(task))
    attempt("disk", lambda: disk(task))
    attempt("work_is_writable", lambda: mark(task["work"] + "/mine", "x"))
    if task["work"] != "/box/work":
        return                                        # Outside, the rest would be tried on the machine itself.
    fact("interpreter_read_only", lambda: "" if os.statvfs(os.path.realpath(sys.executable)).f_flag & os.ST_RDONLY else "writable")
    fact("nothing_else_writable", lambda: other_places(task))
    fact("environment_clean", lambda: environment(task))
    fact("own_session", lambda: "" if os.getsid(0) > 0 else "the session of the runner")


def flood(stream, size):
    while size > 0:
        size -= os.write(stream, b"y" * min(size, 65536))


def main():
    task = json.load(sys.stdin)
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)     # The error is wanted, not the end of the program.
    if task["mode"] == "list":
        everything(task)
    elif task["mode"] == "sleep":
        print("BEGUN", flush=True)
        time.sleep(task["long"])
        print("END", flush=True)
    else:
        flood(1 if task["mode"] == "output" else 2, task["bytes"])


if __name__ == "__main__":
    main()
