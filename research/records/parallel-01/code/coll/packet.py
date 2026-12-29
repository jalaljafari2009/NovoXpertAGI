"""The research packet private/p01-rule-evidence/1: a closed list of typed synthetic fields. Standard library only; no file, no store.
Not a product format. The tag is an HMAC with fixture keys that every receiver also holds: an UNAUTHENTICATED STUB, it proves nothing outside this simulation."""
import hashlib, hmac, json, re
SCHEMA = "private/p01-rule-evidence/1"
LIMIT, WORLDS = 4096, 81
BASE = {"schema", "kind", "publisher", "lineage", "revision", "scope"}
WITHDRAWAL = BASE | {"sequence", "tag"}
EVIDENCE = WITHDRAWAL | {"coordinates", "worlds_digest", "compatible", "votes", "root", "mechanism", "ancestry", "valid_until", "evidence"}
RID, H = r"rule-[0-9a-f]{16}", r"[0-9a-f]"
SHAPE = {k: re.compile(v) for k, v in dict(publisher=rf"pub-{H}{{12}}", lineage=rf"ev-{H}{{16}}|cp-{H}{{12}}-{H}{{8}}", scope=rf"sc-{H}{{32}}", tag=rf"hmac-stub:{H}{{64}}", worlds_digest=rf"{H}{{64}}", root=rf"fam-[a-z]{{1,3}}-{H}{{12}}(~[1-9][0-9]?)?", mechanism=r"[a-z0-9-]{1,40}", evidence=rf"sha256:{H}{{64}}").items()}
ANCESTOR = re.compile(r"(gen|table|impl):[a-z0-9-]{1,40}")
whole = lambda x, low, high: type(x) is int and low <= x <= high


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest(x):
    return hashlib.sha256(canonical(x).encode()).hexdigest()


def copy_name(root, name):
    """Lineage of a republished copy. The name is bound to the origin, KINTYPE one lineage can never speak for two origins."""
    return f"cp-{digest(['copy of', root])[:12]}-{digest(['name', name])[:8]}"


def problem(p):
    """None, or why this is not a packet. Every unknown field, type, order or size is refused."""
    if type(p) is not dict or p.get("schema") != SCHEMA or p.get("kind") not in ("evidence", "withdrawal"):
        return "schema"
    if set(p) != (EVIDENCE if p["kind"] == "evidence" else WITHDRAWAL):
        return "fields"
    if len(canonical(p)) > LIMIT:
        return "size"
    if any(k in p and not (type(p[k]) is str and r.fullmatch(p[k])) for k, r in SHAPE.items()):
        return "shape"
    if not whole(p["revision"], 1, 10 ** 6) or not whole(p["sequence"], 1, 10 ** 9):
        return "number"
    if p["kind"] == "withdrawal":
        return None
    c, v, w = p["coordinates"], p["votes"], p["compatible"]
    if type(c) is not list or not 1 <= len(c) <= 4 or any(type(x) is not str or not re.fullmatch(RID, x) for x in c) or len(set(c)) != len(c):
        return "coordinates"
    rising = lambda x: type(x) is list and all(whole(i, 0, WORLDS - 1) for i in x) and all(a < b for a, b in zip(x, x[1:]))
    if not rising(w) or not w or type(v) is not dict or not set(v) <= set(c) or any(not rising(x) or not x or not set(x) <= set(w) for x in v.values()):
        return "worlds"
    a = p["ancestry"]
    if type(a) is not list or not 1 <= len(a) <= 8 or any(type(x) is not str or not ANCESTOR.fullmatch(x) for x in a) or a != sorted(set(a)):
        return "ancestry"
    if p["lineage"].startswith("cp-") and p["lineage"][:15] != copy_name(p["root"], "")[:15]:
        return "copy of another origin"
    return None if whole(p["valid_until"], 1, 10 ** 6) else "number"


def tag(p, key):
    return "hmac-stub:" + hmac.new(key.encode(), canonical({k: v for k, v in p.items() if k != "tag"}).encode(), hashlib.sha256).hexdigest()


def seal(p, key):
    p = {k: v for k, v in p.items() if k != "tag"}
    return dict(p, tag=tag(p, key))


def genuine(p, key):
    return hmac.compare_digest(p["tag"], tag(p, key))


def content(p):
    """What the event says, without name, author, time or number: two copies of one origin must agree on it."""
    return dict(worlds_digest=p["worlds_digest"], coordinates=p["coordinates"], compatible=p["compatible"], votes=p["votes"])


TERM = re.compile(r"t[0-9]{1,3}")


def summary_problem(s):
    """Selection summaries stay inside the group A, B, C: forecasts with opaque word numbers. Closed list as well. uid is the opaque question id."""
    if type(s) is not dict or set(s) != {"schema", "rows"} or s["schema"] != "private/p01-selection/1" or type(s["rows"]) is not list:
        return "schema"
    for r in s["rows"]:
        if type(r) is not dict or set(r) != {"uid", "root", "position", "terms", "traces"} or type(r["uid"]) is not str or not re.fullmatch(rf"{H}{{12}}", r["uid"]) or not SHAPE["root"].fullmatch(r["root"]) or not whole(r["position"], 0, 10 ** 4):
            return "row"
        if len(r["terms"]) != len(r["traces"]) or any(t is not None and not (type(t) is str and TERM.fullmatch(t)) for t in r["terms"]) or any(type(x) is not list or any(not whole(i, 0, 3) for i in x) for x in r["traces"]):
            return "row"
    return None
