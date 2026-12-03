"""Private football research workspaces. Observations never update fixture evidence."""
import hashlib
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import time
from datetime import datetime, timezone
from urllib.parse import urlencode, urlsplit

from .common import database

SITES = [
    ("ESPN Soccer", "https://www.espn.com/soccer/"),
    ("Football-Data", "https://www.football-data.co.uk/"),
    ("OpenLigaDB", "https://www.openligadb.de/"),
    ("FIFA", "https://www.fifa.com/"),
    ("UEFA", "https://www.uefa.com/"),
    ("Bundesliga", "https://www.bundesliga.com/"),
    ("Premier League", "https://www.premierleague.com/"),
    ("LaLiga", "https://www.laliga.com/"),
    ("Ligue 1", "https://ligue1.com/"),
    ("Serie A", "https://www.legaseriea.it/"),
]
FIELDS = ("title", "home", "away", "kickoff", "score", "status", "competition", "odds")
STATES = {"READY", "AUTH_REQUIRED", "BLOCKED", "UNAVAILABLE", "STALE", "NOT_TESTED"}
CONFIG = {"name", "url", "mode", "enabled", "api_base", "method", "headers", "query", "auth", "mapping", "refresh_interval"}


def url_parts(url):
    if not isinstance(url, str) or len(url) > 700 or re.search(r"[\x00-\x20\\]", url):
        raise ValueError("Invalid public URL")
    u = urlsplit(url)
    host = u.hostname or ""
    if (u.scheme != "https" or u.username is not None or u.password is not None or u.port not in (443, None)
            or u.query or u.fragment or not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", host)
            or host.endswith((".localhost", ".internal", ".local"))):
        raise ValueError("Use a public HTTPS URL without credentials or query")
    return u


def defaults():
    slots = {}
    for i, (name, url) in enumerate([*SITES, ("Custom source / API", "")], 1):
        key = f"WEB{i:02}" if i <= 10 else "CUSTOM11"
        slots[key] = dict(source_id=key, name=name, url=url, domain=urlsplit(url).hostname or "", mode="WEB",
                          enabled=i<=10, api_base="", method="GET", headers={}, query={}, auth="NONE", mapping={},
                          refresh_interval=300, state="NOT_TESTED", freshness="UNAVAILABLE", last_success=None,
                          last_failure=None, observed_at=None, latency=None, parser="sports-event/1",
                          content_hash=None, observation={}, delta={}, last_url="", generation=0)
    return slots


def stamp():
    return datetime.now(timezone.utc).isoformat()


def seconds(at):
    return time.time()-datetime.fromisoformat(at).timestamp() if at else float("inf")


