"""Export the public fixture projection. Runtime settings, private queries and agent tasks are excluded."""
from dragonhydra_football_live.service import snapshot
from dragonhydra_football_live.donor.contracts import atomic_json
from dragonhydra_football_live.common import BASE,DEFAULTS
from dragonhydra_football_live.providers import DIVS,SLUGS,SLOTS
from dragonhydra_football_live.models import ALIASES
s=snapshot();public={"espn","openliga","uk","sportsdb"}
s.update(refreshing=False,settings=dict(DEFAULTS,timezone="UTC",qwen_endpoint="http://127.0.0.1:8080/v1"),commit="packaged snapshot",tasks=[],storage_bytes=0,validations=0,ai={"status":"Desktop connection optional","endpoint":"","models":[],"codex":False,"api_auth":"API_AUTH_REQUIRED"})
s["snapshot_at"]=s["last_refresh"]
for f in s["fixtures"]:
    f["cached"]=True
    f["evidence"]=[e for e in f["evidence"] if e["provider"] in public]
    f["market"]=[m for m in f["market"] if m["provider"] in public]
s["fixtures"]=[f for f in s["fixtures"] if f["evidence"]]
for p in s["providers"]:
    if p["provider"] not in public:
        p.update(state="AUTH_REQUIRED",key_status="AUTH_REQUIRED",last_try=None,last_success=None,error=None,fixtures=0,latency_ms=None)
atomic_json(BASE/"data/seed.json",s)
atomic_json(BASE/"data/mobile-mapping.json",{"divisions":DIVS,"slugs":SLUGS,"aliases":ALIASES})
print(len(s["fixtures"]))

