"use strict";
(() => {
 const states=new Set(["READY","STARTING","DEGRADED","OFFLINE","STALE","BLOCKED","FAILED","UNKNOWN","NOT_REQUIRED"]);
 const modes=new Set(["EXISTING_XAMPP","PORTABLE_BACKEND","LOCAL_CACHE","LOCAL_OFFLINE","DESKTOP_CONNECTED","REMOTE_CONFIGURED"]);
 const labels={apache:"Apache",php:"PHP",mariadb:"MariaDB",database:"Football database",sqlite:"SQLite",network:"Network",qwen_4b:"Qwen 4B",qwen_30b:"Qwen 30B",codex:"Codex",bridge:"Desktop bridge",football:"Fixture service"};
 const initial=()=>({schema_version:1,platform:"unknown",mode:"LOCAL_CACHE",installation:"unknown",health:"STARTING",fallback:false,revision:-1,components:{},last_change:"",next_action:""});
 function apply(old,msg){
   if(!msg||msg.schema_version!==1||!["snapshot","delta"].includes(msg.kind)||!Number.isSafeInteger(msg.revision)||msg.revision<0||!states.has(msg.health)||!modes.has(msg.mode)||typeof msg.platform!=="string"||!msg.components||typeof msg.components!=="object"||Array.isArray(msg.components))return null;
   if(msg.kind==="delta"&&(msg.from!==old.revision||old.platform!==msg.platform||msg.revision<msg.from))return null;
   const components=msg.kind==="delta"?{...old.components}:{};
   for(const id of Object.keys(labels)){
     const item=msg.components[id];
     if(item && states.has(item.status))components[id]={status:item.status,reason_code:String(item.reason_code||""),observed_at:String(item.observed_at||"")};
   }
   return {schema_version:1,platform:msg.platform,mode:msg.mode,installation:String(msg.installation||"unknown"),health:msg.health,fallback:msg.fallback===true,revision:msg.revision,components,last_change:String(msg.last_change||""),next_action:String(msg.next_action||"")};
 }
 if(typeof module!=="undefined"&&module.exports){module.exports={apply,initial};return}
 let state=initial(),offline=false,inflight=false,reason="",generation=0;
 function draw(){
   const panel=document.getElementById("living-runtime");if(!panel)return;
   const entry=(tag,text)=>{const el=document.createElement(tag);el.textContent=text;panel.appendChild(el);return el};
   panel.replaceChildren();entry("h2","Living Runtime");entry("p",state.mode+" · "+state.platform+" · "+state.health);
   for(const [id,label] of Object.entries(labels)){
     const c=state.components[id];entry("div",label+" · "+(c?.status||"UNKNOWN")+(c?.reason_code?" · "+c.reason_code:""));
   }
   entry("p","Fallback "+(state.fallback?"active":"inactive")+" · Last change "+(state.last_change||"Awaiting observation"));
   const actions={REVIEW_CONFIGURATION:"Check the runtime configuration.",RESTORE_CACHE_OR_BACKEND:"Restore the fixture cache or reconnect the backend.",RETRY_PAIRED_ENDPOINT:"Retry the configured desktop connection.",BROWSE_OFFLINE:"Cached fixtures are available offline.",USE_CACHE_AND_RECHECK:"Using cached fixtures while the backend recovers."};
   if(actions[state.next_action])entry("p",actions[state.next_action]);
   if(reason)entry("p",reason);
   for(const [op,title] of [["diagnose","Check again"],["verify","Diagnose"],["start","Start backend"],[offline?"retry":"offline",offline?"Retry connection":"Use offline mode"]]){
     if(op==="start"&&(window.Mobile||location.pathname.includes("/dragonhydra-football-live/")))continue;
     const b=entry("button",title);b.className="smallbtn";b.disabled=inflight;b.onclick=()=>check(op);
   }
 }
 async function check(op="sample"){
   if(inflight)return;
   inflight=true;
   let modeChanged=op==="offline"||op==="retry";
   if(modeChanged){offline=op==="offline";state=initial();generation++;op="sample"}
   draw();
   try{
     const before=generation;
     const read=async since=>{
       if(window.Mobile)return data({op:"runtime",since,offline,probe:op});
       const php=location.pathname.includes("/dragonhydra-football-live/");
       const get=op==="sample";
       const url=php?"bridge.php?view=runtime":"runtime";
       const params=(php?"&":"?")+"since="+since+"&offline="+Number(offline);
       const response=await fetch(url+ (get?params:""),{method:get?"GET":"POST",cache:"no-store",
         headers:get?{}:{"Content-Type":"application/json","X-DHFL-Action":"1"},
         body:get?undefined:JSON.stringify({op:php?"runtime":op,probe:op,offline}),signal:AbortSignal.timeout(35000)});
       if(!response.ok)throw Error();return response.json()
     };
     let result=apply(state,await read(state.revision));
     if(!result&&state.revision>=0)result=apply(initial(),await read(-1));
     if(!result)throw Error();
     if(before===generation){
       if(state.revision>=0 && (result.mode!==state.mode||result.fallback!==state.fallback))modeChanged=true;
       state=result;reason=""
     }
   }catch{state={...state,health:state.revision<0?"UNKNOWN":"STALE"};reason="Runtime observation unavailable."}
   finally{inflight=false;draw();if(modeChanged)window.dispatchEvent(new Event("dhfl-mode-change"))}
 }
 window.DHRuntime={draw,check,get offline(){return offline},get state(){return state}};
 document.addEventListener("DOMContentLoaded",()=>check());
 window.addEventListener("online",()=>check("diagnose"));window.addEventListener("offline",()=>check("diagnose"));
 setInterval(()=>{if(!document.hidden)check()},45000);
})();
