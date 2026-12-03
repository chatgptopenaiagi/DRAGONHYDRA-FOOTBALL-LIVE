"use strict";
(() => {
 const configs=["name","url","mode","enabled","api_base","method","auth","headers","query","mapping","refresh_interval"];
 const cached=new Map();
 let reviewTimer,stream,epoch=0,lastEvent="",activeId="WEB01",latestSources=[],pending=false,scheduled;
 const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=String(text);if(cls)n.className=cls;return n};
 const card=(host,title)=>{const n=el("article",null,"card");n.append(el("h2",title));host.append(n);return n};
 const line=(n,label,value)=>{n.append(el("p",label+" · "+(value??"Unavailable")));};
 const btn=(p,label,act)=>{const n=el("button",label,"smallbtn");n.type="button";n.onclick=async()=>{n.disabled=true;try{await act();}catch(e){$("message").textContent=e.message;}finally{n.disabled=false;}};p.append(n);return n;};
 const baseURL=()=>new URL("api/v1/",location.href);
 async function api(name,body){
   if(window.Mobile)return data({op:name==="sources"?"workspace":name,...body});
   const options={signal:AbortSignal.timeout(name==="research"?270000:22000),cache:"no-store"};
   if(body)Object.assign(options,{method:"POST",headers:{"Content-Type":"application/json","X-DHFL-Action":"1"},body:JSON.stringify(body)});
   let r;try{r=await fetch(new URL(name,baseURL()),options);}catch{throw Error("Local service unavailable");}
   if(!r.ok)throw Error(r.status===422?"Invalid source configuration":"Local operation unavailable ("+r.status+")");
   const v=await r.json();if(v.error)throw Error(v.error);return v;
 }
 function editor(host,s){
   const details=el("details");details.append(el("summary","Configure source"));host.append(details);
   const form=el("form");details.append(form);
   const fields={};
   function add(k,label,choices){
     const l=el("label",label),n=el(choices?"select":(["mapping","headers","query"].includes(k)?"textarea":"input"));
     if(choices)for(const v of choices){const o=el("option",v);o.value=v;n.append(o);}
     if(k==="enabled"){n.type="checkbox";n.checked=s[k];}else n.value=typeof s[k]==="object"?JSON.stringify(s[k]):(s[k]??"");
     if(k==="refresh_interval"){n.type="number";n.min="60";n.max="86400";}
     fields[k]=n;l.append(n);form.append(l);
   }
   add("name","Source name");add("url","Public HTTPS URL");add("enabled","Enabled");add("refresh_interval","Freshness interval (seconds)");
   if(s.source_id==="CUSTOM11"){
     add("mode","Mode",["WEB","API"]);add("api_base","API endpoint");add("method","HTTP method",["GET","POST"]);
     add("auth","Backend authentication",["NONE","API_KEY","BEARER"]);add("headers","Public headers (JSON)");add("query","Public query parameters (JSON)");
     add("mapping","JSON field paths, e.g. {\"home\":\"match.home.name\"}");
     form.append(el("p","Credentials are configured privately on the backend for the API hostname.","muted"));
   }
   const save=el("button","Save source","smallbtn");form.append(save);
   form.onsubmit=async e=>{e.preventDefault();save.disabled=true;try{
     const config={};for(const k of configs){const n=fields[k];config[k]=!n?s[k]:k==="enabled"?n.checked:k==="refresh_interval"?Number(n.value):["headers","query","mapping"].includes(k)?JSON.parse(n.value):n.value;}
     await api("workspace",{action:"configure",source_id:s.source_id,config});await draw("browser");
   }catch(err){$("message").textContent=err.message;}finally{save.disabled=false;}};
 }
 function comparison(host,f){
   if(!f)return;
   const block=card(host,f.home+" vs "+f.away);
   const tbl=el("table",null,"odds"),head=el("tr");for(const l of ["Source","Teams / competition","Kickoff","Score / status","Market","Observed"])head.append(el("th",l));tbl.append(head);block.append(tbl);
   const add=(...values)=>{const row=el("tr");for(const v of values)row.append(el("td",v??"—"));tbl.append(row);};
   for(const e of f.evidence||[]){const market=(f.market||[]).filter(m=>m.provider===e.provider).map(m=>m.prices?.join(" / ")).join(", ");
     add(e.provider,f.home+" / "+f.away+" · "+f.competition,e.event_at,(e.score?.join("–")||"—")+" · "+e.status,market||"Unavailable",e.retrieved_at);}
   const fold=v=>String(v||"").trim().toLowerCase();
   for(const s of latestSources){const o=s.observation||{};if((!o.kickoff||!f.event_at||o.kickoff.slice(0,10)===f.event_at.slice(0,10))&&fold(o.home)===fold(f.home)&&fold(o.away)===fold(f.away))
     add(s.source_id,o.home+" / "+o.away+" · "+(o.competition||"—"),o.kickoff,[o.score,o.status].filter(Boolean).join(" · "),o.odds,s.freshness+" · "+s.observed_at);}
   if(f.conflicts?.length)line(block,"Source disagreements",JSON.stringify(f.conflicts));
 }
 function fixturePicker(host){
   const n=el("select");n.setAttribute("aria-label","Review fixture");
   const rows=S.fixtures||[];for(const f of rows){const o=el("option",f.home+" vs "+f.away+" · "+f.competition);o.value=f.id;n.append(o);}
   n.value=selected||rows[0]?.id||"";if(n.value)selected=n.value;
   n.onchange=()=>{selected=n.value;void draw(view);};host.append(n);return rows.find(f=>f.id===selected);
 }
 function sources(host){
   const controls=card(host,"Football source workspaces"),choices=el("div",null,"chiprow");controls.append(choices);
   for(const s of latestSources){const b=btn(choices,s.source_id==="CUSTOM11"?"Custom source / API":s.source_id,()=>{activeId=s.source_id;return draw("browser");});b.setAttribute("aria-pressed",String(activeId===s.source_id));}
   const s=latestSources.find(s=>s.source_id===activeId);if(!s)return;
   const panel=card(host,s.name);line(panel,s.source_id+" · "+s.mode,s.enabled?s.state:"Disabled");
   line(panel,"Source",s.last_url||s.url);line(panel,"Freshness",s.freshness+" · "+(s.observed_at||"No observation"));
   if(s.content_hash)line(panel,"Capture",s.parser+" · "+s.content_hash.slice(0,16));
   if(s.last_failure)line(panel,"Last unsuccessful observation",s.last_failure);
   if(s.observation?.title)line(panel,"Page title",s.observation.title);
   if(s.enabled && s.mode==="WEB" && window.DHDesktop)btn(panel,"Open isolated browser",()=>window.DHDesktop.openSource(s.source_id));
   if(s.enabled && s.mode==="API" && !window.Mobile)btn(panel,"Fetch mapped fields",async()=>{await api("workspace",{action:"refresh",source_id:s.source_id});await draw("browser");});
   if(!window.Mobile)editor(panel,s);
   else panel.append(el("p","Source observations are read from the paired desktop or its last cached workspace.","muted"));
   comparison(host,fixturePicker(host));
 }
 function renderReview(host,p){
   let box=host.querySelector("#codex-review");
   if(box)box.replaceChildren(el("h2","Codex review"));
   else{box=card(host,"Codex review");box.id="codex-review";}
   line(box,"Connection",p?.connection||"Desktop connection required");
   if(!window.DHDesktop)return;
   line(box,"Thread",p?.thread||"No active thread");line(box,"Task",p?.task||"None");line(box,"Progress",p?.state||"IDLE");line(box,"Approval",p?.approval||"NO_ACTIONS");
   for(const e of (p?.events||[]).slice(-4))line(box,e.kind,e.at);
   if(p?.task===selected && p?.result)box.append(el("p",p.result));if(p?.error)box.append(el("p",p.error));
   btn(box,"Connect Codex",async()=>{await window.DHDesktop.review("connect");await draw("workspace");});
   if(p?.state==="RUNNING")btn(box,"Interrupt",()=>window.DHDesktop.review("interrupt"));
 }
 function ai(host,desktop){
   const f=fixturePicker(host);if(!f){host.append(el("p","Select a current fixture to start a review."));return;}
   comparison(host,f);
   const b=card(host,"Forecast and interpretation");line(b,"DragonHydra H / D / A",f.model?.probabilities?.map(v=>(100*v).toFixed(1)+"%").join(" / "));
   line(b,"Market H / D / A",(f.market||[]).map(m=>m.prices?.join(" / ")).join(", ")||"Unavailable");
   line(b,"Uncertainty",JSON.stringify(f.model?.uncertainty||f.model?.reason||"Unknown"));
   for(const intent of ["Analyze","Explain","Challenge","Compare","Ask for evidence","Research need"])btn(b,intent,async()=>{
     if(pending)return;pending=true;
     try{
       if(intent==="Challenge"&&window.DHDesktop)await window.DHDesktop.review("challenge",f.id);
       else{
         const v=await api("research",{fixture:f.id,intent});let result=v.analysis?.result?.text||v.analysis?.reason||v.analysis?.result?.message;
         if(intent==="Compare")result=(v.interpretations||[]).map(i=>i.actor+" · "+i.model+" · "+i.text).join("\n")||"No model interpretations recorded.";
         if(!result)result=intent==="Challenge"?"Open the desktop application to request a Codex review.":intent==="Ask for evidence"?JSON.stringify(v.context?.evidence):JSON.stringify(v.context?.model);
         cached.set(f.id+"/"+intent,v.route+" · "+(result||"Unavailable"));
       }
     }finally{pending=false;}await draw("workspace");
   });
   for(const [k,v] of cached)if(k.startsWith(f.id+"/"))line(b,k.split("/")[1],v);
   renderReview(host,desktop?.review);
 }
 function monitor(){
   if(window.Mobile||stream||!window.EventSource)return;
   stream=new EventSource(new URL("events",baseURL()));
   stream.addEventListener("RUNTIME_CHANGED",()=>{lastEvent="RUNTIME_CHANGED";});
 }
 async function draw(which){
   const seq=++epoch,host=$(which==="system"?"browser-system":"page");if(!host)return;
   if(which!=="system")host.replaceChildren(el("p","Loading workspace…","muted"));
   monitor();
   try{
     const [rows,desk]=await Promise.all([api("sources"),window.DHDesktop?.status()]);
     if(seq!==epoch||view!==which)return;latestSources=rows.sources||[];host.replaceChildren();
     if(which==="browser")sources(host);
     if(which==="workspace")ai(host,desk);
     if(which==="system"){
       const d=desk||await api("browser-health");if(seq!==epoch||view!==which)return;
       const b=card(host,"Browser and intelligence");for(const k of ["browser_engine","browser_version","electron_version","renderer_health","source_tabs","codex_state","qwen_state","api_state"])line(b,k.replaceAll("_"," "),d[k]);
       line(b,"Workspaces",latestSources.filter(s=>s.enabled).length+" enabled / "+latestSources.length+" slots");
       line(b,"Last event",desk?.last_event||lastEvent||"Awaiting change");
     }
   }catch(e){if(seq===epoch && view===which)host.replaceChildren(el("p",e.message||"Workspace unavailable","card"));}
 }
 window.DHDesktop?.onChange(kind=>{
   lastEvent=kind;
   if(kind==="CODEX_EVENT" && view==="workspace"){
     if(!reviewTimer)reviewTimer=setTimeout(async()=>{
       reviewTimer=undefined;
       try{const state=await window.DHDesktop.status();if(view==="workspace" && $("codex-review"))renderReview($("page"),state.review);}
       catch{if(view==="workspace" && $("codex-review"))renderReview($("page"),{connection:"DISCONNECTED"});}
     },120);
     return;
   }
   clearTimeout(scheduled);scheduled=setTimeout(()=>{if(view==="workspace"&&!pending)void draw(view);else if(view==="system")void draw(view);else if(view==="browser"&&!document.querySelector("#page details[open]"))void draw(view);},350);});
 window.addEventListener("pagehide",()=>stream?.close());
 window.DHWorkspace={draw};
})();
