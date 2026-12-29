"""Events of the lanes in the form of Scale's adapter. Pure functions, standard library only; imports no store.
A field without a place in Scale's form is named in MAPPING. An unknown field, kind or type stops the step with its name: nothing is dropped in silence."""
OWNER = "cli-owner"
PACKET, LINK, RULE, REGISTER = "private/p01-rule-evidence/1", "novoxpert.reading-relation/1", "novoxpert.composition-rule/1", "integ-register"
EVIDENCE = {"schema", "kind", "publisher", "lineage", "revision", "scope", "sequence", "tag", "coordinates", "worlds_digest", "compatible", "votes", "root", "mechanism", "ancestry", "valid_until", "evidence"}
WITHDRAWAL = {"schema", "kind", "publisher", "lineage", "revision", "scope", "sequence", "tag"}

# field: (where it goes, how well)       exact = same meaning in Scale; carried = stored, but Scale acts on it nowhere; changed = another meaning; none = no place
MAPPING = {
    "schema": ("key[1]", "exact"), "kind": ("op and kind", "exact"), "publisher": ("key[0] as peer:<publisher>; also the holder that may withdraw", "exact"),
    "lineage": ("key[2]", "exact"), "revision": ("key[3]", "exact"), "scope": ("scope; one integration scope stands for the packet scope, whose name is kept in the payload", "changed"),
    "root": ("root", "exact"), "coordinates": ("payload", "carried"), "worlds_digest": ("payload and content", "carried"), "compatible": ("payload and content", "carried"), "votes": ("payload and content", "carried"),
    "mechanism": ("provenance", "carried"), "ancestry": ("provenance", "carried"), "valid_until": ("payload", "carried"), "evidence": ("payload", "carried"),
    "sequence": ("not delivered: transport order", "none"), "tag": ("not delivered: checked by the receiving site before the mapping", "none"),
    "candidate rule (type level)": ("one lesson per pair of words, clauses = the supports, quorum 2", "changed"),
    "candidate state `proposed`": ("`supported`: Scale's question code reads supported rules only. The copy of the store and the scope are the research fork; nothing is promoted in a store of record", "changed"),
    "read link": ("observation with its own origin; the reader margin is the score", "exact"),
    "reason of abstention": ("Scale knows missing and conflict, not `tie` or `no path`", "changed"),
    "cheapest proof": ("Scale composes every simple path of at most 4 links and calls two results a conflict; the native solver takes the cheapest proof of any length", "changed")}
CANNOT = {"valid_until": "Scale has no clock: an expired event stays live", "compatible, votes": "Scale cannot form the rule from the events; the rule arrives as a finished lesson with its supports, formed at D",
          "candidate state `proposed`": "a proposal is never used by Scale's question code", "sequence, tag": "no place; authenticity is not checked by the store", "links beyond 4": "MAX_HOPS of Scale's composition"}


class Unmapped(Exception):
    """BLOCKED: names the field."""


def _fields(event, want):
    if odd := sorted(set(event) ^ want):
        raise Unmapped("no agreed place for: " + ", ".join(odd))


def holder(publisher):
    return "peer:" + publisher


def to_scale(event, scope=None):
    """One packet of Collective as one operation of Scale's log."""
    if event.get("schema") != PACKET or event.get("kind") not in ("evidence", "withdrawal"):
        raise Unmapped("schema or kind")
    store, line = holder(event["publisher"]), event["lineage"]
    if event["kind"] == "withdrawal":
        _fields(event, WITHDRAWAL)
        return dict(op="withdraw", origin=store, lineage=store + "/" + line, revision=event["revision"], by=event["publisher"])
    _fields(event, EVIDENCE)
    said = {k: event[k] for k in ("worlds_digest", "coordinates", "compatible", "votes")}
    return dict(op="admit", key=[store, PACKET, line, event["revision"]], kind="observation", scope=scope or event["scope"], payload=dict(said, valid_until=event["valid_until"], evidence=event["evidence"], packet_scope=event["scope"]),
                provenance=dict(provider="peer-packet", mechanism=event["mechanism"], ancestry=event["ancestry"]), state="supported", root=event["root"], content=said)


def link(scope, story, link_, score):
    """One read link. People are positions of one story: no name leaves the reading."""
    a, b, w = link_
    who = lambda p: f"{story}.{p}"
    return dict(op="admit", key=["ergt:integ", LINK, f"{story}-{a}-{b}", 1], kind="observation", scope=scope, payload=dict(head=who(a), relation=w, tail=who(b), span=None, score=score, source=story, contested=False),
                provenance=dict(provider="ergt", reader="21101-B"), state="supported", root=f"read:{story}:{a}:{b}")


def words_of(types, words, word_of):
    """The word pairs of one typed rule: {(first word, second word): result word}. The sex of the result is that of the second word."""
    (a, b), v = types
    return {(x, y): word_of[v, words[y][1]] for x in sorted(words) if words[x][0] == a for y in sorted(words) if words[y][0] == b}


def known_rule(scope, pair, result):
    return dict(op="admit", key=[REGISTER, RULE, f"{scope}/{pair[0]}/{pair[1]}", 1], kind="lesson", scope=scope, payload=dict(compose=list(pair), result=result), provenance=dict(provider="known part of the table"), state="supported")


def candidate(scope, rid, pair, result, supports, revision):
    """One word pair of an admitted candidate. supports: every minimal set of origins."""
    if not supports or any(len(set(c)) < 2 for c in supports):
        raise Unmapped("supports: a candidate needs sets of two origins")
    return dict(op="admit", key=["candidate-rules", RULE, f"{scope}/{pair[0]}/{pair[1]}", revision], kind="lesson", scope=scope, payload=dict(compose=list(pair), result=result, rid=rid, local_state="proposed"),
                provenance=dict(provider="local-rule", verifier="two-origin gate"), state="supported", clauses=[sorted(c) for c in supports], quorum=2)


def authority(publishers):
    return {**{holder(p): p for p in publishers}, "ergt:integ": "integ-reader", REGISTER: "integ-owner", "candidate-rules": "integ-owner"}
