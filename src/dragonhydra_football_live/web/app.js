"use strict";
const $=id=>document.getElementById(id);
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const english={live:"Live",today:"Today",tomorrow:"Tomorrow",week:"Next 7 days",month:"This month",competitions:"Competitions",teams:"Teams",odds:"Odds",ai:"AI analysis",browser:"Browser intelligence",workspace:"AI workspace",sources:"Sources",system:"System"};
const locales={en:english,ro:{live:"În direct",today:"Astăzi",tomorrow:"Mâine",week:"7 zile",month:"Luna aceasta",competitions:"Competiții",teams:"Echipe",odds:"Cote",ai:"Analiză AI",sources:"Surse",system:"Sistem"},de:{live:"Live",today:"Heute",tomorrow:"Morgen",week:"7 Tage",month:"Dieser Monat",competitions:"Wettbewerbe",teams:"Teams",odds:"Quoten",ai:"KI-Analyse",sources:"Quellen",system:"System"}};
function bootstrapState(payload = {}) {
 const cfg = payload?.settings || {};
 const raw = cfg.refresh_interval;
 const interval = typeof raw === "number" || typeof raw === "string" ? Number(raw) : NaN;
 const settings = {language:"en", timezone:"UTC", theme:"light", ...cfg,
   refresh_interval:Number.isInteger(interval) && interval >= 180 && interval <= 86400 ? interval : 300};
 try { new Intl.DateTimeFormat("en",{timeZone:settings.timezone}); } catch { settings.timezone="UTC"; }
 if (!Object.hasOwn(locales,settings.language)) settings.language="en";
 return {...payload,settings,backend:{apache:"NOT_USED",php:"NOT_USED",mariadb:"NOT_USED",sqlite:"UNKNOWN",...payload?.backend},
   football:{today:0,tomorrow:0,week:0,month:0,live:0,...payload?.football},system:payload?.system || {},
   ai:{status:"UNKNOWN",...payload?.ai},providers:Array.isArray(payload?.providers)?payload.providers:[],
   tasks:Array.isArray(payload?.tasks)?payload.tasks:[],fixtures:Array.isArray(payload?.fixtures)?payload.fixtures:[]};
}
let S=bootstrapState(),received=false,view="today",selected="",timer,refreshing=false,busy=false,started=false,nextRefreshAt=0,limit=100,lastAI="",degraded=false;
const base=location.pathname.includes("/dragonhydra-football-live/")?"bridge.php":"api";
const num=x=>Number.isFinite(x)?x.toFixed(2):"—";
const pc=x=>Number.isFinite(x)?(100*x).toFixed(1)+"%":"—";
const zone=()=>S?.settings?.timezone||"UTC";
const fmt=(t,opts={})=>t?new Date(t).toLocaleString(S?.settings?.language||"en",{timeZone:zone(),...opts}):"Unavailable";
const day=t=>new Intl.DateTimeFormat("sv-SE",{timeZone:zone(),year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date(t));
function plus(d,n){const a=new Date(d+"T12:00Z");a.setUTCDate(a.getUTCDate()+n);return a.toISOString().slice(0,10)}
const age=t=>t?Math.max(0,(Date.now()-Date.parse(t))/1000):Infinity;
function fresh(f){if(f.cached||degraded)return "STALE";const a=age(f.observed_at);return f.status==="LIVE"?(a<=300?"LIVE":"STALE"):a<900?"FRESH":a<86400?"RECENT":"STALE"}
const ago=t=>{const a=age(t);return !Number.isFinite(a)?"never":a<60?"just now":a<3600?Math.floor(a/60)+" min ago":a<86400?Math.floor(a/3600)+" h ago":Math.floor(a/86400)+" d ago"};
async function data(op){
 if(window.Mobile){const response=await new Promise((resolve,reject)=>{const id="r"+Math.random().toString(36).slice(2);const timeout=setTimeout(()=>{delete window[id];reject(Error("Football service request timed out."))},270000);window[id]=v=>{clearTimeout(timeout);delete window[id];resolve(v)};window.Mobile.request(id,JSON.stringify(op||(window.DHRuntime?.offline?{op:"offline_snapshot"}:{})))});if(response.error)throw Error(response.error);return response}
 const controller=new AbortController();
 const deadline=setTimeout(()=>controller.abort(),op?270000:35000);
 try {const r=await fetch(!op&&window.DHRuntime?.offline?base+(base==="api"?"?offline=1":"?view=offline"):base,{signal:controller.signal,method:op?"POST":"GET",cache:"no-store",headers:op?{"Content-Type":"application/json","X-DHFL-Action":"1"}:{},body:op?JSON.stringify(op):undefined});if(!r.ok)throw Error("Local football service unavailable");const b=await r.json();if(b.error)throw Error(b.error);return b
 } catch(e) {if(e.name==="AbortError")throw Error("Football service request timed out.");if(e instanceof SyntaxError)throw Error("Invalid football service response.");throw e}
 finally {clearTimeout(deadline)}
}
function nav(){const labels=locales[S.settings.language]||english;$("nav").innerHTML=Object.keys(english).map(k=>'<button data-view="'+k+'" aria-current="'+(view===k)+'">'+esc(labels[k]||english[k])+'</button>').join("");$("title").textContent=view==="today"&&S.settings.language==="en"?"Today’s fixtures":(labels[view]||english[view]);document.body.classList.toggle("dark",S.settings.theme==="dark");document.documentElement.lang=S.settings.language||"en"}
function opts(id,values,text){const el=$(id),current=el.value;el.innerHTML='<option value="">'+text+'</option>'+[...new Set(values.filter(Boolean))].sort().map(s=>'<option>'+esc(s)+'</option>').join("");el.value=current}
function selectedRows(ignoreSearch=false){const d=day(Date.now()),q=$("search").value.toLocaleLowerCase().trim();return S.fixtures.filter(f=>{const x=day(f.event_at);if(!ignoreSearch&&(($("country").value&&f.country!==$("country").value)||($("league").value&&f.competition!==$("league").value)||!([f.home,f.away,f.competition,f.country].join(" ").toLocaleLowerCase().includes(q))))return false;
 return view==="today"?x===d:view==="tomorrow"?x===plus(d,1):view==="live"?fresh(f)==="LIVE":view==="week"?x>=d&&x<plus(d,7):view==="odds"?x>=d&&f.market.length:x.slice(0,7)===d.slice(0,7)}).sort((a,b)=>a.event_at.localeCompare(b.event_at))}
function evidence(f){return f.evidence.map(e=>'<p><b>'+esc(S.providers.find(p=>p.provider===e.provider)?.name||e.provider)+'</b> · '+esc(e.status)+' '+esc(e.score?.join("–")||"")+'<br><small>Kickoff '+esc(fmt(e.event_at))+' · retrieved '+esc(fmt(e.retrieved_at))+'<br>Provider ID '+esc(e.pid)+' · '+esc(e.hash?.slice(0,14))+' · '+esc(e.parser)+'</small><br><a class="elink" target="_blank" rel="noreferrer" href="'+esc(/^https:\/\//.test(e.url)?e.url:"#")+'">Source observation ↗</a></p>').join("")}
function row(n,v,format){return '<tr><th>'+esc(n)+'</th>'+(v||[null,null,null]).map(i=>'<td>'+format(i)+'</td>').join("")+'</tr>'}
function table(rows){return '<table class="odds"><thead><tr><th>1X2</th><th>Home</th><th>Draw</th><th>Away</th></tr></thead><tbody>'+rows+'</tbody></table>'}
function detail(f){
 if(!f){$("detail").innerHTML="";return}
 const m=f.model||{},quotes=f.market||[],q=quotes[0],stamp=fresh(f);
 $("detail").innerHTML='<article class="panel"><div class="feature"><div class="micro">'+esc(f.competition)+'</div><h2>'+esc(f.home)+' <small>vs</small> '+esc(f.away)+'</h2><small>'+esc(fmt(f.event_at,{weekday:"short",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}))+' · '+esc(zone())+'<br>'+esc(new Date(f.event_at).toLocaleString())+' device local · '+esc(f.event_at)+' UTC</small></div><div class="body"><div class="statline"><strong>'+esc(f.status==="LIVE"&&stamp==="STALE"?"Last reported live":f.status)+' '+esc(f.score?.join(" – ")||"")+'</strong><span class="tag">'+esc(stamp)+'</span></div><small>Source observed '+esc(ago(f.observed_at))+'</small><h3>DragonHydra forecast</h3>'+
 (m.probabilities?'<div class="bar">'+m.probabilities.map(v=>'<i style="width:'+100*v+'%"></i>').join("")+'</div>'+table(row("Probability",m.probabilities,pc)+row("Fair odds",m.fair,num))+'<small>Pre-match · '+esc(Object.keys(m.engines).join(" + "))+'<br>Model agreement '+esc(m.agreement.toLowerCase())+' · '+esc(m.uncertainty.join(" / "))+'</small>':'<p class="muted">'+esc(m.reason||"Insufficient model inputs")+'</p>')+
 '<h3>Observed market odds</h3>'+(q?'<b>'+esc(q.book)+'</b> <small>· '+esc((f.cached||degraded?"CACHED":fresh({observed_at:q.observed_at}))+" · "+ago(q.observed_at))+'</small>'+table(row("Decimal",q.prices,num)+row("Normalized",q.normalized,pc)+(q.delta?row("Model − market",q.delta,pc):""))+'<small>Overround '+pc(q.overround)+'</small><details><summary>'+quotes.length+' observed markets</summary>'+quotes.map(o=>'<p>'+esc(o.book)+' · '+esc(o.provider)+'<br>'+o.prices.map(num).join(' / ')+' · '+esc(fmt(o.observed_at))+'</p>').join("")+'</details>':'<p class="muted">Odds source unavailable for this fixture.</p>')+
 '<details><summary>Source evidence ('+f.evidence.length+')</summary>'+evidence(f)+'</details>'+(f.conflicts.length?'<p>Sources disagree on '+esc(f.conflicts.join(", "))+'</p>':'')+
 '<h3>Fixture analysis</h3><small>'+esc(S.ai.status)+'</small><div class="chiprow">'+["quick","deep","codex"].map((k,i)=>'<button class="smallbtn" data-ai="'+k+'">'+["Quick Qwen","Deep Qwen","Codex review"][i]+'</button>').join("")+'<button class="smallbtn" id="refreshmatch">Refresh match</button><button class="smallbtn" data-inspect="movement">Price changes</button><button class="smallbtn" data-inspect="simulate">Simulate</button><button class="smallbtn" data-inspect="compare">Compare AI</button></div><div id="answer">'+esc(lastAI)+'</div></div></article>';
}
function render(){
 nav();const labels=locales[S.settings.language]||english;const fixtures=["live","today","tomorrow","week","month","odds"].includes(view);
 $("filters").hidden=!fixtures;$("layout").hidden=!fixtures;$("page").hidden=fixtures;
 $("health").textContent=S.providers.filter(x=>x.state==="VERIFIED").length+" sources verified";
 $("date").textContent=fmt(Date.now(),{weekday:"long",day:"numeric",month:"long",year:"numeric"});
 const src=S.last_successful_acquisition||S.last_refresh||S.snapshot_at;$("meta").textContent="Last acquisition "+fmt(src)+" · Fixture changes "+fmt(S.last_fixture_update)+" · Market changes "+fmt(S.last_market_update)+" · "+zone()+" · "+S.ai.status+(degraded?" · Backend degraded · Cached fixtures":"");
 if(!fixtures){page();return}
 const source=selectedRows(true);opts("country",source.map(s=>s.country),"All countries");opts("league",source.filter(f=>!$("country").value||f.country===$("country").value).map(s=>s.competition),"All competitions");
 const rows=selectedRows();if(!rows.some(f=>f.id===selected)){selected=(rows.find(f=>f.model?.probabilities&&f.market.length)||rows[0])?.id;lastAI=""}
 const groups=new Map();for(const f of rows.slice(0,limit)){const key=day(f.event_at)+"|"+f.competition;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(f)}
 $("list").innerHTML='<p class="muted">'+rows.length+' fixtures · '+new Set(rows.map(f=>f.competition_id)).size+' competitions</p>'+[...groups.values()].map(g=>'<article class="group"><h2>'+esc(g[0].competition)+'<small>'+esc(g[0].country||"")+' · '+esc(day(g[0].event_at).slice(5))+'</small></h2>'+g.map(f=>'<button class="match '+(f.id===selected?"sel":"")+'" data-id="'+esc(f.id)+'"><time>'+esc(fmt(f.event_at,{hour:"2-digit",minute:"2-digit",hour12:false}))+'<br><small>'+esc(fresh(f)==="LIVE"?"● LIVE":fresh(f))+'</small></time><span class="teamlines"><span class="side">'+esc(f.home)+'</span><span class="side">'+esc(f.away)+'</span><small>'+esc(f.model?.probabilities?"DH "+f.model.probabilities.map(v=>Math.round(100*v)+"%").join(" / "):"Model pending")+(f.market.length?" · Market available":"")+'</small></span><span class="score">'+esc(f.score?.join("\n")||"vs")+'</span></button>').join("")+'</article>').join("")+(rows.length>limit?'<button id="more">Show more fixtures</button>':'')+(!rows.length?'<div class="card">No verified fixtures match this view. Check Sources for coverage and acquisition time.</div>':'');
 detail(rows.find(f=>f.id===selected))
}
function page(){if(view==="browser"||view==="workspace"){window.DHWorkspace?.draw(view);return;}let h="";if(view==="sources"){h=S.providers.map(p=>'<article class="card"><div class="statline"><b>'+esc(p.name)+'</b><span class="tag">'+esc(p.state)+'</span></div><p>'+esc(p.error||p.key_status)+' · Last success '+esc(fmt(p.last_success))+' · '+(p.fixtures||0)+' fixture observations · '+(p.latency_ms??"—")+' ms</p><a class="elink" target="_blank" rel="noreferrer" href="'+esc(p.docs)+'">Source documentation ↗</a> <button class="smallbtn" data-provider="'+esc(p.provider)+'">Refresh source</button></article>').join("")}
 else if(view==="system"){
 const c=S.settings;const backend='<div id="living-runtime" class="card"></div><section id="browser-system"></section>'+'<div class="card"><h2>Backend health</h2><p>'+esc(S.status||"Portable")+'</p>'+["apache","php","php_version","mariadb","mariadb_schema","sqlite","sqlite_schema","sqlite_user_version"].filter(k=>S.backend[k]!=null).map(k=>'<p>'+esc(k.replaceAll("_"," "))+' · '+esc(S.backend[k])+'</p>').join("")+'<p>Last successful acquisition '+esc(fmt(S.last_refresh))+'</p><p>'+esc(S.ai.status)+'</p></div>';h=backend+'<div class="card"><h2>Settings</h2>'+[["timezone","Time zone"],["refresh_interval","Refresh interval (seconds)"],["cache_mb","Capture cache (MB)"],["qwen_endpoint","Qwen endpoint"],["quick_model","Quick model ID"],["deep_model","Deep model ID"]].map(([k,l])=>'<label class="formrow">'+l+'<input id="s_'+k+'" value="'+esc(c[k])+'"></label>').join("")+
 [["language",["en","ro","de"]],["theme",["light","dark"]]].map(([k,opts])=>'<label class="formrow">'+k+'<select id="s_'+k+'">'+opts.map(v=>'<option '+(c[k]===v?"selected":"")+'>'+v+'</option>').join("")+'</select></label>').join("")+
 '<label><input type="checkbox" id="codex" '+(c.codex?"checked":"")+'> Enable Codex request handoff</label><h3>Enabled sources</h3><div class="chiprow">'+S.providers.map(p=>'<label><input type="checkbox" data-enable="'+p.provider+'" '+(p.enabled?"checked":"")+'>'+esc(p.name)+'</label>').join("")+'</div><button id="save" '+(received&&!degraded?'':'disabled')+'>Save settings</button>'+(window.Mobile?' <button id="pair">Desktop connection</button>':'')+'</div><div class="card"><h2>System status</h2><p>'+esc(S.version)+' · '+esc(S.backend.deployment_revision||S.commit||"release build")+'</p><p>SQLite · '+((S.storage_bytes||0)/1048576).toFixed(1)+' MiB · '+(S.validations||0)+' quarantined observations</p><p>Last completed refresh '+esc(fmt(S.tasks.find(t=>t.actor==="SOURCE_AGENT"&&t.state==="COMPLETE")?.finished_at))+'</p><p>Next scheduled refresh '+esc(fmt(nextRefreshAt||Date.now()+(c.refresh_interval||300)*1000))+'</p><p>'+esc(S.ai.api_auth)+' · Codex '+(S.ai.codex?"available":"unavailable")+'</p><h3>Recent tasks</h3>'+esc((S.tasks||[]).map(t=>t.actor+" "+t.state).join(" · ")||"No recorded tasks")+'</div>'}
 else if(view==="ai"){h='<div class="card"><h2>Local football analysis</h2><p>'+esc(S.ai.status)+' · '+esc(S.ai.endpoint||"Desktop service")+'</p><p>'+esc((S.ai.models||[]).join(", ")||"No active inference model")+'</p><p>Select a fixture for a quick or deep interpretation, or create a Codex review request.</p><button data-view="today">Browse today’s fixtures</button></div>'}
 else {const values=[...new Set(S.fixtures.flatMap(f=>view==="teams"?[f.home,f.away]:[f.competition]))].sort();h='<div class="card"><div class="chiprow">'+values.map(v=>'<button data-search="'+esc(v)+'">'+esc(v)+'</button>').join("")+'</div></div>'}
 $("page").innerHTML=h;if(view==="system"){window.DHRuntime?.draw();window.DHWorkspace?.draw("system")}
}
async function load(){
 try {
   const payload=await data();
   if(!Array.isArray(payload?.fixtures)) throw Error("Invalid fixture snapshot.");
   S=bootstrapState(payload); if(!received || degraded) $("message").textContent=""; received=true; degraded=S.status==="DEGRADED";
 } catch(e) {
   degraded=true;
   $("message").textContent=received?"Fixture service unavailable. Showing cached fixtures.":(e.message||"Fixture service temporarily unavailable.");
 }
 const interval=S.settings.refresh_interval*1000;nextRefreshAt=Date.now()+(S.refreshing?4000:interval);render();clearTimeout(timer);
 if(!started){started=true;if(!degraded&&!S.refreshing&&(!S.last_refresh||age(S.last_refresh)>interval/1000||S.fixtures.every(f=>f.cached))){timer=setTimeout(()=>act({op:"refresh"}),1000);return}}
 timer=setTimeout(()=>{if(degraded||S.refreshing||document.hidden||busy)load();else act({op:"refresh"})},Math.max(1000,nextRefreshAt-Date.now()))}
function refreshMessage(receipt){
 if(receipt.desktop_snapshot_read)return "Refresh complete · Read desktop snapshot · No provider requests";
 if(receipt.reused)return "Refresh complete · Previous acquisition receipt · No new requests";
 const result=receipt.result || receipt;
 const outcomes=Array.isArray(result)?result:[result];
 const sources=outcomes.flatMap(x=>x.providers||[]);
 const attempts=sources.filter(s=>s.requests>0);
 const failed=sources.filter(s=>["BLOCKED","UNAVAILABLE","RATE_LIMITED","FAILED"].includes(s.state));
 const state=outcomes.some(x=>x.state==="RUNNING")?"running":String(receipt.state||"unknown").toLowerCase();
 let text="Refresh "+state;
 if(receipt.reused) text+=" · Previous acquisition receipt";
 if(sources.length) text+=" · HTTP requests "+attempts.reduce((n,s)=>n+s.requests,0)+" · Sources queried "+attempts.length+" · Provider responses acquired "+outcomes.reduce((n,x)=>n+(x.successful_acquisitions||0),0)+" · Fixtures updated "+outcomes.reduce((n,x)=>n+(x.fixtures_updated||0),0)+" · Market snapshots "+outcomes.reduce((n,x)=>n+(x.market_snapshots_updated||0),0)+" · Source failures "+failed.length;
 if(receipt.duration_ms!=null) text+=" · "+(receipt.duration_ms/1000).toFixed(1)+" s";
 return text;
}
async function act(a){if(window.DHRuntime?.offline&&["refresh","ai"].includes(a.op)){$("message").textContent="Offline mode · use Retry connection in System.";return}if(busy)return;busy=true;$("refresh").disabled=true;clearTimeout(timer);$("message").textContent=a.op==="ai"?"Analysis in progress…":a.op==="refresh"?"Refreshing…":"Updating…";try{const r=await data(a);if(a.op==="ai")lastAI=r.result?.text||r.result?.message||r.result?.state||r.state;$("message").textContent=a.op==="refresh"?refreshMessage(r):a.op==="settings"?"Settings saved.":lastAI;await load()}catch(e){$("message").textContent=e.message||"Service temporarily unavailable";nextRefreshAt=Date.now()+S.settings.refresh_interval*1000;timer=setTimeout(load,S.settings.refresh_interval*1000)}finally{busy=false;$("refresh").disabled=false}}
document.addEventListener("click",e=>{const b=e.target.closest("button");if(!b||!S)return;const d=b.dataset;if(d.view){view=d.view;limit=100;$("search").value="";$("country").value="";$("league").value="";$("message").textContent="";render()}else if(d.id){selected=d.id;lastAI="";render();if(innerWidth<741)$("detail").scrollIntoView({behavior:"smooth"})}else if(d.search){view="month";$("search").value=d.search;render()}else if(d.inspect)inspectFixture(d.inspect);else if(d.ai)act({op:"ai",fixture:selected,role:d.ai});else if(d.provider)act({op:"refresh",provider:d.provider});else if(b.id==="pair"&&window.Mobile)window.Mobile.configure();else if(b.id==="refresh")act({op:"refresh"});else if(b.id==="refreshmatch")act({op:"refresh",fixture:selected});else if(b.id==="more"){limit+=100;render()}else if(b.id==="save"){const v={};for(const k of ["timezone","refresh_interval","cache_mb","qwen_endpoint","quick_model","deep_model","language","theme"])v[k]=["refresh_interval","cache_mb"].includes(k)?Number($("s_"+k).value):$("s_"+k).value;v.codex=$("codex").checked;v.disabled=[...document.querySelectorAll("[data-enable]")].filter(x=>!x.checked).map(x=>x.dataset.enable);act({op:"settings",values:v})}});
for(const id of ["search","country","league"])$(id).addEventListener(id==="search"?"input":"change",()=>{limit=100;render()});
window.addEventListener("dhfl-mode-change",()=>load());
setInterval(()=>{$("clock").textContent=fmt(Date.now(),{hour:"2-digit",minute:"2-digit",timeZoneName:"short"})},1000);render();$("message").textContent="Loading fixtures…";load();


async function inspectFixture(op){try{const r=await data({op,fixture:selected});lastAI=op==="movement"?(r.changes?.length?r.changes.map(x=>x.book+" "+x.before.join("/")+" → "+x.after.join("/")).join(" · "):"No recorded price changes."):op==="simulate"?(r.frequencies?r.trials+" simulations · "+r.frequencies.map(pc).join(" / "):"Model unavailable"):(r.analyses?.length?r.analyses.map(x=>x.actor+" · "+x.model+" · "+x.text).join(" / "):"No comparative analyses available");if($("answer"))$("answer").textContent=lastAI}catch(e){if($("answer"))$("answer").textContent=e.message}}