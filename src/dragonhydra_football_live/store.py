import hashlib,json,math,unicodedata
from datetime import datetime,UTC
from .common import *
from .models import alias,market,calculate_probabilities

def label(c,n):return " ".join(unicodedata.normalize("NFC",alias(c,n)).casefold().split())

def record(db,p,x,capture,seen,received):
    if x.get("sport")!="soccer":raise ValueError("SPORT_EXCLUDED")
    pid=x["pid"];comp=x["competition_id"];kick=timestamp(x["event_at"])
    if not all(isinstance(i,str) and i.strip() and len(i)<=320 for i in [pid,comp,x["home"],x["away"],x["competition"],kick]):raise ValueError("IDENTITY_MISSING")
    if label(comp,x["home"])==label(comp,x["away"]):raise ValueError("AMBIGUOUS_TEAM")
    if x["home_id"] and x["home_id"]==x["away_id"]:raise ValueError("AMBIGUOUS_TEAM_ID")
    score=x.get("score")
    if score is not None:
        if len(score)!=2 or not all(str(i).isdigit() and 0<=int(i)<=100 for i in score):raise ValueError("INVALID_SCORE")
        score=list(map(int,score))
    prices=[(o[0],market(o[1]),timestamp(o[2]) if len(o)>2 and o[2] else seen) for o in x.get("markets",[])]
    db.execute("INSERT OR IGNORE INTO competitions VALUES(?,?,?)",(comp,x["competition"],x["country"]))
    matched=db.execute("SELECT f.* FROM identities i JOIN fixtures f ON f.id=i.fixture WHERE i.provider=? AND i.pid=?",(p,pid)).fetchone()
    names=[label(comp,x[s]) for s in ("home","away")]
    refs=[str(x[s+"_id"] or names[i]) for i,s in enumerate(("home","away"))]
    known=[db.execute("SELECT team_id FROM aliases WHERE provider=? AND competition=? AND provider_id=?",(p,comp,v)).fetchone() for v in refs]
    if not matched:
        candidates=db.execute("""SELECT f.*,h.name hn,a.name an FROM fixtures f JOIN teams h ON h.id=f.home JOIN teams a ON a.id=f.away
          WHERE f.competition=? AND abs((julianday(f.event_at)-julianday(?))*1440)<=90""",(comp,kick))
        pairs=[v for v in candidates if [label(comp,v["hn"]),label(comp,v["an"])]==names]
        if len(pairs)>1:raise ValueError("AMBIGUOUS_FIXTURE")
        matched=pairs[0] if pairs else None
    if matched and matched["competition"]!=comp:raise ValueError("COMPETITION_CHANGED")
    teams=[]
    for i,s in enumerate(("home","away")):
        tid=known[i][0] if known[i] else matched[s] if matched else ident(p,comp,refs[i])
        if matched and matched[s]!=tid:raise ValueError("TEAM_ID_CONFLICT")
        if matched and not known[i]:
            old=db.execute("SELECT name FROM teams WHERE id=?",(tid,)).fetchone()
            if not old or label(comp,old[0])!=names[i]:raise ValueError("AMBIGUOUS_TEAM")
            same=db.execute("SELECT provider_id FROM aliases WHERE team_id=? AND provider=? AND competition=?",(tid,p,comp)).fetchall()
            if same and refs[i] not in [r[0] for r in same]:raise ValueError("AMBIGUOUS_PROVIDER_ID")
        db.execute("INSERT OR IGNORE INTO teams VALUES(?,?)",(tid,x[s]))
        db.execute("INSERT OR IGNORE INTO aliases VALUES(?,?,?,?,?)",(p,comp,refs[i],x[s],tid))
        teams.append(tid)
    fid=matched["id"] if matched else ident(p,pid)
    db.execute("INSERT OR IGNORE INTO fixtures VALUES(?,?,?,?,?,?)",(fid,comp,*teams,kick,x["season"]))
    db.execute("INSERT OR IGNORE INTO identities VALUES(?,?,?)",(p,pid,fid))
    previous=db.execute("SELECT event_at,status,score,observed_at FROM revisions WHERE fixture=? AND provider=? ORDER BY observed_at DESC,id DESC LIMIT 1",(fid,p)).fetchone()
    if previous is None or (datetime.fromisoformat(seen)>=datetime.fromisoformat(previous["observed_at"]) and (kick,x["status"],score)!=(previous["event_at"],previous["status"],json.loads(previous["score"]))):
        db.execute("INSERT OR IGNORE INTO observation_changes(kind,fixture,provider,capture,source_at,detected_at) VALUES('fixture',?,?,?,?,?)",(fid,p,capture,seen,received))
    db.execute("INSERT OR IGNORE INTO revisions(fixture,capture,provider,pid,event_at,status,score,observed_at,available_at,normalized_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(fid,capture,p,pid,kick,x["status"],json.dumps(score),seen,received,now()))
    # Use the most recent timestamped report. Keep every provider's different kickoff in revisions.
    latest=db.execute("SELECT event_at FROM revisions WHERE fixture=? ORDER BY observed_at DESC,provider LIMIT 1",(fid,)).fetchone()
    db.execute("UPDATE fixtures SET event_at=? WHERE id=?",(latest[0],fid))
    for entry,(book,quote,t) in zip(x.get("markets",()),prices):
        prior=db.execute("SELECT prices,observed_at FROM markets WHERE fixture=? AND provider=? AND book=? ORDER BY observed_at DESC,id DESC LIMIT 1",(fid,p,book)).fetchone()
        changed=prior is None or json.loads(prior["prices"])["prices"]!=quote["prices"]
        if changed and (prior is None or datetime.fromisoformat(t)>=datetime.fromisoformat(prior["observed_at"])):
            db.execute("INSERT OR IGNORE INTO observation_changes(kind,fixture,provider,book,capture,source_at,detected_at) VALUES('market',?,?,?,?,?,?)",(fid,p,book,capture,t,received))
        if not changed and not (len(entry)>2 and entry[2]):
            # Re-reading an unchanged price with no independent quote clock cannot rejuvenate it.
            continue
        db.execute("INSERT OR IGNORE INTO markets(fixture,book,provider,observed_at,capture,prices) VALUES(?,?,?,?,?,?)",(fid,book,p,t,capture,json.dumps(quote)))
    return fid

def read_fixtures(db,view="month",fid=None,zone=None):
    where="f.id=?" if fid else "f.event_at>=? AND f.event_at<?"
    args=(fid,) if fid else day_bounds(view,zone or settings(db)["timezone"])
    items={}
    for v in db.execute("""SELECT f.id,f.competition competition_id,c.name competition,c.country,h.name home,a.name away,f.event_at,f.season
        FROM fixtures f JOIN competitions c ON c.id=f.competition JOIN teams h ON h.id=f.home JOIN teams a ON a.id=f.away WHERE """+where+" ORDER BY f.event_at,c.name,h.name",args):
        items[v["id"]]={**v,"evidence":[],"market":[],"conflicts":[]}
    if not items:
        seed=BASE/"data/seed.json"
        if not seed.exists() or view=="live" and not fid:return []
        cached=db.execute("SELECT payload FROM portable_projection WHERE id=1").fetchone()
        if cached:
            rows=json.loads(cached[0])
        else:
            rows=json.loads(seed.read_text(encoding="utf8"))["fixtures"]
            db.execute("INSERT OR IGNORE INTO portable_projection VALUES(1,?)",(json.dumps(rows),))
        return [{**v,"cached":True,"freshness":"STALE"} for v in rows if (v["id"]==fid if fid else args[0]<=v["event_at"]<args[1])]
    # Join the indexed date selection to the evidence tables once per view.
    selector="SELECT f.id FROM fixtures f WHERE "+where
    for rev in db.execute("""SELECT * FROM (SELECT r.fixture,r.provider,r.pid,r.event_at,r.status,r.score,r.observed_at,r.available_at,r.normalized_at,c.retrieved_at,c.url,c.hash,c.parser,
      row_number() OVER(PARTITION BY r.fixture,r.provider ORDER BY r.observed_at DESC,r.id DESC) rn
      FROM revisions r JOIN captures c ON c.id=r.capture WHERE r.fixture IN ("""+selector+")) WHERE rn=1 ORDER BY observed_at DESC,provider",args):
        e=dict(rev);e.pop("rn");e["score"]=json.loads(e["score"]);items[e["fixture"]]["evidence"].append(e)
    for q in db.execute("""SELECT * FROM (SELECT m.*,row_number() OVER(PARTITION BY fixture,provider,book ORDER BY observed_at DESC,id DESC) rn FROM markets m WHERE fixture IN ("""+selector+")) WHERE rn=1 ORDER BY observed_at DESC,book",args):
        items[q["fixture"]]["market"].append(dict(provider=q["provider"],book=q["book"],observed_at=q["observed_at"],freshness=freshness(q["observed_at"],"MARKET"),**json.loads(q["prices"])))
    result=[]
    for v in items.values():
        ev=v["evidence"]
        if not ev:continue
        best=next((e for e in ev if e["status"] not in ("FIXTURE LISTED","UNKNOWN")),ev[0])
        for field in ("event_at","score","status"):
            values={str(e[field]) for e in ev if e[field] is not None and e[field] not in ("UNKNOWN","FIXTURE LISTED")}
            if len(values)>1:v["conflicts"].append(field)
        v.update(status=best["status"],score=best["score"],observed_at=best["observed_at"],freshness=freshness(best["observed_at"],best["status"]))
        if view=="live" and not fid and v["freshness"]!="LIVE":continue
        v["model"]=calculate_probabilities(v)
        if v["model"].get("probabilities"):
            for q in v["market"]:q["delta"]=[a-b for a,b in zip(v["model"]["probabilities"],q["normalized"])]
        result.append(v)
    return result

