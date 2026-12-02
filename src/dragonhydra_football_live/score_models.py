"""Log-link Poisson attack/defence fit and a fitted low-score adjustment on the donor Poisson kernel."""
import math,random
from collections import Counter
from .donor.mission_stats import poisson,team_key

def fit_scores(rows):
    games=[(team_key(h),team_key(a),x,y) for _,h,a,x,y,_ in rows]
    teams={t for h,a,_,_ in games for t in (h,a)};attack=dict.fromkeys(teams,1.);defence=attack.copy()
    venue=[sum(g[i] for g in games)/len(games) for i in (2,3)]
    if min(venue)<=0:return {}
    observations=[pair for h,a,x,y in games for pair in ((h,a,x,0),(a,h,y,1))]
    # Coordinate updates maximize the penalized Poisson likelihood with a Gamma prior centred on 1.
    gf=Counter();ga=Counter()
    for h,a,g,v in observations:gf[h]+=g;ga[a]+=g
    for _ in range(50):
        exp_for=Counter()
        for h,a,g,v in observations:exp_for[h]+=venue[v]*defence[a]
        attack={h:(gf[h]+5)/(exp_for[h]+5) for h in teams}
        exp_against=Counter()
        for h,a,g,v in observations:exp_against[a]+=venue[v]*attack[h]
        defence={a:(ga[a]+5)/(exp_against[a]+5) for a in teams}
    low=[(x,y,venue[0]*attack[h]*defence[a],venue[1]*attack[a]*defence[h]) for h,a,x,y in games if max(x,y)<=1]
    def likelihood(rho):
        ll=0.
        for x,y,l,m in low:
            factor={(0,0):1-l*m*rho,(0,1):1+l*rho,(1,0):1+m*rho,(1,1):1-rho}[x,y]
            if factor<=0:return -math.inf
            ll+=math.log(factor)
        return ll
    rho=max((i/100 for i in range(-18,19)),key=likelihood) if len(low)>=15 else None
    return dict(attack=attack,defence=defence,venue=venue,rho=rho,low_scores=len(low))

def outcomes(fit,home,away):
    h,a=team_key(home),team_key(away)
    if not fit or h not in fit["attack"] or a not in fit["attack"]:return {},None
    l=fit["venue"][0]*fit["attack"][h]*fit["defence"][a];m=fit["venue"][1]*fit["attack"][a]*fit["defence"][h]
    glm=list(poisson(l,m).values());out={"poisson_glm":glm};rho=fit["rho"]
    if rho is not None and min(1-l*m*rho,1+l*rho,1+m*rho,1-rho)>0:
        correction=math.exp(-l-m)*l*m*rho
        out["dixon_coles"]=[glm[0]+correction,glm[1]-2*correction,glm[2]+correction]
    return out,[l,m]

def simulate(probabilities,n=10000,seed=0):
    if not 100<=n<=100000:raise ValueError("Choose 100 to 100000 trials")
    rng=random.Random(seed);counts=[0,0,0]
    for _ in range(n):
        r=rng.random();counts[0 if r<probabilities[0] else 1 if r<sum(probabilities[:2]) else 2]+=1
    return {"trials":n,"seed":seed,"frequencies":[x/n for x in counts],"basis":"Monte Carlo draws from the fixture ensemble"}