def read_slots(db):
    db.execute("CREATE TABLE IF NOT EXISTS browser_workspaces(id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    slots = defaults()
    for key, raw in db.execute("SELECT id,payload FROM browser_workspaces"):
        if key in slots:
            slots[key].update(json.loads(raw))
    return slots


def public(s):
    d = dict(s)
    d.pop("attempt", None)
    if d["state"] == "READY" and seconds(d["last_success"]) > d["refresh_interval"]:
        d.update(state="STALE", freshness="STALE")
    return d


def save(db,s):
    db.execute("INSERT INTO browser_workspaces VALUES(?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",
               (s["source_id"], json.dumps(s, ensure_ascii=False)))


def validate_config(key, values):
    if not isinstance(values,dict) or values.keys()-CONFIG:
        raise ValueError("Invalid source configuration")
    v = {**{k:defaults()[key][k] for k in CONFIG}, **values}
    if not isinstance(v["name"],str) or not 1 <= len(v["name"].strip()) <= 80 or type(v["enabled"]) is not bool:
        raise ValueError("Invalid slot name or activation")
    if v["mode"] not in ("WEB","API") or v["method"] not in ("GET","POST") or v["auth"] not in ("NONE","BEARER","API_KEY"):
        raise ValueError("Unsupported source mode")
    if key!="CUSTOM11" and (v["mode"]!="WEB" or v["auth"]!="NONE"):
        raise ValueError("Use the custom slot for an API")
    if type(v["refresh_interval"]) is not int or not 60 <= v["refresh_interval"] <= 86400:
        raise ValueError("Choose 60 to 86400 seconds")
    url_parts(v["url"])
    if v["api_base"]:url_parts(v["api_base"])
    for group in ("headers","query","mapping"):
        values=v[group]
        if not isinstance(values,dict) or len(values)>12:
            raise ValueError("Invalid mapping")
        for k,text in values.items():
            if not re.fullmatch(r"[A-Za-z][\w-]{0,39}",k) or not isinstance(text,str) or len(text)>120 or not text.isprintable():
                raise ValueError("Invalid configuration field")
            if group=="headers" and k.lower() not in ("accept","accept-language"):
                raise ValueError("Use backend authentication for secret headers")
            if group=="query" and re.search("key|token|auth|secret|pass|cookie|credential|sign",k,re.I):
                raise ValueError("Secret query parameters are unsupported")
            if group=="mapping" and (k not in FIELDS or not re.fullmatch(r"[\w-]+(?:\.[\w-]+){0,11}",text)):
                raise ValueError("Use dotted JSON field names or array indexes")
    return v


def record(db,s,req):
    status=req.get("state")
    if status not in STATES or status in ("NOT_TESTED","STALE"):raise ValueError("Invalid source outcome")
    at=stamp()
    if status=="READY":
        data=req.get("observation")
        if not isinstance(data,dict):raise ValueError("Invalid observation")
        obs={k:" ".join(str(v).split())[:240] for k,v in data.items() if k in FIELDS and type(v) in (str,int,float)}
        if not any(obs.values()):status="UNAVAILABLE"
        else:
            url=url_parts(req.get("last_url") or s["url"])
            target=url_parts((s["api_base"] or s["url"]) if s["mode"]=="API" else s["url"])
            if url.hostname!=target.hostname:raise ValueError("Observation belongs to a different host")
            digest=hashlib.sha256(json.dumps(obs,sort_keys=True).encode()).hexdigest()
            prior=s["observation"]
            if digest!=s["content_hash"]:
                s["delta"]={k:obs.get(k) for k in set(prior)|set(obs) if obs.get(k)!=prior.get(k)}
            s.update(observation=obs,content_hash=digest,last_success=at,last_url=url.geturl(),observed_at=at)
    if status!="READY":s["last_failure"]=at
    s.update(state=status,freshness="FRESH" if status=="READY" else ("STALE" if s["last_success"] else "UNAVAILABLE"),
             latency=max(0,min(int(req.get("latency",0)),120000)),parser="json-map/1" if s["mode"]=="API" else "sports-event/1")
    save(db,s)
    return public(s)


def fetch_json(slot):
    u=url_parts(slot["api_base"] or slot["url"])
    secret=""
    headers={"Accept":"application/json",**slot["headers"]}
    if slot["auth"]!="NONE":
        if os.environ.get("DHFL_CUSTOM11_HOST","").lower()!=u.hostname or not (secret:=os.environ.get("DHFL_CUSTOM11_SECRET","")):
            return {"state":"AUTH_REQUIRED"}
        headers["Authorization" if slot["auth"]=="BEARER" else "X-API-Key"]=("Bearer " if slot["auth"]=="BEARER" else "")+secret
    # Connect to the vetted numeric address, retaining the original TLS hostname.
    addresses=socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(info[4][0]).is_global or ipaddress.ip_address(info[4][0]).is_multicast for info in addresses):
        return {"state":"BLOCKED"}
    conn=http.client.HTTPSConnection(u.hostname,timeout=8,context=ssl.create_default_context())
    sock=socket.create_connection((addresses[0][4][0],443),timeout=8)
    try:
        conn.sock=conn._context.wrap_socket(sock,server_hostname=u.hostname)
        path=(u.path or "/")+("?"+urlencode(slot["query"]) if slot["query"] else "")
        conn.request(slot["method"],path,headers=headers)
        res=conn.getresponse()
        if res.status!=200:return {"state":"AUTH_REQUIRED" if res.status==401 else "BLOCKED" if res.status in (403,429) else "UNAVAILABLE"}
        deadline=time.monotonic()+8
        raw=bytearray()
        while len(raw)<=512*1024:
            remaining=deadline-time.monotonic()
            if remaining<=0:raise TimeoutError("Source timeout")
            if conn.sock:conn.sock.settimeout(remaining)
            chunk=res.read1(16384)
            if not chunk:break
            raw.extend(chunk)
        if len(raw)>512*1024 or (secret and secret.encode() in raw):return {"state":"UNAVAILABLE"}
        doc=json.loads(raw);obs={}
        for key,path in slot["mapping"].items():
            value=doc
            for part in path.split("."):
                if isinstance(value,list) and part.isdecimal() and int(part)<len(value):value=value[int(part)]
                elif isinstance(value,dict):value=value.get(part)
                else:value=None;break
            if type(value) in (str,int,float) and (not secret or secret not in str(value)):obs[key]=value
        return {"state":"READY","observation":obs,"last_url":u.geturl()}
    finally:
        conn.close();sock.close()


def workspace(req):
    op=req.get("action","list");key=req.get("source_id")
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        slots=read_slots(db)
        if op=="list":return {"schema_version":1,"sources":[public(s) for s in slots.values()]}
        if key not in slots:raise ValueError("Unknown source")
        s=slots[key]
        if op=="configure":
            cfg=validate_config(key,req.get("config"))
            if all(s[k]==v for k,v in cfg.items()):return public(s)
            s={**defaults()[key],**cfg,"domain":url_parts(cfg["url"]).hostname,"generation":s["generation"]+1}
            save(db,s);return public(s)
        if not s["enabled"]:raise ValueError("Source disabled")
        if op=="observe" and s["mode"]=="WEB":
            if req.get("generation")!=s["generation"]:raise ValueError("Configuration changed")
            return record(db,s,req)
        if op!="refresh" or s["mode"]!="API":raise ValueError("Open a web workspace to observe its page")
        if seconds(s.get("attempt"))<s["refresh_interval"]:return public(s)
        s["attempt"]=stamp();save(db,s)
    begin=time.monotonic()
    try:result=fetch_json(s)
    except (OSError,ValueError,http.client.HTTPException):result={"state":"UNAVAILABLE"}
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        current=read_slots(db)[key]
        if s["generation"]!=current["generation"]:return public(current)
        return record(db,current,dict(result,latency=int((time.monotonic()-begin)*1000)))


def fixture_sources(fixture):
    with database() as db:slots=read_slots(db)
    def name(v):return " ".join(v.casefold().split())
    rows=[]
    for slot in slots.values():
        s=public(slot);obs=s["observation"]
        if obs.get("kickoff") and fixture.get("event_at") and obs["kickoff"][:10]!=fixture["event_at"][:10]:continue
        if name(obs.get("home",""))==name(fixture["home"]) and name(obs.get("away",""))==name(fixture["away"]):
            rows.append({k:s[k] for k in ("source_id","last_url","content_hash","observed_at","freshness","observation","delta")})
    return rows
