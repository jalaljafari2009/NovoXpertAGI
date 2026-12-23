# SPDX-License-Identifier: MIT
"""Fixture-only material for the design 3.0 rehearsal. Invented data, integer units.

Everything here is a test double. The shop is an in-memory toy with a read-only
state inspector. The readings are authored by hand for the FixtureReader, so any
decision built on them reports ``provider == "fixture"``. Nothing in this module
may be used for user inputs, scores or release evidence.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .reader import Binding, FixtureReader, Reading, Region

TASK = "shop_receipts"


@dataclass(frozen=True)
class Message:
    """One order message as the shop receives it. issuer None means unknown."""
    issuer: str | None
    number: int
    amount: int
    endpoint: str = "api"


# How an implementation identifies a repeat. "issuer_and_number" is correct when
# numbers are shop-local, "number_only" is the plausible wrong fix and "none" is the
# defective retry that debits twice while returning the same receipt.
IMPLEMENTATIONS = ("issuer_and_number", "number_only", "none")


@dataclass
class Shop:
    balance: int
    implementation: str
    _seen: set = field(default_factory=set)

    def __post_init__(self):
        if self.implementation not in IMPLEMENTATIONS:
            raise ValueError("Unknown implementation")

    def submit(self, message: Message) -> str:
        key = {"issuer_and_number": (message.issuer, message.number),
               "number_only": message.number, "none": object()}[self.implementation]
        if key not in self._seen:
            self._seen.add(key)
            self.balance -= message.amount
        return "r" + str(message.number)  # The receipt never reveals the debit.

    def inspect(self) -> int:
        """The trusted, read-only state inspector."""
        return self.balance


def region_and_reading(messages, source="receipts") -> tuple[Region, Reading]:
    """Render receipts as text and author the matching fixture reading by hand."""
    lines, bindings, offset = [], [], 0
    for index, m in enumerate(messages):
        mid = f"msg:{index}"
        parts = [("receipt r" + str(m.number), "receipt", "r" + str(m.number)),
                 (" order " + str(m.number), "order_number", str(m.number)),
                 (" amount " + str(m.amount), "amount", str(m.amount)),
                 (" via " + m.endpoint, "via_endpoint", m.endpoint)]
        if m.issuer is not None:
            parts.insert(1, (" from " + m.issuer, "issued_by", m.issuer))
        for text, relation, value in parts:
            bindings.append(Binding(mid, value, relation, (offset, offset + len(text))))
            offset += len(text)
        lines.append("".join(p[0] for p in parts))
        offset += 1  # newline
    text = "\n".join(lines) + "\n"
    region = Region(source, text, TASK)
    return region, Reading(source, tuple(bindings))


def fixture_for(messages, source="receipts", *, ambiguous_issuer=None):
    """A FixtureReader that knows exactly this one region.

    ambiguous_issuer: a message index whose issuer is read with a competing binding.
    """
    region, reading = region_and_reading(messages, source)
    if ambiguous_issuer is not None:
        mid = f"msg:{ambiguous_issuer}"
        rival = tuple(Binding(b.head, b.tail if b.relation != "issued_by" else "relay-x",
                              b.relation, b.span) for b in reading.bindings if b.head == mid)
        reading = Reading(reading.source, reading.bindings, (rival,), ("issuer:" + mid,))
    return region, FixtureReader({region.digest: reading})
