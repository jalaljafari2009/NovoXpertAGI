# SPDX-License-Identifier: MIT
"""Run one checker on many family files. Nothing it does can stop the program."""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import threading

WORDS = ("father mother son daughter brother sister husband wife grandfather grandmother grandson granddaughter "
         "uncle aunt nephew niece father-in-law mother-in-law son-in-law daughter-in-law").split()
ANSWERS = frozenset([*WORDS, "other", "unknown"])
NOTHING = "no answer"
AT_ONCE = 4


def _stop(process):
    """The checker and whatever it started."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True, check=False)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.kill()


def output(command, path, seconds, limit):
    """(bytes, how it ended) of one run: ok, crashed, hung, flooded or not_started."""
    try:
        process = subprocess.Popen([*command, str(path)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, start_new_session=os.name != "nt")
    except OSError:
        return b"", "not_started"
    data, ended = bytearray(), {}

    def read():
        while chunk := process.stdout.read1(65536):
            data.extend(chunk[:limit - len(data)])
            if len(data) >= limit:
                ended["flooded"] = True
                _stop(process)
                return
    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    try:
        code = process.wait(seconds)
        reader.join(2)                          # Something it started may still hold the pipe.
        how = "flooded" if ended else "crashed" if code else "ok"
    except subprocess.TimeoutExpired:
        how = "flooded" if ended else "hung"
    if how != "ok" or reader.is_alive():
        _stop(process)
        process.wait()
        reader.join(2)
    if not reader.is_alive():
        process.stdout.close()
    return bytes(data), how


def answers(data, questions):
    """([answer per question], number of unreadable lines). Two different answers are no answer."""
    asked, said, bad = {tuple(q) for q in questions}, {}, 0
    for line in data.split(b"\n"):
        if not line.strip():
            continue
        try:
            told = json.loads(line.decode("utf-8"))
            question, word = tuple(told["question"]), told["answer"]
            if question not in asked or word not in ANSWERS:
                raise ValueError
        except (ValueError, TypeError, KeyError, IndexError, RecursionError):
            bad += 1
            continue
        said.setdefault(question, set()).add(word)
    return [next(iter(said[q])) if len(said.get(q, ())) == 1 else NOTHING for q in map(tuple, questions)], bad


def run(command, cases, plan):
    """({case id: answers}, {how the runs ended}). Lines that were complete before a crash count."""
    said, ends = {}, Counter()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, ThreadPoolExecutor(AT_ONCE) as pool:
        def one(numbered):
            number, case = numbered
            path = Path(folder) / f"family-{number:04}.json"       # The kind of family is not told.
            path.write_text(json.dumps(case["family"], indent=1), encoding="utf-8", newline="\n")
            data, how = output(command, path, plan["seconds_per_family"], plan["bytes_per_family"])
            return (*answers(data, case["family"]["questions"]), how)
        in_a_row, numbered = 0, list(enumerate(cases))
        for at in range(0, len(numbered), AT_ONCE):
            part = numbered[at:at + AT_ONCE]
            if in_a_row >= plan["hangs_before_stopping"]:
                for _, case in part:
                    said[case["id"]] = [NOTHING] * len(case["family"]["questions"])
                    ends["not_run"] += 1
                continue
            for (_, case), (given, bad, how) in zip(part, pool.map(one, part)):
                said[case["id"]] = given
                ends[how] += 1
                ends["unreadable_lines"] += bad
                in_a_row = in_a_row + 1 if how in ("hung", "not_started") else 0
    return said, {k: ends[k] for k in ("ok", "crashed", "hung", "flooded", "not_started", "not_run", "unreadable_lines")}
