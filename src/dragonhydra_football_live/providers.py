"""Allowlisted football transports, strict parsers and source-specific polling policies."""
import calendar,csv,io,json,os,re,time
from datetime import UTC,date,datetime,timedelta
from html.parser import HTMLParser
from urllib.parse import urlencode,urlsplit,urljoin
from urllib.request import Request,build_opener,HTTPRedirectHandler
from zoneinfo import ZoneInfo
from .common import timestamp,BASE
from functools import lru_cache
@lru_cache(maxsize=1)
def league_catalog():
    p=BASE/"data/leagues.json"
    return json.loads(p.read_text(encoding="utf8"))["leagues"] if p.exists() else {}
from .donor.football_providers import ADAPTERS
from .models import market

DIVS={"E0":("eng.1","Premier League","England"),"E1":("eng.2","Championship","England"),"E2":("eng.3","League One","England"),"E3":("eng.4","League Two","England"),"SC0":("sco.1","Premiership","Scotland"),"D1":("ger.1","Bundesliga","Germany"),"SP1":("esp.1","LaLiga","Spain"),"I1":("ita.1","Serie A","Italy"),"F1":("fra.1","Ligue 1","France"),"N1":("ned.1","Eredivisie","Netherlands"),"P1":("por.1","Primeira Liga","Portugal")}
SLUGS={"english-premier-league":"E0","english-league-championship":"E1","english-league-one":"E2","english-league-two":"E3","scottish-premiership":"SC0","german-bundesliga":"D1","spanish-laliga":"SP1","italian-serie-a":"I1","french-ligue-1":"F1","dutch-eredivisie":"N1","portuguese-primeira-liga":"P1"}
SLOTS={"espn":("ESPN Scoreboard","https://www.espn.com/soccer/scoreboard",""),"uk":("Football-Data.co.uk","https://football-data.co.uk/matches.php",""),"openliga":("OpenLigaDB",ADAPTERS["6"].docs,""),"sportsdb":("TheSportsDB",ADAPTERS["3"].docs,"")}
DONORS={"apifootball":"1","apisports":"2","highlightly":"4","footballdata":"5"}
for k,v in DONORS.items():SLOTS[k]=(ADAPTERS[v].name,ADAPTERS[v].docs,"DHFL_"+k.upper()+"_KEY")
for k,n,docs in [("sportmonks","Sportmonks","https://docs.sportmonks.com/v3/tutorials-and-guides/tutorials/livescores-and-fixtures/fixtures"),("allsports","AllSportsAPI","https://allsportsapi.com/soccer-football-api"),("theodds","The Odds API","https://the-odds-api.com/liveapi/guides/v4/")]:SLOTS[k]=(n,docs,"DHFL_"+k.upper()+"_KEY")

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def fetch(url,headers=None):
    req=Request(url,headers={"User-Agent":"DragonHydraFootballLive/0.1 (football fixture reader)",**(headers or {})})
    with build_opener(NoRedirect()).open(req,timeout=12) as r:
        data=r.read(16_000_001)
        if len(data)>16_000_000:raise ValueError("Source response too large")
        return data,dict(r.headers)

class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a":self.links.append(dict(attrs).get("href",""))
def fixtures_link(page):
    parser=Links();parser.feed(page)
    if "fixtures.csv" not in parser.links:raise ValueError("Fixture download link changed")
    return "https://football-data.co.uk/fixtures.csv"

