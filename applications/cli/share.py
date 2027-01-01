# SPDX-License-Identifier: MIT
"""Send one rule to another person as a file, and take in a file from another person.

  python -B applications/cli/v3.py share   --world W --rule brother daughter niece --as alice --out lesson.json
  python -B applications/cli/v3.py share   --world W --rule brother daughter niece --as alice --withdraw --out takeback.json
  python -B applications/cli/v3.py receive --world W --file lesson.json --from alice [--digits "12345 ..."] [--accept]

EXPERIMENTAL: once the receiver accepted a key for a name, see keys.py, ``receive`` looks for the
signature ``FILE.sig`` and stores nothing under this name without a valid one.

A person carries the file. Nothing here opens a connection. ``share`` prints the exact content
of the file and never overwrites one. What only the person who shares should know goes to
standard error, for example another result that is stored beside the rule. ``receive`` tries the
file on a copy of the journal in memory and shows the rule before and after. It writes only with
``--accept``. Both show 30 digits of the exact bytes of the file, so that two people can compare them
in a call.
"""
from __future__ import annotations

from itertools import count
import json
from pathlib import Path
import re

from adapters.readers import sharing, signatures
from adapters.readers.challenges import rule_views
from adapters.readers.digits import digits, typed_digits
from adapters.readers.teachings import teachings
from core.orchestration.world import canonical


_PLAIN = re.compile(r"\w[\w -]*")               # A word that every shell leaves as it is.
_PATH = re.compile(r"(?!.*\\(\\|$))[\w:/\\.~ -]+")     # Two backslashes, or one at the end, change inside of quotes.


def _refused(reason, **more):
    return {"ok": False, "status": "refused", "reason": reason, **more}


def _command(request, *words):
    """One line to copy. A word from a file could mean something to a shell, and then its place holder stands there."""
    parts = [("W", request["world"], _PATH), *([("--scope",), ("SCOPE", request["scope"], _PLAIN)] if "scope" in request else [])]
    return _line(("python -B applications/cli/v3.py " + words[0],), ("--world",), *parts, *words[1:])


def _line(*parts):
    out = []
    for word, *value in parts:
        if value and value[1].fullmatch(value[0]):
            word = f'"{value[0]}"' if " " in value[0] or "\\" in value[0] else value[0]
        out.append(word)
    return " ".join(out)


def _rule(rule):
    """Either all words of a rule or none, so that nobody mixes up which one is which."""
    names = ("FIRST", "SECOND", "RESULT")[:len(rule)]
    plain = all(_PLAIN.fullmatch(word) for word in rule)
    return [("--rule",), *((name, word, _PLAIN) if plain else (name,) for name, word in zip(names, rule))]


def _number_used_twice(world, owner, scope, schema, request):
    """Which teachings have one number, from whom, and the command that ends it."""
    rule, name = request["rule"], request["as"]
    used = sharing.used_for(world, owner, scope, schema, rule, name)
    here = [u["check"] for u in used if "from" in u]
    for u in used:
        if here.count(u["check"]) > 1 and "from" in u:
            u["command"] = _command(request, "withdraw", *_rule(u["rule"][:2]), ("--from",),
                                    ("SENDER", u["from"][0], _PLAIN), *([] if u.get("signed") or not any(
                                        o.get("signed") for o in used) else [("--unsigned",)]), ("--by",), ("NAME", name, _PLAIN))
    if any("command" in u for u in used):
        return _refused("number_used_twice", rule=rule, used_for=used, hint=(
            "One number stands for different teachings, so a receiver would count neither. Ask these people which one "
            "is right, withdraw the other one with its command, and share again."))
    free = next(n for n in (f"{name}-{i}" for i in count(2)) if n not in sharing.names(world, owner, scope))
    return _refused("number_used_twice", rule=rule, used_for=used, command=_command(
        request, "share", *_rule(rule), ("--as",), ("NAME", free, _PLAIN)), hint=(
        "This number already went out under this name for another teaching, so a receiver would count neither. Share this "
        "one under another name with the command. Whoever receives it has to give that name with --from."))


