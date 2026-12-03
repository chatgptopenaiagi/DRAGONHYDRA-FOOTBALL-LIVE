import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from tzlocal import get_localzone_name

from .donor.contracts import fingerprint, now
from .donor.normalization import timestamp

BASE = Path(__file__).parent
VERSION = "0.1.0-beta.3"
DEFAULTS = dict(timezone=get_localzone_name() or "UTC", refresh_interval=300, theme="light", language="en", cache_mb=64,
                disabled=[], qwen_endpoint="http://127.0.0.1:8080/v1", quick_model="", deep_model="", codex=False)

def home():
    base = Path(os.environ.get("LOCALAPPDATA", Path.home()/".local/share"))
    return Path(os.environ.get("DHFL_HOME", base/"DragonHydraFootballLive"))

def migrate_observations(db):
    if db.execute("SELECT 1 FROM schema_upgrades WHERE name='observation-changes-v1'").fetchone():
        return
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("INSERT OR IGNORE INTO schema_upgrades VALUES ('observation-changes-v1')").rowcount:
            return
        db.execute("""INSERT OR IGNORE INTO observation_changes(kind, fixture, provider, capture, source_at, detected_at)
            SELECT 'fixture',fixture,provider,capture,observed_at,available_at FROM (
                SELECT r.*,lag(event_at) OVER history AS prev_event,lag(score) OVER history AS prev_score,
                lag(status) OVER history AS prev_status FROM revisions r
                WINDOW history AS (PARTITION BY fixture,provider ORDER BY julianday(observed_at),id)
            ) WHERE event_at IS NOT prev_event OR score IS NOT prev_score OR status IS NOT prev_status""")
        db.execute("""INSERT OR IGNORE INTO observation_changes(kind, fixture, provider, book, capture, source_at, detected_at)
            SELECT 'market',m.fixture,m.provider,m.book,m.capture,m.observed_at,c.retrieved_at FROM (
                SELECT m.*,lag(json_extract(prices,'$.prices')) OVER
                (PARTITION BY fixture,provider,book ORDER BY julianday(observed_at),id) AS prev_prices FROM markets m
            ) m JOIN captures c ON c.id=m.capture WHERE json_extract(m.prices,'$.prices') IS NOT prev_prices""")

@contextmanager
def database():
    home().mkdir(parents=True, exist_ok=True)
    db=sqlite3.connect(home()/"football.sqlite3",timeout=20)
    db.row_factory=sqlite3.Row
    try:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript((BASE/"schema.sql").read_text())
        migrate_observations(db)
        with db: yield db
    finally: db.close()

def settings(db):
    values = DEFAULTS.copy()
    for key, raw in db.execute("SELECT k,v FROM settings"):
        if key in DEFAULTS:
            try:
                values[key] = json.loads(raw)
            except ValueError:
                pass
    # Only the isolated PHP worker receives the operational settings overlay.
    values.update(json.loads(os.environ.get("DHFL_WEB_SETTINGS", "{}")))
    interval = values["refresh_interval"]
    if type(interval) is not int or not 180 <= interval <= 86400:
        values["refresh_interval"] = DEFAULTS["refresh_interval"]
    return values

def day_bounds(view,zone="UTC",at=None):
    local=(at or datetime.now(UTC)).astimezone(ZoneInfo(zone))
    start=local.replace(hour=0,minute=0,second=0,microsecond=0)
    if view=="month":
        start=start.replace(day=1)
        end=(start+timedelta(days=32)).replace(day=1)
    elif view=="tomorrow":
        start+=timedelta(days=1)
        end=start+timedelta(days=1)
    elif view=="live":
        start-=timedelta(days=1)
        end=start+timedelta(days=3)
    else: end=start+timedelta(days=7 if view=="week" else 1)
    return timestamp(start),timestamp(end)

def age(value):
    return max(0,(datetime.now(UTC)-datetime.fromisoformat(value)).total_seconds())

def freshness(stamp,status):
    if not stamp:return "UNAVAILABLE"
    seconds=age(stamp)
    if status=="LIVE":return "LIVE" if seconds<=300 else "STALE"
    return "FRESH" if seconds<900 else "RECENT" if seconds<86400 else "STALE"

def ident(*parts):return fingerprint(parts)[:24]

def log(kind,**fields):
    folder=home()/"logs";folder.mkdir(exist_ok=True)
    path=folder/(kind+".jsonl")
    if path.exists() and path.stat().st_size>512000:path.replace(path.with_suffix(".previous"))
    with path.open("a",encoding="utf8") as stream:
        stream.write(json.dumps({"at":now(),**fields},ensure_ascii=False)+"\n")

