"""Coordinator's own recount of Scale 01 from the raw rows. Standard library; shares no code with the lane."""
import json,glob,os,re,math,statistics as st,hashlib,sys
R=sys.argv[1]
def p(v,q): v=sorted(v); return v[max(0,math.ceil(q*len(v))-1)]
allc={}
for n in (1000,10000,100000):
    loc,hub,rule,diff,evs,share,bl,look=[],[],[],0,0,[],[],[]
    for o in (1,2,3):
        d=f"{R}/{n}-{o}"; raw=open(d+"/rows.jsonl","rb").read(); done=json.load(open(d+"/done.json"))
        assert hashlib.sha256(raw).hexdigest()==done["rows_sha256"],d
        rows=[json.loads(x) for x in raw.splitlines()]; L=[]
        diff+=sum("diff" in json.dumps(r).lower() for r in rows)+len([f for f in os.listdir(d) if "diff" in f.lower()])
        for r in rows:
            if r["kind"]=="event" and not r["probe"]:
                evs+=1; c=r["C"]["ns"]/1e6; k=r["cls"]
                g="hub" if "hub" in k else "rule" if "shared" in k else "loc"
                {"hub":hub,"rule":rule,"loc":loc}[g].append(c)
                if g=="loc": L.append(c); bl.append(r["B"]["ns"]/1e6)
                if g=="hub": share.append(r["changed"]/r["goals"])
        lk=[r["C"]["ns"]/1e6 for r in rows if r["kind"]=="lookup" and isinstance(r.get("C"),dict)]; look+=lk
        print(n,o,"rows",len(rows),"local p95",round(p(L,.95),1),"lookup p95",round(p(lk,.95),2) if lk else None)
    print(n,"events",evs,"diff",diff,"C local",len(loc),round(st.median(loc),1),round(p(loc,.95),1),"hub",len(hub),round(st.median(hub)),round(p(hub,.95)),"rule",len(rule),round(p(rule,.95)),"share min",round(min(share),4),"B local p95",round(p(bl,.95)),"lookup",len(look),round(p(look,.95),2) if look else None)
    allc[n]=p(loc,.95)
print("ratio",allc[100000]/allc[1000])
