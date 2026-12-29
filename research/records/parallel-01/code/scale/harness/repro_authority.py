"""Minimal reproduction: the native journal lets anyone withdraw any source. python -B repro_authority.py   Memory only, invented records."""
from adapter import World, Key
w = World(":memory:")
key = lambda store: Key("owner", store, "example/1", "r1", 1)
say = {"provider": "example"}
for store in ("node-a", "node-b"):
    w.admit_evidence(key(store), "observation", "scope", {"from": store}, say, "supported", root="event:" + store)
live = lambda: [r["origin"] for r in w.project("owner", "scope")["records"]]
print("before", live())
# The caller below holds neither source. Neither method takes a caller, KINTYPE neither can refuse one.
print("withdraw returned", w.withdraw("owner", "node-a", "node-a/r1", 1))
w.revoke_root("owner", "scope", "event:node-b")
print("after", live())
assert live() == []