def _beside(others):
    """The other results stored here, named as in ``ask``. They do not stop ``share``: anybody can send one."""
    # In quotes, because a word that came in a file could look like a line of this program.
    named = [json.dumps(o["result"]) + "".join(f", by {json.dumps(t['taught_by'])}" for t in o["origins"]) for o in others]
    return {"contested_by": others, "hint": f"{'Other results are' if len(others) > 1 else 'Another result is'} stored here "
                                            f"beside this rule: {'; '.join(named)}. This is not in the file."}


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
        body, reason, also = sharing.take_back(world, owner, scope, rule, name)
        left_out, beside = 0, None
    else:
        (body, reason), also = sharing.share(world, owner, scope, schema, rule, name), []
        if reason == "number_used_twice":
            return _number_used_twice(world, owner, scope, schema, request)
        left_out = sum(t["rule"] == rule for t in teachings(world, owner, scope, schema, rule[:2])) - len(
            body["teachings"] if body else ())
        beside = rule_views(world, owner, scope, schema, rule[:2]).get(rule[2], {}).get("contested_by")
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
            "file": data.decode("ascii"), "digits": digits(data), "written": out is not None, "left_out": left_out,
            **({"also_taken_back": also} if also else {}), **(_beside(beside) if beside else {})}


def _compare(sender, typed):
    """What the digits of the file are good for, in one sentence. The program cannot know whether anybody called."""
    if typed is not None:
        return (f"This file has the digits that you typed. That shows something only if {signatures.shown(sender)} read them "
                "to you in a call on a number that you already had.")
    return (f"Call {signatures.shown(sender)} on a number that you already had, not one that came with the file, and compare "
            "these digits with the ones that share printed there.")


_NOT_SIGNED = {
    "no_signature": "No signature was found: there is no {file} beside this file. You accepted a key for {name}, so ask {name} for it.",
    "signature_unreadable": "{file} cannot be read as a signature. Ask {name} to send it again.",
    "other_key": "The signature names a key that you did not accept for {name}. It was not checked, so it shows nothing about "
                 "who sent this. Call {name} on a number that you already had.",
    "other_purpose": "The signature names another purpose than a shared rule. It was not checked.",
    "signature_not_checked": "The signature was not checked: ssh-keygen is missing or did not work here. Treat the sender as "
                             "unknown. Install or repair the OpenSSH client with the means of your system. Never run a program "
                             "for this that came with a file or that somebody names in a message.",
    "other_program": "Under a name with a key something is stored only if the ssh-keygen of the system has checked the signature. "
                     "Leave out --ssh-keygen.",
    "key_accepted_meanwhile": "While this command ran, the keys for {name} changed. Nothing was stored. Run it again.",
    "signature_does_not_fit": "The signature does not fit this file. One of them was changed, they do not belong together, or the "
                              "file was signed in another form or by somebody else. If {name} signed it again, the answer to "
                              "'Overwrite' has to be y.",
}


def _signature(path):
    """The bytes beside the file, None if there are none."""
    try:
        with open(path, "rb") as file:
            return file.read(signatures.MAX_BYTES + 1)
    except FileNotFoundError:
        return None
    except OSError:
        return b""                                  # There is something, and it cannot be read.


def _key_of(world, owner, request):
    """(the accepted keys, the one for this name or None, the question about a new name or None, a refusal or None)."""
    name, keys = request["from"], signatures.accepted(world, owner)
    if keys and not signatures.usable_name(name):
        return keys, None, None, _refused("unusable_name", hint=signatures.UNUSABLE.format(signatures.shown(name)))
    known, question = keys.get(signatures.one_name(name)), None
    if keys and known is None and not request.get("another_person") and name not in signatures.others(world, owner):
        question = signatures.question(name, keys, "ask for a file under the known name, signed with that key.")
    return keys, known, question, question and request.get("accept") and _refused("unknown_name", hint=question)


