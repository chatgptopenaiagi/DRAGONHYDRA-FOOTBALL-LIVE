"""Owner-only scheduled publication. A visitor cannot reach this process."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import subprocess
import time
import uuid

def projection(fixtures, sources, clocks, cached=False):
    public = []
    for f in fixtures:
        row = {k: f.get(k) for k in ("id","home","away","competition","country","event_at","status","score","observed_at")}
        row["cached"] = bool(cached or f.get("cached"))
        model = f.get("model") or {}
        row["forecast"] = {k:model[k] for k in ("probabilities","fair") if k in model}
        row["markets"] = [{k:q.get(k) for k in ("provider","book","prices","observed_at")} for q in f.get("market",[])]
        public.append(row)
    return dict(schema_version=1, generated_at=datetime.now(timezone.utc).isoformat(), **clocks,
                sources=[{k:p.get(k) for k in ("provider","name","state","last_success")} for p in sources], fixtures=public)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--seed", action="store_true", help="Publish the wheel's dated public reference fixtures")
    parser.add_argument("--php", default="php")
    args=parser.parse_args()
    state=Path(os.environ["DHFL_PUBLIC_STATE"]).resolve()
    www=Path(__file__).resolve().parents[1]/"www"
    if state.is_relative_to(www):raise ValueError("Choose a private state directory")
    state.mkdir(parents=True,exist_ok=True);os.environ["DHFL_HOME"]=str(state/"acquisition")
    from dragonhydra_football_live.common import BASE, database
    from dragonhydra_football_live.acquire import refresh,source_status
    from dragonhydra_football_live.store import read_fixtures
    delay=max(180,int(os.environ.get("DHFL_PUBLIC_REFRESH_SECONDS","900")))
    db=sqlite3.connect(state/"scheduler.sqlite",timeout=4)
    try:
        token=uuid.uuid4().hex
        db.execute("CREATE TABLE IF NOT EXISTS lease (id INTEGER PRIMARY KEY, until_at REAL, owner TEXT)")
        with db:
            db.execute("BEGIN IMMEDIATE")
            existing=db.execute("SELECT until_at FROM lease WHERE id=1").fetchone()
            if existing and existing[0]>time.time():return
            db.execute("REPLACE INTO lease VALUES(1,?,?)",(time.time()+max(delay,3600),token))
        if args.seed:
            seed=json.loads((BASE/"data/seed.json").read_bytes())
            snapshot=projection(seed["fixtures"],seed["providers"],{k:seed.get(k) for k in ("last_successful_acquisition","last_fixture_update","last_market_update")}, True)
        else:
            selected=list(dict.fromkeys(x.strip() for x in os.environ.get("DHFL_PUBLIC_PROVIDERS","uk,openliga,sportsdb").split(",") if x.strip()))
            for provider in selected:refresh(provider)
            with database() as source:
                source.execute("BEGIN")
                rows={f["id"]:f for view in ("month","week","live") for f in read_fixtures(source,view)}
                changed=dict(source.execute("SELECT kind,max(detected_at) FROM observation_changes GROUP BY kind"))
                clocks=dict(last_successful_acquisition=source.execute("SELECT max(retrieved_at) FROM captures").fetchone()[0],
                            last_fixture_update=changed.get("fixture"),last_market_update=changed.get("market"))
                snapshot=projection(rows.values(),source_status(source),clocks)
        subprocess.run([args.php,str(Path(__file__).with_name("import.php"))],input=json.dumps(snapshot,allow_nan=False).encode(),check=True)
    finally:
        with db:db.execute("UPDATE lease SET until_at=? WHERE id=1 AND owner=?",(time.time()+delay,token))
        db.close()

if __name__=="__main__":main()

