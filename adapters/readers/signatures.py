# SPDX-License-Identifier: MIT
"""EXPERIMENTAL. Was a file signed with the key that this person accepted for a name?

The sender signs with ssh-keygen, outside this program. Here a signature is only checked. Nothing here
signs, reads a private key, opens a .ssh folder or talks to an agent.

A key belongs to the journal in which somebody accepted it, for every scope. A valid signature says which
key signed these bytes. It does not say who held the key, when, or whether the content is true.
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import unicodedata

from core.orchestration.world import Key, World, digest
from .digits import digits

PURPOSE = "novoxpert.shared-rule/1"         # The namespace of the signature: the format of the file. A Git signature does not fit.
ACCEPTED = "novoxpert.accepted-key/1"
OTHER = "novoxpert.another-person/1"
SCOPE = "accepted-keys"
KEY_DIGITS = "novoxpert.key-digits/1"
LONGEST = 30                                # Characters of a name in a sentence.
MAX_BYTES = 8192                            # Of a public key or a signature.
# Always this one or one that the person names. A search would also find a program in the current folder.
PROGRAM = "C:/Windows/System32/OpenSSH/ssh-keygen.exe" if os.name == "nt" else "/usr/bin/ssh-keygen"
_WHO = "sender"                             # The only name in the key list. No word of a stranger enters it or the command.
_KEY = re.compile(r"ssh-ed25519 ([A-Za-z0-9+/]{68})(?: [^\r\n]*)?\s*")
_PRIVATE = re.compile(rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY|Private-Lines")
_SIGNATURE = re.compile(rb"-----BEGIN SSH SIGNATURE-----\r?\n([A-Za-z0-9+/=\r\n]+)-----END SSH SIGNATURE-----\s*")
# Blank or invisible in many fonts. No such list is complete, so it only adds a hint to a question and decides nothing.
_BLANK = {0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x2800, 0x1D159, *range(0x180B, 0x1810), *range(0xFE00, 0xFE10), *range(0xE0100, 0xE01F0)}
# A signature by a key that was thrown away, to see whether ssh-keygen works here.
_TEST = (b"NovoXpertAGI: known good signature",
         "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOHqFuq43gAEGgMoSFhTmE5hzTzn8ryocFbo0yEeJk9m",
         b"""-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAg4eoW6rjeAAQaAyhIWFOYTmHNPO
