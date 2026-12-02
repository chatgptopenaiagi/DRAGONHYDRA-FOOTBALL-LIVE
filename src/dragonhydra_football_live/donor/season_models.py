"""Frozen preseason team-rating and Poisson benchmark on immutable OpenFootball seasons."""
from collections import defaultdict
from datetime import date
import hashlib
import json
import math
from .mission_stats import poisson, ratings, team_key


def read(cache,source):
    suffix=source["url"].split("/openfootball/football.json/",1)[1]
    path=(cache/suffix).resolve()
    if not path.is_relative_to(cache.resolve()):raise ValueError("Invalid season path")
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=source["sha256"]:raise ValueError("Season identity changed")
    rows=[]
    for m in json.loads(raw)["matches"]:
        h,a=m["score"]["ft"]
        if not all(type(n)==int and 0<=n<=100 for n in (h,a)):raise ValueError("Invalid final score")
        rows.append((date.fromisoformat(m["date"]).isoformat(),m["team1"],m["team2"],h,a,None))
    if len(rows)!=source["n"]:raise ValueError("Season size changed")
    return rows


def fit(rows):
    n=len(rows)
    counts=[1,1,1]
    rates=[sum(row[i] for row in rows)/n for i in (3,4)]
    teams=defaultdict(lambda:[0,0,0])
    for _,home,away,h,a,_ in rows:
        counts[0 if h>a else 1 if h==a else 2]+=1
        for name,gf,ga in ((home,h,a),(away,a,h)):
            state=teams[team_key(name)]
            state[0]+=gf;state[1]+=ga;state[2]+=1
    return {"rho":ratings(rows),"frequency":[v/(n+3) for v in counts],"goals":rates,"teams":dict(teams)}


def predict(model,home,away,methods):
    home,away=team_key(home),team_key(away)
    freq=model["frequency"]
    result={"uniform":[1/3]*3}
    if "frequency" in methods:result["frequency"]=freq
    if "elo" in methods:
        diff=model["rho"].get(home,1500)-model["rho"].get(away,1500)
        ratio=(freq[0]/freq[2])*10**(diff/400)
        result["elo"]=[(1-freq[1])*ratio/(1+ratio),freq[1],(1-freq[1])/(1+ratio)]
    if "poisson" in methods:
        avg=sum(model["goals"])/2
        def strength(name,k):
            data=model["teams"].get(name,(0,0,0))
            return (data[k]+5*avg)/(data[2]+5)/avg
        h=model["goals"][0]*strength(home,0)*strength(away,1)
        a=model["goals"][1]*strength(away,0)*strength(home,1)
        result["poisson"]=list(poisson(h,a).values())
    return result


def score(rows,model,methods):
    raw=defaultdict(list)
    for _,h,a,hg,ag,_ in rows:
        y=0 if hg>ag else 1 if hg==ag else 2
        for name,probs in predict(model,h,a,methods).items():
            raw[name].append((y,probs))
    result={}
    for method,obs in raw.items():
        n=len(obs)
        bins=defaultdict(list)
        sums=[0.,0.,0.]
        counts=[0,0,0]
        brier=loss=0.
        for y,p in obs:
            brier+=sum((v-int(i==y))**2 for i,v in enumerate(p))
            loss-=math.log(max(1e-15,p[y]))
            best=max(range(3),key=p.__getitem__)
            bins[min(9,int(p[best]*10))].append((p[best],int(best==y)))
            counts[y]+=1
            for i,v in enumerate(p):sums[i]+=v
        calibration=sum(abs(sum(v-hit for v,hit in bucket)) for bucket in bins.values())/n
        result[method]={"brier":brier/n,"log_loss":loss/n,"top_label_ece_10_bins":calibration,
                        "mean_probability_minus_observed_share":[(sums[i]-counts[i])/n for i in range(3)]}
    return result


def benchmark(cache,manifest,methods):
    for league,g in manifest["leagues"].items():
        training=read(cache,g["train"])
        cutoff=manifest["training_snapshot_date"]
        if max(r[0] for r in training)>=cutoff:raise ValueError("Training data crosses freeze date")
        model=fit(training)
        for fold in g["holdouts"]:
            src=fold["source"]
            rows=read(cache,src)
            if min(r[0] for r in rows)<=cutoff:raise ValueError("Holdout data crosses freeze date")
            scores=score(rows,model,methods)
            for key in {"uniform","frequency"}&scores.keys():
                if abs(scores[key]["brier"]-fold[key]["brier"])>1e-12:raise ValueError("Published baseline mismatch")
            yield {"league":league,"season":src["season"],"n":len(rows),"training_cutoff":cutoff,"models":scores,
                   "lowest_brier_method":min(scores,key=lambda k:scores[k]["brier"]),
                   "basis":"Single frozen 2019–20 training season. K=20 Elo, prior draw share and league home advantage. Independent Poisson uses five-match team shrinkage; unseen teams use league means."},g["train"],src

