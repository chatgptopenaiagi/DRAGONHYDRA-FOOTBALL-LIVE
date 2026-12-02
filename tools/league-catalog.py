"""Cache public ESPN league metadata independently of the changing match schedule."""
from dragonhydra_football_live.providers import fetch
from dragonhydra_football_live.common import BASE,now
from dragonhydra_football_live.donor.contracts import atomic_json
import json,hashlib
url="https://site.api.espn.com/apis/site/v2/leagues/dropdown?region=us&lang=en&sport=soccer"
raw,_=fetch(url);leagues=json.loads(raw)["leagues"]
countries={"eng":"England","sco":"Scotland","ger":"Germany","esp":"Spain","ita":"Italy","fra":"France","ned":"Netherlands","por":"Portugal","usa":"United States","mex":"Mexico","col":"Colombia","bol":"Bolivia","arg":"Argentina","bra":"Brazil","chi":"Chile","ecu":"Ecuador","per":"Peru","uru":"Uruguay","par":"Paraguay","ven":"Venezuela","crc":"Costa Rica","gua":"Guatemala","hon":"Honduras","slv":"El Salvador","aus":"Australia","jpn":"Japan","kor":"South Korea","chn":"China","ind":"India","ksa":"Saudi Arabia","sau":"Saudi Arabia","tur":"Turkey","bel":"Belgium","aut":"Austria","sui":"Switzerland","rou":"Romania","pol":"Poland","swe":"Sweden","nor":"Norway","den":"Denmark","gre":"Greece","rsa":"South Africa","idn":"Indonesia","tha":"Thailand","mys":"Malaysia","irl":"Ireland","wal":"Wales","can":"Canada","isr":"Israel","ukr":"Ukraine","cze":"Czechia","sgp":"Singapore","nga":"Nigeria","jam":"Jamaica","nz l":"New Zealand","nzl":"New Zealand","egy":"Egypt","mar":"Morocco","qat":"Qatar","uae":"United Arab Emirates","fin":"Finland"}
out={}
for x in leagues:
    slug=x["slug"];out[x["id"]]=[slug,x["name"],countries.get(slug.split(".")[0],"")]
atomic_json(BASE/"data/leagues.json",{"source":url,"retrieved_at":now(),"sha256":hashlib.sha256(raw).hexdigest(),"leagues":out});print(len(out))

