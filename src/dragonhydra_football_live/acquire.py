import contextlib,email.utils,gzip,json,os,re,threading,time
from datetime import UTC,datetime
from urllib.error import HTTPError
from urllib.parse import parse_qsl,urlsplit,urlunsplit,urlencode
from .common import *
from . import providers
from .store import record
LOCK=threading.Lock()
import uuid

def safe_url(url):
    parts=urlsplit(url)
    pars=[(k,v) for k,v in parse_qsl(parts.query) if k.lower() not in ("apikey","api_token","key","token")]
    return urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(pars),""))
def source_status(db):
    statuses={r["provider"]:dict(r) for r in db.execute("SELECT * FROM sources")}
    cfg=settings(db)
    out=[]
    for p,(name,doc,key) in providers.SLOTS.items():
        s=statuses.get(p,{"state":"AUTH_REQUIRED" if key and not os.getenv(key) else "NOT_TESTED"})
        out.append({**s,"provider":p,"name":name,"docs":doc,"enabled":p not in cfg["disabled"],"key_status":("CONFIGURED" if os.getenv(key) else "AUTH_REQUIRED") if key else "PUBLIC"})
    return out
def publish_state(db,p,state,start,n,error=None):
    at=now()
    db.execute("""INSERT INTO sources VALUES(?,?,?,?,?,?,?) ON CONFLICT(provider) DO UPDATE SET state=excluded.state,last_try=excluded.last_try,
      last_success=coalesce(excluded.last_success,sources.last_success),latency_ms=excluded.latency_ms,fixtures=excluded.fixtures,error=excluded.error""",(p,state,at,at if state=="VERIFIED" else None,round((time.monotonic()-start)*1000),n,error))
    log("acquisition",provider=p,state=state,accepted=n,error=error)

