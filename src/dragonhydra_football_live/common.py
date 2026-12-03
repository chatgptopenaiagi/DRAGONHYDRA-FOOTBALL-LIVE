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
VERSION = "0.1.0-beta.1-repaired.1"
DEFAULTS = dict(timezone=get_localzone_name() or "UTC", refresh_interval=300, theme="light", language="en", cache_mb=64,
                disabled=[], qwen_endpoint="http://127.0.0.1:8080/v1", quick_model="", deep_model="", codex=False)

def home():
    base = Path(os.environ.get("LOCALAPPDATA", Path.home()/".local/share"))
    return Path(os.environ.get("DHFL_HOME", base/"DragonHydraFootballLive"))

@contextmanager
def database():
    home().mkdir(parents=True, exist_ok=True)
    db=sqlite3.connect(home()/"football.sqlite3",timeout=20)
    db.row_factory=sqlite3.Row
    try:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript((BASE/"schema.sql").read_text())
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