fyvKhwVujTIR4mT2YAAAAXbm92b3hwZXJ0LnNoYXJlZC1ydWxlLzEAAAAAAAAABnNoYTUx
MgAAAFMAAAALc3NoLWVkMjU1MTkAAABAlFZEFxZRQPncMuf4NlbdANlpWYrDvVvPf47Sz5
fJCZd9ifpJWqh96RPcSY+uYO7ujdNmm5fS3y0SPEqkSlDvBA==
-----END SSH SIGNATURE-----
""")


# Names ---------------------------------------------------------------------------
def one_name(name) -> str:
    """Equal for other spellings of one name: capitals, wide letters, format characters. Every other name is another name.

    Whether two names look the same depends on the fonts, so the person is asked about every new one.
    """
    for _ in range(2):                      # Without the format characters two others can become one.
        name = unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", name).casefold())
        name = "".join(c for c in name if unicodedata.category(c) != "Cf")
    return " ".join(name.split())


def looks_like(name) -> str:
    """Equal for some names that many fonts show alike. Only for a hint: it misses others, and Ali and Ail are equal here."""
    name = "".join(c for c in one_name(name) if ord(c) not in _BLANK)
    return name.translate(str.maketrans("i10", "llo")).strip(".,;:'`_- ")


# These turn or shift the direction of writing, so a person can read other letters than there are. All that Unicode calls
# Bidi_Control. They are refused because they would also turn the sentence of the question.
_TURNS = {0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)}


def usable_name(name) -> bool:
    """Something to see, and no control character, line break, sign that turns the direction or unassigned character.

    Unassigned (Cn) is what this version of Python does not know. Unicode keeps some of these places for invisible signs.
    """
    return bool(one_name(name)) and not any(
        unicodedata.category(c) in ("Cc", "Cn", "Cs", "Zl", "Zp") or ord(c) in _TURNS for c in name)


def _readable(c) -> bool:
    """ASCII, and letters, accents and digits of every alphabet. Other signs could be blank or look like a quotation mark."""
    return c != "<" and (" " <= c <= "~" or unicodedata.category(c) != "Lm" and unicodedata.category(c)[0] in "LMN"
                         and not {ord(c), ord(unicodedata.normalize("NFKC", c)[0])} & _BLANK)


def _quoted(name, plain) -> str:
    text = "".join(c if plain(c) else f"<U+{ord(c):04X}>" for c in name).replace("\\", "\\\\").replace('"', '\\"')
    return '"' + re.sub("(?<= ) ", "<U+0020>", text) + '"'


def shown(name) -> str:
    """The name for a sentence. Always in quotation marks and not too long, so that it cannot pass for our own words.

    If it is not plain ASCII, it stands there a second time with codes. An unusable one stands there only with codes.
    """
    head, left = name[:LONGEST], len(name) - LONGEST
    text, codes = _quoted(head, _readable), _quoted(head, lambda c: " " <= c <= "~" and c != "<")
    return (codes if text == codes or not usable_name(name) else f"{text} (codes: {codes})") + (
        f" ({left} more characters left out)" if left > 0 else "")


UNUSABLE = ("The name {} has a line break, a sign that turns the direction of writing, a character that is unknown here, or "
            "nothing that a person can see. Type the name yourself instead of copying it.")


# Keys ----------------------------------------------------------------------------
def public_key(raw: bytes):
    """(the key as one line without its comment, None), or (None, reason)."""
    if _PRIVATE.search(raw.replace(b"\0", b"")):
        return None, "private_key"
    try:
        found = _KEY.fullmatch(raw.decode("utf-8-sig")) if len(raw) <= MAX_BYTES else None
        blob = base64.b64decode(found[1], validate=True) if found else b""
        if [len(part) for part in _parts(blob)] == [11, 32] and _parts(blob)[0] == b"ssh-ed25519":
            return "ssh-ed25519 " + found[1], None
    except (ValueError, struct.error):
        pass
    return None, "not_a_public_key"


def key_digits(key) -> str:
    """What two people compare in a call."""
    return digits(base64.b64decode(key.split()[1]), KEY_DIGITS)


def accepted(world: World, owner) -> dict:
    """{one_name: {"name", "key"}} of every key that was accepted in this journal."""
    return {one_name(p["name"]): {"name": p["name"], "key": p["key"]}
            for p in (r["payload"] for r in world.project(owner, SCOPE)["records"]) if p.get("schema") == ACCEPTED}


def accept(world: World, owner, name, key) -> bool:
    """Store the key of a name. False if the name has another one: replacing a key is not built."""
    known = accepted(world, owner).get(one_name(name))
    if known is None:
        world.admit(Key(owner, "keys", ACCEPTED, digest(one_name(name))[:32], 1), "decision", SCOPE,
                    {"schema": ACCEPTED, "name": name, "key": key}, {"provider": "person"}, "supported")
        known = accepted(world, owner)[one_name(name)]      # Another process may have been faster.
    return known["key"] == key


def question(name, keys, same) -> str:
    """What to ask about a name without a key as soon as others have one. same: what to do if it is no other person.

    Our own words come first. The names follow, because somebody else chose them.
    """
    alike = " and ".join(sorted(shown(k["name"]) for k in keys.values() if looks_like(k["name"]) == looks_like(name)))
    return ("Is this really somebody else? Two names can look the same, so ask the person on a number that you already had. "
            f"If it is the same person, add nothing: {same} Only if it is somebody else, add --another-person. "
            f"You have no key for {shown(name)}. You have keys for: {', '.join(sorted(shown(k['name']) for k in keys.values()))}." +
            (f" This name looks like {alike}, written in another way." if alike else ""))


def others(world: World, owner) -> list[str]:
    """The names without a key of which the person said that they are somebody else. Letter by letter as they were given."""
    return sorted(p["name"] for p in (r["payload"] for r in world.project(owner, SCOPE)["records"])
                  if p.get("schema") == OTHER and p["another_person"])


def confirm(world: World, owner, name, another_person=True, **why):
    """Store that a name without a key is somebody else, or that this no longer holds. The last word counts."""
    if (name in others(world, owner)) != another_person:
        record = digest(name)[:32]
        world.admit(Key(owner, "people", OTHER, record, 1 + world.latest(owner, "people", "people/" + record)), "decision", SCOPE,
                    {"schema": OTHER, "name": name, "shown": shown(name), "another_person": another_person, **why},
                    {"provider": "person"}, "supported")


# Signatures ------------------------------------------------------------------------
def _parts(blob):
    out = []
    while blob:
        (size,), rest = struct.unpack(">I", blob[:4]), blob[4:]
        if len(rest) < size:
            raise ValueError("Too short")
        out.append(rest[:size])
        blob = rest[size:]
    return out


def _states(signature):
    """(key, purpose) that a signature names. Anybody can write that, so it proves nothing."""
    found = _SIGNATURE.fullmatch(signature) if len(signature) <= MAX_BYTES else None
    raw = base64.b64decode(re.sub(rb"\s", b"", found[1]), validate=True) if found else b""
    if raw[:10] != b"SSHSIG\0\0\0\1":
        raise ValueError("Not a signature")
    key, purpose, _, _, _ = _parts(raw[10:])
    return "ssh-ed25519 " + base64.b64encode(key).decode(), purpose.decode("ascii")


def _environment():
    """Only what Windows needs. Without ProgramData version 8.1 fails without a word. The agent leads nowhere on purpose."""
    return {**{k: os.environ[k] for k in ("SystemRoot", "ProgramData", "TEMP", "TMP") if k in os.environ},
            "SSH_AUTH_SOCK": "none/no-agent", "SSH_ASKPASS_REQUIRE": "never"}


def _verify(program, data, signature, key):
    """True, False, or None if the program did not run."""
    try:
        with tempfile.TemporaryDirectory() as folder:
            sig, allowed = Path(folder, "file.sig"), Path(folder, "allowed")
            sig.write_bytes(signature)
            allowed.write_bytes(f'{_WHO} namespaces="{PURPOSE}" {key}\n'.encode())
            done = subprocess.run([program, "-Y", "verify", "-f", str(allowed), "-I", _WHO, "-n", PURPOSE, "-s", str(sig)],
                                  input=data, capture_output=True, timeout=20, env=_environment(), cwd=folder)
            return done.returncode == 0 and done.stdout.startswith(b"Good ")
    except (OSError, subprocess.SubprocessError):
        return None


def works(program) -> bool:
    """It accepts a signature that is known to be good and refuses it for other bytes. Otherwise its word means nothing."""
    data, key, signature = _TEST
    return (Path(program).is_absolute() and _verify(program, data, signature, key) is True
            and _verify(program, data + b".", signature, key) is False)


def check(data: bytes, signature, key, program=PROGRAM) -> str:
    """``signed``, or why not. Only ``signed`` means that the holder of this key signed exactly these bytes."""
    if signature is None:
        return "no_signature"
    try:
        named, purpose = _states(signature)
    except (ValueError, struct.error):
        return "signature_unreadable"
    if named != key:
        return "other_key"
    if purpose != PURPOSE:
        return "other_purpose"
    good = _verify(program, data, signature, key) if works(program) else None
    return "signature_not_checked" if good is None else "signed" if good else "signature_does_not_fit"
