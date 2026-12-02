"""Owner-mediated Codex artifact import and explicit cognitive comparisons."""
import json
from pathlib import Path
from .common import *
def import_review(path):
    obj=json.loads(Path(path).read_text(encoding="utf8"));tid=obj["task"]
    if not isinstance(tid,str) or len(tid)!=24 or not all(c in "0123456789abcdef" for c in tid):raise ValueError("Invalid task ID")
    request=json.loads((home()/"handoff"/(tid+".json")).read_text(encoding="utf8"))
    payload=request["payload"];text=obj["text"];model=obj["model"]
    if obj.get("snapshot")!=payload["snapshot"] or not isinstance(text,str) or not 1<=len(text)<=6000 or not isinstance(model,str) or len(model)>100:raise ValueError("Review does not match source snapshot")
    stance=obj.get("stance","UNKNOWN")
    if stance not in ("HOME","DRAW","AWAY","INSUFFICIENT","UNKNOWN"):raise ValueError("Unknown assessment")
    with database() as db:
        t=db.execute("SELECT fixture,input_hash FROM tasks WHERE id=? AND actor='CODEX_AGENT' AND state='READY'",(tid,)).fetchone()
        if not t:raise ValueError("Unknown Codex request")
        out=dict(actor="Codex",model=model,timestamp=now(),snapshot=payload["snapshot"],text=text,evidence=payload["evidence"],classification="INTERPRETATION",limitations=obj.get("limitations",[]),stance=stance)
        db.execute("INSERT INTO analyses VALUES(?,?,?,?,?,?)",(tid,t["fixture"],now(),"codex",json.dumps(payload["delta"]),json.dumps(out)))
        db.execute("UPDATE tasks SET state='COMPLETE',output_hash=?,finished_at=?,payload=? WHERE id=?",(fingerprint(out),now(),json.dumps(out),tid))
    return out

def compare(fid):
    with database() as db:
        rows=[json.loads(r[0]) for r in db.execute("SELECT output FROM analyses WHERE fixture=? ORDER BY created_at DESC LIMIT 8",(fid,))]
    actors={x["actor"] for x in rows}
    return {"state":"NEED MORE EVIDENCE" if len(actors)<2 else "REVIEW DISAGREEMENT","analyses":rows,"reason":"Read each interpretation with its evidence and timestamp. Different snapshots may explain different conclusions."}

def movements(fid):
    with database() as db:
        rows=db.execute("SELECT provider,book,observed_at,prices FROM markets WHERE fixture=? ORDER BY provider,book,observed_at,id",(fid,)).fetchall()
    last={};changes=[]
    for r in rows:
        key=(r["provider"],r["book"]);p=json.loads(r["prices"])["prices"]
        if key in last and last[key]!=p:changes.append({"provider":key[0],"book":key[1],"at":r["observed_at"],"before":last[key],"after":p})
        last[key]=p
    return changes

