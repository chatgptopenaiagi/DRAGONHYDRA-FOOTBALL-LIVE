"""Public football API. Network access occurs on refresh or explicit AI requests."""
from .common import database
from .store import read_fixtures
from .models import calculate_probabilities,calculate_fair_odds
from .acquire import refresh,source_status

def _list(view):
    with database() as db:return read_fixtures(db,view)
def get_live_fixtures():return _list("live")
def get_today_fixtures():return _list("today")
def get_month_fixtures():return _list("month")
def get_fixture(id):
    with database() as db:
        rows=read_fixtures(db,fid=id)
    if not rows:raise KeyError("Unknown fixture")
    return rows[0]
def refresh_fixture(id):
    from datetime import date
    f=get_fixture(id)
    return [refresh(p,date.fromisoformat(f["event_at"][:10])) for p in dict.fromkeys(e["provider"] for e in f["evidence"])]
def get_market_odds(id):return get_fixture(id)["market"]
def get_sources():
    with database() as db:return source_status(db)
def analyze_fixture(id,actor="quick"):
    from .agents import analyze
    return analyze(id,actor)