def requests_for(p,day=None):
    d=day or datetime.now(UTC).date();s=d.isoformat()
    season=d.year-(d.month<7);key=os.getenv(SLOTS[p][2],"") if SLOTS[p][2] else ""
    if p=="espn":
        last=max(d+timedelta(days=7),d.replace(day=calendar.monthrange(d.year,d.month)[1]))
        intervals=[(d,d),(d+timedelta(days=1),d+timedelta(days=1))]
        if not day:
            intervals.insert(0,(d-timedelta(days=1),d-timedelta(days=1)))
            start=d+timedelta(days=2)
            while start<=last:
                end=start;intervals.append((start,end));start=end+timedelta(days=1)
        else:intervals=intervals[:1]
        for a,b in intervals:
            dates=a.strftime("%Y%m%d")+(("-"+b.strftime("%Y%m%d")) if a!=b else "")
            yield "https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard?"+urlencode({"dates":dates,"limit":180}),{},180 if a==d else 21600
    elif p=="uk":yield "https://football-data.co.uk/matches.php",{},3600
    elif p=="openliga":yield f"https://api.openligadb.de/getmatchdata/bl1/{season}",{},21600
    elif p=="sportsdb":yield "https://www.thesportsdb.com/api/v1/json/123/eventsday.php?"+urlencode({"d":s,"s":"Soccer"}),{},3600
    elif p in DONORS:
        a=ADAPTERS[DONORS[p]];cfg={"competition":os.getenv("DHFL_"+p.upper()+"_LEAGUE",{"footballdata":"PL","apisports":"39","apifootball":"152","highlightly":"33973"}[p]),"category":"fixtures","season":season,"date_from":s,"date_to":(d+timedelta(days=6)).isoformat()}
        path,params,_=a.request(cfg,"collect");headers={}
        if a.auth=="header":headers[a.key_name]=key
        else:params[a.key_name]=key
        if p=="apifootball":params["timezone"]="UTC"
        yield a.base+path+"?"+urlencode(params),headers,3600
    elif p=="sportmonks":yield f"https://api.sportmonks.com/v3/football/fixtures/date/{s}?include=participants;scores;state",{"Authorization":key},3600
    elif p=="allsports":yield "https://apiv2.allsportsapi.com/football/?"+urlencode({"met":"Fixtures","from":s,"to":s,"timezone":"UTC","APIkey":key}),{},3600
    elif p=="theodds":yield "https://api.the-odds-api.com/v4/sports/soccer_epl/odds/?"+urlencode({"regions":"eu","markets":"h2h","oddsFormat":"decimal","apiKey":key}),{},3600

def row(pid,h,a,when,comp,name,country="",season="",status="SCHEDULED",score=None,prices=(),h_id=None,a_id=None):
    return dict(sport="soccer",pid=str(pid),home=h,away=a,event_at=timestamp(when),competition_id=str(comp),competition=name,country=country or "",season=str(season or ""),status=status,score=score,markets=list(prices),home_id=h_id,away_id=a_id)

def espn(data):
    if not isinstance(data.get("events"),list):raise ValueError("Scoreboard schema changed")
    for e in data["events"]:
        if not str(e.get("uid","")).startswith("s:600~"):continue
        c=e["competitions"][0];sides={x["homeAway"]:x for x in c["competitors"]}
        h,a=sides["home"],sides["away"];s=e.get("season",{});slug=re.sub(r"^(?:\d{4}[-/])+(?:\d{2}-)?","",s.get("slug",""))
        code=re.search(r"~l:(\d+)",e["uid"])
        if not code:continue
        cid,name,country=DIVS.get(SLUGS.get(slug),(f"espn-{code[1]}",slug.replace("-"," ").title() or "Competition "+code[1],""))
        catalog=league_catalog().get(code[1])
        if catalog:cid,name,country=catalog
        elif cid.startswith("espn-"):name="ESPN competition "+code[1]
        st=c["status"]["type"];status={"in":"LIVE","post":"FINAL","pre":"SCHEDULED"}.get(st.get("state"),"UNKNOWN")
        for word in ["postponed","canceled","cancelled","suspended","abandoned","delayed"]:
            if word in st.get("name","").lower():status=word.upper()
        odds=[]
        for o in c.get("odds",[]):
            try:
                def decimal(side):
                    x=int(o["moneyline"][side]["close"]["odds"])
                    if abs(x)<100:raise ValueError()
                    return 1+(x/100 if x>0 else 100/-x)
                odds.append([o["provider"]["name"],[decimal(x) for x in ("home","draw","away")]])
            except (KeyError,ValueError,TypeError):pass
        yield row(e["id"],h["team"]["displayName"],a["team"]["displayName"],c["date"],cid,name,country,s.get("year"),status,[h.get("score"),a.get("score")] if status in ("LIVE","FINAL") else None,odds,h["team"]["id"],a["team"]["id"])

