import json,math
from .common import BASE
from .score_models import outcomes
from .donor.season_models import predict
from .donor.mission_stats import team_key
from functools import lru_cache

ALIASES={"eng.1":{"manchester united":"Man United","manchester city":"Man City","newcastle united":"Newcastle","nottingham forest":"Nott'm Forest","tottenham hotspur":"Tottenham","brighton & hove albion":"Brighton","wolverhampton wanderers":"Wolves","west ham united":"West Ham","afc bournemouth":"Bournemouth","leeds united":"Leeds","hull city":"Hull","coventry city":"Coventry","ipswich town":"Ipswich"}}
def alias(comp,name):return ALIASES.get(comp,{}).get(name.casefold(),name)
@lru_cache(maxsize=1)
def models():
    p=BASE/"data/models.json"
    return json.loads(p.read_text(encoding="utf8")) if p.exists() else {}

def calculate_fair_odds(probabilities):
    if len(probabilities)!=3 or any(not math.isfinite(x) or x<=0 for x in probabilities) or abs(sum(probabilities)-1)>1e-7:
        raise ValueError("Expected three positive probabilities summing to one")
    return [1/x for x in probabilities]

def market(values):
    if len(values)!=3 or any(not math.isfinite(x) or x<=1 for x in values):raise ValueError("Invalid 1X2 prices")
    raw=[1/x for x in values];total=sum(raw)
    return dict(prices=values,raw=raw,overround=total-1,normalized=[x/total for x in raw])

def calculate_probabilities(fixture):
    c=fixture["competition_id"]; record=models().get(c)
    if not record or fixture["event_at"][:10]<=record["cutoff"]:
        return {"state":"NOT_AVAILABLE","reason":"Insufficient prior competition results","engines":{}}
    model=record["model"];h,a=(alias(c,fixture[k]) for k in ("home","away"))
    known=all(team_key(n) in model["teams"] for n in (h,a))
    requested=["frequency","elo","poisson"] if known else ["frequency"]
    contributors=predict(model,h,a,requested);contributors.pop("uniform")
    extra,rates=outcomes(record.get("score_fit"),h,a)
    contributors.update(extra)
    p=[sum(v[i] for v in contributors.values())/len(contributors) for i in range(3)]
    spread=max(max(v[i] for v in contributors.values())-min(v[i] for v in contributors.values()) for i in range(3))
    return dict(state="AVAILABLE",probabilities=p,fair=calculate_fair_odds(p),engines=contributors,
        expected_goals=rates,agreement=("UNKNOWN" if not known else "HIGH" if spread<.08 else "MEDIUM" if spread<.18 else "LOW"),
        uncertainty=["Pre-match estimate","Lineups unmodeled"]+([] if known else ["League baseline only"]),
        training=record["source"],cutoff=record["cutoff"],matches=record["matches"])

