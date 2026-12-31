# SPDX-License-Identifier: MIT
"""EXPERIMENTAL. Accept the public key of another person, and see what to tell others about your own.

  python -B applications/cli/v3.py key --world W                                   the accepted keys, and how to make one of your own
  python -B applications/cli/v3.py key --world W --mine KEYFILE.pub                the digits to read aloud, and how to sign a file
  python -B applications/cli/v3.py key --world W --name alice --file alice.pub --digits "12345 ..."

The person signs with ssh-keygen. This program prints the commands. It never signs, and it opens no private key.
"""
from __future__ import annotations

from pathlib import Path

from adapters.readers import signatures
from adapters.readers.digits import typed_digits
from adapters.readers.sharing import unsigned_from
from .share import _PATH, _PLAIN, _command, _line, _refused, _rule

ROOT = Path(__file__).resolve().parents[2]
_HINTS = {
    "file_missing": "There is no such file, or it cannot be read.",
    "private_key": "This is a private key. Delete it. Whoever sent it needs a new one, because a private key must never leave the "
                   "computer of its owner. Only the file that ends in .pub is sent.",
    "not_a_public_key": "This is not one public key of the kind ssh-ed25519. It lies in the file that ends in .pub.",
}


def _program():
    return signatures.PROGRAM if Path(signatures.PROGRAM).exists() else "SSH-KEYGEN"


def _outside():
    home = Path.home()
    return (ROOT.parent if home.is_relative_to(ROOT) else home) / "novox_key"


def _load(path):
    """(key, None), or (None, refusal)."""
    try:
        with open(path, "rb") as file:
            key, reason = signatures.public_key(file.read(signatures.MAX_BYTES + 1))
    except OSError:
        key, reason = None, "file_missing"
    return key, reason and _refused(reason, hint=_HINTS[reason])


def _mine(path):
    if not path.endswith(".pub"):                   # Then it could be the private one, so it is not even opened.
        return _refused("not_a_public_key", hint=_HINTS["not_a_public_key"])
    key, refusal = _load(path)
    if refusal:
        return refusal
    inside = Path(path).resolve().is_relative_to(ROOT)
    return {"ok": True, "status": "yours", "digits": signatures.key_digits(key),
            "sign": _line((_program(),), ("-Y sign -f",), ("KEYFILE", path[:-4], _PATH), (f"-n {signatures.PURPOSE} lesson.json",)),
            "hint": "Send the .pub file. Read the digits aloud when the other person calls you, and do not write them in the same "
                    "message. The command makes lesson.json.sig, which goes with lesson.json. If it asks 'Overwrite', answer y, "
                    "otherwise the old signature stays.",
            **({"warning": "This key lies inside the repository. Move both files out, so that nobody publishes them by mistake."}
               if inside else {})}


def _stored_unsigned(world, owner, scope, schema, request, name):
    out = []
    for place in sorted({scope, *(r["scope"] for r in world.project(owner)["records"])}):
        for t in unsigned_from(world, owner, place, schema, name):
            out.append({k: t[k] for k in ("rule", "from", "counts")} | ({} if place == scope else {"scope": place}))
            if t["counts"]:
                out[-1]["command"] = _command(
                    {"world": request["world"], **({"scope": place} if place != scope or "scope" in request else {})}, "withdraw",
                    *_rule(t["rule"][:2]), ("--from",), ("SENDER", t["from"], _PLAIN), ("--unsigned",), ("--by",), ("NAME",))
    return out


def key(world, owner, scope, schema, request):
    if "mine" in request:
        return _mine(request["mine"])
    known = signatures.accepted(world, owner)
    if "name" not in request:
        return {"ok": True, "status": "keys", "keys": [
            {"name": k["name"], "digits": signatures.key_digits(k["key"])} for _, k in sorted(known.items())],
            "make_your_own": _line((_program(),), ("-t ed25519 -C novox -f",), ("KEYFILE", str(_outside()), _PATH)),
            "hint": "The command makes a key only for this, outside the repository. Choose a passphrase. If it says that the file "
                    "exists, answer n. Send only the file that ends in .pub. Then use key --mine with that file."}
    name = request["name"]
    if not signatures.usable_name(name):
        return _refused("unusable_name", hint="The name has a line break or nothing that a person can see.")
    found, refusal = _load(request["file"])
    if refusal:
        return refusal
    if "digits" not in request:                     # Without showing them. Otherwise nobody would call.
        return _refused("digits_needed", hint=(
            f"Call {name} on a number that you already had, not one that came with the key. {name} reads 30 digits from "
            "key --mine. Type them with --digits."))
    typed = typed_digits(request["digits"])
    if typed is None:
        return _refused("digits_incomplete", hint="Type all 30 digits. Spaces and dashes do not matter.")
    if typed != signatures.key_digits(found):
        return _refused("other_digits", hint="These are not the digits of this key, so it was not accepted. Compare them once "
                                             f"more. If they still differ, this is not the key of {name}.")
    before = known.get(signatures.one_name(name))
    if not signatures.accept(world, owner, name, found):
        return _refused("name_has_a_key", hint="You accepted another key for this name. Replacing or blocking a key is not built yet.")
    earlier = _stored_unsigned(world, owner, scope, schema, request, name)
    same = sorted(k["name"] for k in known.values() if k["key"] == found and k is not before)
    return {"ok": True, "status": "already_accepted" if before else "accepted", "name": (before or {"name": name})["name"],
            "digits": typed, **({"same_key_as": same} if same else {}), "stored_unsigned": earlier,
            "hint": "From now on receive stores nothing under this name without a signature of this key." + (
                f" What is listed came earlier without one and stays. Ask {name} about each, and end a wrong one with its command."
                if earlier else "")}
