"use strict";
const el=id=>document.getElementById(id),date=v=>v?new Date(v).toLocaleString():"Unavailable";
function freshness(at,live,cached){if(cached)return "CACHED";const age=(Date.now()-Date.parse(at))/1000;if(!Number.isFinite(age)||age< -60)return "UNKNOWN";if(live)return age<=300?"LIVE":"STALE";return age<900?"FRESH":age<86400?"RECENT":"STALE"}
function tag(name,text){const node=document.createElement(name);node.textContent=text;return node}
let data,limit=80;
function render(){
 if(!data)return;const start=new Date();start.setHours(0,0,0,0);const end=new Date(start);end.setDate(start.getDate()+(el("period").value==="week"?7:1));
 const q=el("filter").value.toLowerCase(),rows=data.fixtures.filter(f=>(el("period").value==="all"||(new Date(f.event_at)>=start&&new Date(f.event_at)<end))&&[f.home,f.away,f.competition].join(" ").toLowerCase().includes(q)).sort((a,b)=>a.event_at.localeCompare(b.event_at));
 el("count").textContent=rows.length+" fixtures";el("more").hidden=rows.length<=limit;el("fixtures").replaceChildren();
 for(const f of rows.slice(0,limit)){
  const box=document.createElement("article"),details=document.createElement("details");
  box.append(tag("strong",f.home+" vs "+f.away),tag("div",f.competition+" · "+date(f.event_at)+" · "+freshness(f.observed_at,f.status==="LIVE",f.cached)));
  details.append(tag("summary","Fixture, odds and forecast"),tag("p","Source observation "+date(f.observed_at)+" · "+(f.status||"Unknown")+" · "+(f.score?.join("–")||"Score unavailable")));
  const model=f.forecast||{};details.append(tag("p",model.probabilities?"Home / draw / away probabilities "+model.probabilities.map(x=>(x*100).toFixed(1)+"%").join(" / ")+" · Fair odds "+model.fair.map(x=>x.toFixed(2)).join(" / "):"Forecast unavailable"));
  if(!f.markets.length)details.append(tag("p","Observed market odds unavailable"));
  for(const m of f.markets)details.append(tag("p",m.book+" · "+m.prices.join(" / ")+" · "+freshness(m.observed_at,false,f.cached)+" · "+date(m.observed_at)));
  box.append(details);el("fixtures").append(box)
 }
}
el("filter").oninput=el("period").onchange=()=>{limit=80;render()};el("more").onclick=()=>{limit+=80;render()};
(async()=>{try{
 const cfg=await(await fetch("../config.json")).json();const base=new URL(cfg.public_api_base_url,document.baseURI);const r=await fetch(new URL("fixtures.php",base));if(!r.ok)throw Error();
 data=await r.json();el("clock").textContent="Last successful acquisition "+date(data.last_successful_acquisition)+"\nLast fixture change "+date(data.last_fixture_update)+" · Last market change "+date(data.last_market_update);
 for(const s of data.sources)el("providers").append(tag("li",(s.name||s.provider)+" · "+s.state));render();setInterval(render,60000);
 }catch{el("clock").textContent="The public feed is unavailable. Try again later."}})();