def _who(world, owner, record, request):
    """((the name to store, its key or None), what to tell the person), or (None, refusal)."""
    keys, known, question, refusal = _key_of(world, owner, request)
    if refusal:
        return None, refusal
    path, name, program = request["file"] + ".sig", signatures.shown(request["from"]), request.get("ssh_keygen", signatures.PROGRAM)
    found = {"signed": False, "keys_known": len(keys)}
    if known is None:
        if question:
            found["question"] = question
        names = ", ".join(sorted(signatures.shown(k["name"]) for k in keys.values()))
        found["says"] = (f"There is a signature beside this file, but you accepted no key for {name}. It was not checked and shows "
                         "nothing about who sent this." if Path(path).exists() else
                         f"Not signed. Only your word says that this comes from {name}.") + (
                         f" No key for this name. You have keys for: {names}. You said that this is somebody else."
                         if keys and not question else "")
        return (request["from"], None), found
    name, own = signatures.shown(known["name"]), Path(program) == Path(signatures.PROGRAM)
    if request.get("accept") and not own:           # Before it is started.
        return None, _refused("other_program", hint=_NOT_SIGNED["other_program"])
    # unpack has seen that the file holds exactly these bytes, apart from a line end or a byte order mark around them.
    state = signatures.check(canonical(record).encode(), _signature(path), known["key"], program)
    if state != "signed":
        return None, _refused(state, hint=_NOT_SIGNED[state].format(name=name, file=Path(path).name))
    if own:
        found.update(signed=True, says=f"Signed with the key that you accepted for {name}, and unchanged since.")
    else:
        found.update(other_program=program, says=(
            f"Another program than the one of the system says that the signature fits the key of {name}. That is worth only as "
            "much as that program, so nothing can be stored with it."))
    return (known["name"], known["key"]), found


def _changed(world, owner, request, key):
    """A refusal if the keys no longer say what ``_who`` saw. Called in the step that writes."""
    _, known, _, refusal = _key_of(world, owner, request)
    if refusal or (known and known["key"]) == key:
        return refusal
    return _refused("key_accepted_meanwhile", hint=_NOT_SIGNED["key_accepted_meanwhile"].format(name=signatures.shown(request["from"])))


def receive(world, owner, scope, schema, request):
    typed = None
    if "digits" in request:
        typed = typed_digits(request["digits"])
        if typed is None:
            return _refused("digits_incomplete", hint="Type all 30 digits. Spaces and dashes do not matter.")
    try:
        with open(request["file"], "rb") as file:
            raw = file.read(sharing.MAX_BYTES + 1)
    except OSError:
        return _refused("file_missing")
    record, reason = sharing.unpack(raw, request["from"], scope)
    if record is None:
        return _refused(reason)
    found = digits(raw)                     # Of the bytes that were read above and are stored below.
    if typed not in (None, found):
        return _refused("other_digits", hint=(
            "The digits that you typed are not those of this file, so nothing was stored. Compare them once more. If they "
            f"still differ, this is not the file that {signatures.shown(request['from'])} means, or it was changed or saved in "
            "another form."))
    who, sender = _who(world, owner, record, request)
    if who is None:
        return sender
    seen = {"digits": found, "sender": sender,
            **({} if sender["signed"] and typed is None else {"compare": _compare(request["from"], typed)})}
    if request.get("accept"):
        with world.one_step():                      # So nobody can accept a key between this look and the storing.
            refusal = _changed(world, owner, request, who[1])
            if refusal:
                return refusal
            out = sharing.receive(world, owner, scope, schema, record, *who)
            # Not with a file that brought nothing yet. Otherwise a harmless one could answer for a later one.
            if sender["keys_known"] and who[1] is None and set(out["teachings"]) - {"not_here_yet", "your_own"}:
                signatures.confirm(world, owner, request["from"])
            return {"ok": True, "status": "received", **out, **seen}
    with world.copy() as trial:
        return {"ok": True, "status": "preview", **sharing.receive(trial, owner, scope, schema, record, *who), **seen,
                "hint": "Nothing was stored. " + (_NOT_SIGNED["other_program"] if "other_program" in sender else (
                    "Run the same command with --accept to store it. It reads the file again. With --digits it stores only the "
                    "file that you see here."))}
