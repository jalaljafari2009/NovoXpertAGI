# SPDX-License-Identifier: MIT
"""Diagnose before asking (design 3.0, section 9). Local only, teacher budget zero.

diagnose() lists candidate causes of a failed check in a fixed, transparent order
and names the cheapest observation that would separate the leading rivals. A
question is only drafted locally. A scripted local teacher can be consulted when
the owner sets a positive budget; its reply is stored as an inert, scoped proposal
that cannot change any decision until independent evidence promotes it.
"""
from __future__ import annotations

from .world import Key, World

DEFAULT_TEACHER_BUDGET = 0
EXPLORATION_SHARE = 0.0  # Off on user machines.
PRIVATE_GAPS = frozenset({"contract", "issuer_identity", "balance"})


def discriminating_case(rivals, cases):
    """The cheapest case on which the two named rivals predict different outcomes.

    rivals: {name: callable(case) -> prediction}, exactly two entries.
    cases: candidate cases, each with a "cost". Returns (case, predictions) or None.
    """
    if len(rivals) != 2:
        raise ValueError("Compare exactly two rivals")
    (a, fa), (b, fb) = sorted(rivals.items())
    for case in sorted(cases, key=lambda c: (c["cost"], c["name"])):
        left, right = fa(case), fb(case)
        if left != right:
            return case, {a: left, b: right}
    return None


def diagnose(failure: dict) -> dict:
    """Return candidate causes, most local first, and what would settle each."""
    causes = []
    if failure.get("access_revoked"):
        causes.append({"cause": "revoked_access", "settle": "ask_owner", "observable": True})
    if failure.get("retrieval_stale"):
        causes.append({"cause": "stale_retrieval", "settle": "rebuild_projection",
                       "observable": True})
    if failure.get("excluded_scope"):
        causes.append({"cause": "excluded_scope", "settle": "ask_owner", "observable": True})
    if failure.get("reading_ambiguous"):
        causes.append({"cause": "misread_identity", "settle": "reread_smallest_span",
                       "observable": True})
    if failure.get("contract_known") is False:
        causes.append({"cause": "missing_premise:contract", "settle": "ask_owner",
                       "observable": True})
    observed, expected = failure.get("observed"), failure.get("expected")
    matching = sorted(n for n, v in failure.get("hypotheses", {}).items() if v == observed)
    if observed is not None and expected is not None and observed != expected and matching:
        causes.append({"cause": "missing_guard", "rivals": matching,
                       "settle": "discriminating_case", "observable": True})
    if not causes:
        causes.append({"cause": "legitimate_unknown", "settle": "abstain",
                       "observable": failure.get("observable", False)})
    return {"goal": failure.get("goal"), "causes": causes,
            "first": causes[0]["settle"], "trace_is_explanation": False}


def draft_question(gap: str, permitted_context: dict, budget=DEFAULT_TEACHER_BUDGET) -> dict:
    """A local draft. A private gap is routed to the owner, never to a teacher."""
    if not isinstance(gap, str) or not gap.strip():
        raise ValueError("Name the gap")
    if gap in PRIVATE_GAPS:
        return {"route": "owner", "status": "draft_only", "sent": False,
                "question": f"Please confirm the local fact: {gap}."}
    allowed = sorted(k for k, v in permitted_context.items() if v is True)
    text = (f"Give a minimal observable difference that settles '{gap}', "
            "and one example where that observation would be insufficient.")
    return {"route": "teacher", "status": "draft_only" if budget <= 0 else "ready",
            "sent": False, "context_fields": allowed, "question": text}


def ask_local_teacher(world: World, owner, draft, teacher, budget, revision=1):
    """Consult one scripted local teacher at most once. Store the reply as a proposal."""
    if draft["route"] != "teacher" or budget <= 0:
        return {"status": "not_sent", "calls": 0}
    reply = teacher(draft["question"])
    if not isinstance(reply, str) or not reply.strip():
        return {"status": "unknown_to_source", "calls": 1}
    key = Key(owner, "local-teacher", "novoxpert.teacher-reply/1", "q:" + draft["question"][:80],
              revision)
    world.admit(key, "lesson", "teacher-replies", {"reply": reply.strip()},
                {"provider": "local-teacher", "verified": False})
    return {"status": "proposal", "calls": 1, "key": key}


def question_priority(goals_helped, error_reduction, answerable, ask_cost, verify_cost):
    """Transparent first policy: expected verified repairs per unit of total cost."""
    if min(goals_helped, error_reduction, answerable) < 0 or ask_cost + verify_cost <= 0:
        raise ValueError("Counts must be nonnegative and cost positive")
    return goals_helped * error_reduction * answerable / (ask_cost + verify_cost)
