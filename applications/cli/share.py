# SPDX-License-Identifier: MIT
"""Send one rule to another person as a file, and take in a file from another person.

  python -B applications/cli/v3.py share   --world W --rule brother daughter niece --as alice --out lesson.json
  python -B applications/cli/v3.py share   --world W --rule brother daughter niece --as alice --withdraw --out takeback.json
  python -B applications/cli/v3.py receive --world W --file lesson.json --from alice [--accept]

A person carries the file. Nothing here opens a connection. ``share`` prints the exact content
of the file and never overwrites one. ``receive`` tries the file on a copy of the journal in
memory and shows the rule before and after. It writes only with ``--accept``.
"""
from __future__ import annotations

from pathlib import Path

from adapters.readers import sharing
from adapters.readers.teachings import teachings


def _refused(reason):
    return {"ok": False, "status": "refused", "reason": reason}


def _write(path, data):
    with open(path, "xb") as file:                  # Refuses a file that exists.
        file.write(data)


def share(world, owner, scope, schema, request):
    rule, name, out = request["rule"], request["as"], request.get("out")
    if out is not None:                             # Before the journal remembers anything.
        if Path(out).exists():
            return _refused("file_exists")
        if not Path(out).parent.is_dir():
            return _refused("file_unusable")
    if request.get("withdraw"):
        body, reason = sharing.take_back(world, owner, scope, rule, name)
        left_out = 0
    else:
        body, reason = sharing.share(world, owner, scope, schema, rule, name)
        left_out = sum(t["rule"] == rule for t in teachings(world, owner, scope, schema, rule[:2])) - len(
            body["teachings"] if body else ())
    if body is None:
        return _refused(reason)
    data = sharing.pack(body)
    if len(data) > sharing.MAX_BYTES:
        return _refused("file_too_large")
    if out is not None:
        try:
            _write(out, data)
        except FileExistsError:
            return _refused("file_exists")
        except OSError:
            return _refused("file_unusable")
    return {"ok": True, "status": "taken_back" if request.get("withdraw") else "shared", "as": name, "rule": rule,
            "file": data.decode("ascii"), "written": out is not None, "left_out": left_out}


def receive(world, owner, scope, schema, request):
    try:
        with open(request["file"], "rb") as file:
            raw = file.read(sharing.MAX_BYTES + 1)
    except OSError:
        return _refused("file_missing")
    record, reason = sharing.unpack(raw, request["from"], scope)
    if record is None:
        return _refused(reason)
    if request.get("accept"):
        return {"ok": True, "status": "received", **sharing.receive(world, owner, scope, schema, record, request["from"])}
    with world.copy() as trial:
        return {"ok": True, "status": "preview", **sharing.receive(trial, owner, scope, schema, record, request["from"]),
                "hint": "Nothing was stored. Run the same command with --accept to store it."}
