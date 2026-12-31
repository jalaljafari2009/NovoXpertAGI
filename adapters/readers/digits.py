# SPDX-License-Identifier: MIT
"""Thirty decimal digits of exactly these bytes, for two people to compare in a call.

They are about 100 bits of a SHA-256. A purpose stands before the bytes, so that the digits of a file never fit a key.
"""
from hashlib import sha256
import re

FILE = "novoxpert.file-digits/1"


def _groups(plain):
    return " ".join(plain[i:i + 5] for i in range(0, 30, 5))


def digits(data: bytes, purpose=FILE) -> str:
    number = int.from_bytes(sha256(purpose.encode() + b"\n" + data).digest(), "big")
    return _groups(f"{number % 10 ** 30:030d}")


def typed_digits(text):
    """What a person typed, in the same form. None if it is not all of them. Spaces and dashes do not matter."""
    plain = re.sub(r"[\s\u2010-\u2015-]", "", text)
    # int: also from a keyboard with other digits, for example Persian ones.
    return _groups("".join(str(int(c)) for c in plain)) if re.fullmatch(r"\d{30}", plain) else None
