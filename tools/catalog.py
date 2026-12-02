from dragonhydra_football_live.providers import SLOTS,DONORS,ADAPTERS
from dragonhydra_football_live.models import models
from pathlib import Path
import json
def write(p,obj):Path(p).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
providers=[]
for k,(name,docs,key) in SLOTS.items():
    a=ADAPTERS[DONORS[k]] if k in DONORS else ADAPTERS["6"] if k=="openliga" else ADAPTERS["3"] if k=="sportsdb" else None
    providers.append({"id":k,"name":name,"docs":docs,"credential_env":key or None,"kind":"public-page-and-csv" if k=="uk" else "API","capabilities":list(a.categories) if a else ["fixtures","scores","odds"] if k=="espn" else ["fixtures","odds"] if k in ("uk","theodds") else ["fixtures"],"active_head":"fixtures","parser_version":"dhfl/2","configuration":"public" if not key else "external credential"})
write("PROVIDER-MANIFEST.json",providers)
write("MODEL-MANIFEST.json",{"version":"0.1.0b1","engines":["league frequency","Elo K20","venue-adjusted independent Poisson","regularized Poisson GLM","Dixon-Coles low-score adjustment","equal-weight ensemble","on-demand Monte Carlo"],"training":{k:{i:v[i] for i in ("source","sha256","cutoff","matches","fitted_at")} for k,v in models().items()}})

