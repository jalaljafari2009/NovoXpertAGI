"""Coordinator's recount of the reader runs of Scale 01."""
import json,sys,statistics as s
for n in (1000,10000,100000):
    A=[json.loads(l) for l in open(f"{sys.argv[1]}/{n}.jsonl")]; R=[r for r in A if r["kind"]=="item"]
    print(n,len(R),"equal",sum(r["equal"] and r["same_reading"] and r["B"]["sha"]==r["C"]["sha"] for r in R),"stores",A[-1]["stores_equal"],
      "calls",sum(r[a]["reader_calls"] for r in R for a in "BC"),"bad",sum(bool(r[a][k]) for r in R for a in "BC" for k in("refused","fallback","truncated","error")),
      {a:(round(s.median(r[a]["reader_ns"] for r in R)/1e9,2),round(s.median(r[a]["store_ns"] for r in R)/1e9,2),sorted({r[a]["answer"] for r in R}),sorted({r[a]["profile_used"] for r in R})) for a in "BC"})