def refresh(provider=None,day=None):
    if provider and provider not in providers.SLOTS:raise ValueError("Unknown provider")
    if not LOCK.acquire(False):return {"state":"RUNNING","providers":[]}
    try:
        owner=uuid.uuid4().hex
        with database() as db:
            db.execute("BEGIN IMMEDIATE");cfg=settings(db)
            lease=db.execute("SELECT expires FROM leases WHERE name=?",("acquisition",)).fetchone()
            if lease and lease[0]>time.time():return {"state":"RUNNING","providers":[]}
            db.execute("INSERT OR REPLACE INTO leases VALUES(?,?,?)",("acquisition",owner,time.time()+900))
        with database() as db:
            first_change=db.execute("SELECT coalesce(max(seq),0) FROM observation_changes").fetchone()[0]
        outcomes=[]
        for p in ([provider] if provider else providers.SLOTS):
            if p in cfg["disabled"]:continue
            start=time.monotonic();count=0;queries=0;used=0;acquired=0;state="VERIFIED";error=None;key=providers.SLOTS[p][2]
            try:
                if key and not os.getenv(key):state="AUTH_REQUIRED"
                else:
                    with database() as db:
                        cooldown=db.execute("SELECT until_utc FROM cooldowns WHERE provider=?",(p,)).fetchone()
                        if cooldown and cooldown[0]>time.time():
                            outcomes.append({"provider":p,"state":"RATE_LIMITED","cached":True});continue
                        prior=db.execute("SELECT state,last_try FROM sources WHERE provider=?",(p,)).fetchone()
                    if prior and prior["state"] in ("BLOCKED","RATE_LIMITED","UNAVAILABLE") and age(prior["last_try"])<3600:
                        outcomes.append({"provider":p,"state":prior["state"],"cached":True});continue
                    for url,headers,ttl in providers.requests_for(p,day):
                        clean=safe_url(url)
                        with database() as db:
                            old=db.execute("SELECT at FROM cache WHERE url=?",(clean,)).fetchone()
                        if old and age(old[0])<ttl:used+=1;continue
                        if queries:time.sleep(1)
                        queries+=1;raw,h=providers.fetch(url,headers);actual_url=clean
                        if p=="uk":
                            actual_url=providers.fixtures_link(raw.decode("latin1"));time.sleep(1);queries+=1;raw,h=providers.fetch(actual_url)
                        received=now();seen=received
                        for hk,hv in h.items():
                            if hk.lower()==("last-modified" if p=="uk" else "date"):
                                seen=timestamp(email.utils.parsedate_to_datetime(hv));break
                        digest=hashlib.sha256(raw).hexdigest();capture=ident(p,actual_url,received,digest)
                        if datetime.fromisoformat(seen)>datetime.fromisoformat(received):seen=received
                        if not key:
                            folder=home()/"captures";folder.mkdir(exist_ok=True)
                            dest=folder/(digest+".gz")
                            if not dest.exists():dest.write_bytes(gzip.compress(raw))
                        with database() as db:
                            db.execute("INSERT INTO captures VALUES(?,?,?,?,?,?,?)",(capture,p,actual_url,digest,received,seen,"dhfl/2"))
                            for x in providers.parse(p,raw):
                                db.execute("SAVEPOINT candidate")
                                try:record(db,p,x,capture,seen,received);count+=1
                                except (ValueError,TypeError,KeyError) as exc:
                                    db.execute("ROLLBACK TO candidate")
                                    db.execute("INSERT INTO validations(capture,reason,source_id) VALUES(?,?,?)",(capture,str(exc)[:90],str(x.get("pid",""))[:150]))
                                finally:db.execute("RELEASE candidate")
                            db.execute("INSERT OR REPLACE INTO cache VALUES(?,?,?,?)",(clean,p,received,ttl))
                        acquired+=1
            except HTTPError as exc:
                if exc.code==429:
                    retry=exc.headers.get("Retry-After","3600")
                    try:
                        until=time.time()+int(retry) if str(retry).isdigit() else email.utils.parsedate_to_datetime(retry).timestamp()
                    except (ValueError,TypeError):until=time.time()+3600
                    with database() as db:db.execute("INSERT OR REPLACE INTO cooldowns VALUES(?,?)",(p,until))
                state={401:"AUTH_REQUIRED",403:"BLOCKED",429:"RATE_LIMITED",451:"BLOCKED"}.get(exc.code,"UNAVAILABLE");error="ACCESS_BLOCKED" if state=="BLOCKED" else "HTTP_"+str(exc.code)
            except Exception as exc:
                state="UNAVAILABLE";error=type(exc).__name__
            if queries or state!="VERIFIED":
                with database() as db:publish_state(db,p,state,start,count,error)
            outcomes.append(dict(provider=p,state=state,fixtures=count,requests=queries,acquired=acquired,cached=used,error=error))
        files=sorted((home()/"captures").glob("*.gz"),key=lambda p:p.stat().st_mtime,reverse=True);total=0
        for path in files:
            total+=path.stat().st_size
            if total>cfg["cache_mb"]*1048576:path.unlink(missing_ok=True)
        with database() as db:
            updated=db.execute("SELECT count(DISTINCT fixture) FROM observation_changes WHERE seq>? AND kind='fixture'",(first_change,)).fetchone()[0]
            markets=db.execute("SELECT count(*) FROM observation_changes WHERE seq>? AND kind='market'",(first_change,)).fetchone()[0]
            acquisition=db.execute("SELECT max(retrieved_at) FROM captures").fetchone()[0]
        return {"state":"COMPLETE","finished_at":now(),"providers":outcomes,
                "fixtures_updated":updated,"market_snapshots_updated":markets,
                "http_requests":sum(s.get("requests",0) for s in outcomes),
                "successful_acquisitions":sum(s.get("acquired",0) for s in outcomes),
                "last_successful_acquisition":acquisition}
    finally:
        try:
            with database() as db:db.execute("DELETE FROM leases WHERE name=? AND owner=?",("acquisition",owner))
        finally:LOCK.release()

