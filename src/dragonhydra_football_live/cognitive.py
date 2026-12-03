"""Fixture review and the v1 public projections."""
import json
import re
import time
from .browser_sources import fixture_sources, workspace
from .common import database, home, now
from .donor.contracts import atomic_json

ACTIONS = {"Analyze":"QWEN_QUICK","Explain":"DETERMINISTIC","Challenge":"CODEX","Compare":"DETERMINISTIC","Ask for evidence":"DETERMINISTIC","Research need":"QWEN_DEEP"}


def research(req):
    from . import get_fixture
    from .agents import analyze
    intent=req.get("intent","Explain")
    if intent not in ACTIONS:raise ValueError("Unknown task")
    f=get_fixture(req["fixture"])
    references=[{k:e.get(k) for k in ("provider","pid","event_at","score","status","hash","retrieved_at")} for e in f.get("evidence",[])[:16]]
    context={k:f.get(k) for k in ("id","home","away","competition","event_at","score","status","freshness","conflicts")}
    context.update(model=f.get("model"),market=f.get("market",[])[:8],evidence=references,browser=fixture_sources(f))
    route=ACTIONS[intent]
    out={"route":route,"context":context,"intent":intent}
    if route.startswith("QWEN_"):
        out["analysis"]=analyze(f["id"],"quick" if route=="QWEN_QUICK" else "deep",intent=intent)
    if intent=="Compare":
        with database() as db:
            out["interpretations"]=[json.loads(row[0]) for row in db.execute("SELECT output FROM analyses WHERE fixture=? ORDER BY created_at DESC LIMIT 8",(f["id"],))]
        out["policy"]="Each interpretation retains its actor and evidence. Check conflicting claims against the source observations."
    return out


def browser_health(value=None):
    path=home()/"browser-health.json"
    if value is not None:
        modes={"READY","DEGRADED","OFFLINE","UNKNOWN","STARTING","FAILED"}
        if not isinstance(value,dict) or any(value.get(k) not in modes for k in ("renderer_health","codex_state","qwen_state","api_state")):
            raise ValueError("Invalid health state")
        version=value.get("browser_version","")
        if not re.fullmatch(r"[0-9.]{1,32}",version) or type(value.get("source_tabs")) is not int or not 0<=value["source_tabs"]<=11:raise ValueError("Invalid browser health")
        electron=value.get("electron_version","")
        if not re.fullmatch(r"[0-9.]{1,32}",electron):raise ValueError("Invalid host version")
        row={k:value[k] for k in ("renderer_health","codex_state","qwen_state","api_state","browser_version","source_tabs","electron_version")}
        row.update(browser_engine="Chromium",seen=time.time())
        home().mkdir(exist_ok=True,parents=True)
        atomic_json(path,row)
        return row
    try:
        data=json.loads(path.read_bytes())
        if time.time()-data["seen"]<95:return data
    except (OSError,KeyError,ValueError):pass
    return dict(browser_engine="UNKNOWN",browser_version="",electron_version="",source_tabs=0,renderer_health="UNKNOWN",api_state="UNKNOWN",codex_state="UNKNOWN",qwen_state="UNKNOWN")


def resource(name,snap,fid=None):
    rows=snap.get("fixtures",[])
    if fid:rows=[f for f in rows if f["id"]==fid]
    if fid and not rows:raise KeyError(fid)
    if name=="fixtures":out=rows
    elif name=="teams":out=sorted({f[k] for f in rows for k in ("home","away")})
    elif name=="competitions":out=sorted({f["competition"] for f in rows})
    elif name in ("odds","forecasts"):out={f["id"]:f.get("market" if name=="odds" else "model") for f in rows}
    elif name=="providers":out=snap.get("providers",[])
    elif name=="agents":out=snap.get("tasks",[])
    elif name=="ai":out=snap.get("ai",{})
    elif name=="codex":out={"state":browser_health()["codex_state"],"control":"desktop"}
    else:raise KeyError(name)
    return {"schema_version":1,"resource":name,"data":out}
