import json,os,re,threading
from datetime import date
from zoneinfo import ZoneInfo
from .common import *
from .acquire import refresh,source_status
from .store import read_fixtures
from .agents import health,endpoint,task
from . import get_fixture,analyze_fixture,refresh_fixture
from .providers import SLOTS
from .donor.contracts import atomic_json

def validate_settings(updates):
    for k,v in updates.items():
        if k not in DEFAULTS:raise ValueError("Unknown setting")
        if k=="timezone":ZoneInfo(v)
        if k=="qwen_endpoint":endpoint(v)
        if k=="refresh_interval" and (type(v)!=int or not 180<=v<=86400):raise ValueError("Refresh interval must be 180–86400 seconds")
        if k=="cache_mb" and (type(v)!=int or not 4<=v<=1024):raise ValueError("Cache must be 4–1024 MB")
        if k=="language" and v not in ("en","ro","de"):raise ValueError("Unsupported language")
        if k=="theme" and v not in ("light","dark"):raise ValueError("Unsupported theme")
        if k=="disabled" and (not isinstance(v,list) or any(p not in SLOTS for p in v)):raise ValueError("Unknown provider")
        if k=="codex" and type(v)!=bool:raise ValueError("Expected switch")
        if k in ("quick_model","deep_model") and (not isinstance(v,str) or len(v)>150):raise ValueError("Invalid model ID")
    return updates


def save_settings(updates):
    validate_settings(updates)
    with database() as db:
        for k,v in updates.items():db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)",(k,json.dumps(v)))
        return settings(db)

def snapshot():
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        cfg=settings(db);sources=source_status(db)
        acquired=db.execute("SELECT max(retrieved_at) FROM captures").fetchone()[0]
        changes=dict(db.execute("SELECT kind,max(detected_at) FROM observation_changes GROUP BY kind"))
        fixtures={v["id"]:v for view in ["month","week","live"] for v in read_fixtures(db,view)}
        tasks=[dict(r) for r in db.execute("SELECT id,actor,fixture,state,reason,finished_at FROM tasks ORDER BY created_at DESC LIMIT 12")]
        refreshing=bool(db.execute("SELECT 1 FROM leases WHERE name=? AND expires>?",("acquisition",datetime.now(UTC).timestamp())).fetchone())
        validations=db.execute("SELECT count(*) FROM validations").fetchone()[0]
        models=[(v["id"],fingerprint(v["model"]),json.dumps(v["model"])) for v in fixtures.values() if not v.get("cached") and v["model"]["state"]=="AVAILABLE"]
        db.executemany("INSERT INTO forecasts VALUES(?,?,?) ON CONFLICT(fixture) DO UPDATE SET snapshot=excluded.snapshot,payload=excluded.payload WHERE snapshot!=excluded.snapshot",models)
    if not fixtures:
        seed=BASE/"data/seed.json"
        if seed.exists():
            for v in json.loads(seed.read_text(encoding="utf8"))["fixtures"]:
                v["freshness"]="STALE";v["cached"]=True;fixtures[v["id"]]=v
    if not acquired and fixtures and all(row.get("cached") for row in fixtures.values()):
        seed_file=BASE/"data/seed.json"
        with database() as db:
            saved=db.execute("SELECT payload FROM portable_clocks WHERE id=1").fetchone()
        if saved or seed_file.is_file():
            seed_info=json.loads(saved[0] if saved else seed_file.read_bytes())
            acquired=seed_info.get("last_successful_acquisition") or seed_info.get("snapshot_at") or seed_info.get("last_refresh")
            for kind in ("fixture","market"):
                changes.setdefault(kind,seed_info.get("last_"+kind+"_update"))
    counts = {}
    for view in ("today","tomorrow","week","month"):
        lower, upper = day_bounds(view,cfg["timezone"])
        counts[view] = sum(lower <= f["event_at"] < upper for f in fixtures.values())
    counts["live"] = sum(f.get("freshness")=="LIVE" and not f.get("cached") for f in fixtures.values())
    build_file = BASE/"data/build.json"
    build_ref = json.loads(build_file.read_text()) if build_file.is_file() else None
    commit = build_ref if isinstance(build_ref,str) and re.fullmatch(r"[0-9a-f]{40,64}",build_ref) else None
    return dict(schema_version="1", status="READY", server_time_utc=now(), football=counts,
                backend=dict(apache="NOT_USED",php="NOT_USED",mariadb="NOT_USED",sqlite="READY"),
                refreshing=refreshing,version=VERSION,commit=commit,generated=now(),last_refresh=acquired,last_successful_acquisition=acquired,last_fixture_update=changes.get("fixture"),last_market_update=changes.get("market"),settings=cfg,providers=sources,fixtures=list(fixtures.values()),ai=health(cfg),tasks=tasks,validations=validations,storage_bytes=(home()/"football.sqlite3").stat().st_size)
def action(data):
    op=data.get("op")
    if op=="workspace":
        from .browser_sources import workspace
        return workspace(data)
    if op=="research":
        from .cognitive import research
        return research(data)
    if op=="browser-health":
        from .cognitive import browser_health
        return browser_health(data.get("value"))
    if op=="settings":return save_settings(data["values"])
    if op=="compare":
        from .reviews import compare
        return compare(data["fixture"])
    if op=="movement":
        from .reviews import movements
        return {"changes":movements(data["fixture"])}
    if op=="simulate":
        from .score_models import simulate
        f=get_fixture(data["fixture"]);model=f["model"]
        if "probabilities" not in model:return {"state":"NOT_AVAILABLE"}
        return simulate(model["probabilities"],seed=int(f["id"][:7],16))
    if op=="ai":return analyze_fixture(data["fixture"],data.get("role","quick"))
    if op=="refresh":
        p=data.get("provider");fid=data.get("fixture")
        context={"provider":p,"fixture":fid,"interval":int(datetime.now(UTC).timestamp())//180}
        return task("SOURCE_AGENT",fid,context,lambda *_:refresh_fixture(fid) if fid else refresh(p))
    raise ValueError("Unknown operation")

