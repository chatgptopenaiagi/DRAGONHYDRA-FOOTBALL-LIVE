"""Fit donor engines to prior regulation-time results. Store compact, inspectable sufficient statistics."""
import csv,hashlib,io,json,sys,time
from datetime import date,datetime,timedelta,UTC
from pathlib import Path
from dragonhydra_football_live.common import BASE
from dragonhydra_football_live.score_models import fit_scores
from dragonhydra_football_live.providers import DIVS,fetch
from dragonhydra_football_live.donor.season_models import fit
from dragonhydra_football_live.donor.contracts import atomic_json

def main():
    models={};today=datetime.now(UTC).date()
    y=today.year-(today.month<7);season=f"{y%100:02d}{(y+1)%100:02d}"
    for code,(comp,name,country) in DIVS.items():
        url=f"https://football-data.co.uk/mmz4281/{season}/{code}.csv"
        try:
            raw,_=fetch(url);rows=[]
            for x in csv.DictReader(io.StringIO(raw.decode("utf-8-sig",errors="replace"))):
                if not x.get("FTHG","").isdigit() or not x.get("FTAG","").isdigit():continue
                try:day=datetime.strptime(x["Date"],"%d/%m/%Y").date()
                except ValueError:continue
                if day>=today:continue
                rows.append((day.isoformat(),x["HomeTeam"],x["AwayTeam"],int(x["FTHG"]),int(x["FTAG"]),None))
            if len(rows)>=30:models[comp]=dict(model=fit(sorted(rows)),score_fit=fit_scores(rows),matches=len(rows),source=url,sha256=hashlib.sha256(raw).hexdigest(),cutoff=max(x[0] for x in rows),fitted_at=datetime.now(UTC).isoformat())
        except Exception as e:print(code,type(e).__name__)
        time.sleep(1)
    if not models:raise SystemExit("No verified training rows")
    atomic_json(BASE/"data/models.json",models)
    print({k:v["matches"] for k,v in models.items()})
if __name__=="__main__":main()