def parse(p,body):
    if p=="uk":
        rows=csv.DictReader(io.StringIO(body.decode("utf-8-sig",errors="replace")))
        if not {"Div","HomeTeam","AwayTeam","Date","Time"}.issubset(rows.fieldnames or []):raise ValueError("Fixture CSV header changed")
        for x in rows:
            if x["Div"] not in {"E0","E1","E2","E3","SC0"} or not x["Time"]:continue
            c,n,k=DIVS[x["Div"]];dt=datetime.strptime(x["Date"]+" "+x["Time"],"%d/%m/%Y %H:%M").replace(tzinfo=ZoneInfo("Europe/London"))
            odds=[]
            for pref,book in [("B365","Bet365"),("BW","bwin"),("PP","Paddy Power"),("BFD","Betfair")]:
                if all(x.get(pref+v) for v in "HDA"):odds.append([book,[float(x[pref+v]) for v in "HDA"]])
            yield row("|".join([x["Div"],x["Date"],x["HomeTeam"],x["AwayTeam"]]),x["HomeTeam"],x["AwayTeam"],dt,c,n,k,dt.year-(dt.month<7),"FIXTURE LISTED",None,odds)
        return
    data=json.loads(body)
    if p=="espn":yield from espn(data);return
    if p=="theodds":
        for x in data:
            if x["sport_key"]!="soccer_epl":continue
            h,a=x["home_team"],x["away_team"];prices=[]
            for book in x["bookmakers"]:
                for m in book["markets"]:
                    if m["key"]=="h2h":
                        v={i["name"]:i["price"] for i in m["outcomes"]}
                        if all(i in v for i in (h,"Draw",a)):prices.append([book["title"],[v[h],v["Draw"],v[a]],m.get("last_update") or book.get("last_update")])
            yield row(x["id"],h,a,x["commence_time"],"eng.1","Premier League","England",prices=prices)
        return
    if p=="sportmonks":
        for x in data["data"]:
            t={v["meta"]["location"]:v for v in x["participants"]}
            yield row(x["id"],t["home"]["name"],t["away"]["name"],x["starting_at"].replace(" ","T")+"Z","sm-"+str(x["league_id"]),"League "+str(x["league_id"]),season=x["season_id"],status=x.get("state",{}).get("short_name","UNKNOWN"),h_id=t["home"]["id"],a_id=t["away"]["id"])
        return
    if p=="allsports":
        for x in data["result"]:
            yield row(x["event_key"],x["event_home_team"],x["event_away_team"],x["event_date"]+"T"+x["event_time"]+"Z","as-"+str(x["league_key"]),x["league_name"],x["country_name"],status=x.get("event_status") or "SCHEDULED",h_id=x["home_team_key"],a_id=x["away_team_key"])
        return
    adapter=ADAPTERS[{"openliga":"6","sportsdb":"3",**DONORS}[p]]
    if p=="sportsdb":data={"events":[e for e in (data["events"] or []) if e.get("strSport")=="Soccer"]}
    for rec in adapter.parse(data,"fixtures",{"competition":"bl1" if p=="openliga" else "", "season":""}):
        m=rec["metadata"];raw=m["original_provider_record"];c=m["competition"];dt=m.get("scheduled_at")
        if p=="openliga":
            if c!="bl1":continue
            c,n,k=DIVS["D1"]
        else:
            c=p+"-"+c;n=raw.get("strLeague") or raw.get("league_name") or str(c);k=raw.get("country_name","")
        if p=="apifootball" and not dt:dt=raw["match_date"]+"T"+raw["match_time"]+"Z"
        if not dt:continue
        st=m["status"];g=[m["home_goals"],m["away_goals"]] if m["home_goals"] is not None else None
        yield row(m["provider_match_id"],m["home_team"],m["away_team"],dt,c,n,k,m["season"],st,g,h_id=m["home_id"],a_id=m["away_id"])

