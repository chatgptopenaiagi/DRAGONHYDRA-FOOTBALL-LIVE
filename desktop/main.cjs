'use strict';
const {app,BrowserWindow,ipcMain,session}=require('electron');
const path=require('node:path');
const {openSource,isolated}=require('./public-web.cjs');
const {Review}=require('./codex.cjs');

function local(value,shared){
  const u=new URL(value);
  if (u.protocol!=='http:' || !['localhost','127.0.0.1'].includes(u.hostname) || u.username || u.password ||
      u.search || u.hash || u.pathname!==(shared?'/dragonhydra-football-live/':'/'))throw Error('Invalid local gateway');
  return u.href;
}
const gateway=local(process.env.DHFL_GATEWAY,false);
const primary=local(process.env.DHFL_LANDING,true);
const tabs=new Map(),opening=new Set();let main,landing=gateway,monitor,closing=false,busy=false,renderer='STARTING',api='UNKNOWN',qwen='UNKNOWN';
let lastEvent='',lastReport='',lastTime=0;
const review=new Review(app.getPath('userData'),event);
app.commandLine.appendSwitch('force-webrtc-ip-handling-policy','disable_non_proxied_udp');
function event(kind){
  lastEvent=kind;
  if(main&&!main.isDestroyed()&&!main.webContents.isDestroyed())main.webContents.send('dhfl:change',kind);
}
async function json(url,body,ms=12000){
  const opts={redirect:'error',signal:AbortSignal.timeout(ms)};
  if(body){opts.method='POST';opts.headers={'Content-Type':'application/json','X-DHFL-Action':'1'};opts.body=JSON.stringify(body);}
  const r=await fetch(url,opts);
  if(!r.ok)throw Error('Local service unavailable');
  return r.json();
}
function publicState(){
  return {browser_engine:'Chromium',browser_version:process.versions.chrome,electron_version:process.versions.electron,
    renderer_health:renderer,source_tabs:tabs.size,api_state:api,qwen_state:qwen,codex_state:review.panel.connection==='READY'?'READY':review.panel.connection==='CONNECTING'?'STARTING':'OFFLINE'};
}
async function publish(){
  const body=publicState(),hash=JSON.stringify(body)+landing;
  if(hash===lastReport && Date.now()-lastTime<45000)return;
  try{
    await json(gateway+'api/v1/browser-health',{value:body});
    if(landing!==gateway)await json(landing+'api/v1/browser-health',{value:body});
    lastReport=hash;lastTime=Date.now();
  }catch{}
}
async function route(){
  if(busy||closing)return;busy=true;
  try {
    let dest=gateway;
    try{
      const observed=await json(gateway+'runtime');
      if(!['EXISTING_XAMPP','PORTABLE_BACKEND'].includes(observed.mode))throw Error('Using portable cache');
      const s=await json(primary+'bridge.php?view=status',null,7000);
      if(s.schema_version==='1' && s.version==='0.1.0-beta.5' && s.backend?.mariadb==='READY'){
        dest=primary;qwen=s.ai?.models?.length?'READY':s.ai?.status==='ON DEMAND'?'DEGRADED':'OFFLINE';
      }
    }catch{}
    if(dest!==landing||!main.webContents.getURL()){
      landing=dest;await main.loadURL(dest);event('BACKEND_CHANGED');
    }
    api='READY';await publish();
  }catch{api='OFFLINE';}finally{busy=false;}
}
function guard(e){
  if(!main||e.sender!==main.webContents||e.senderFrame!==main.webContents.mainFrame||
    e.senderFrame.url!==landing)throw Error('Match Centre only');
}
ipcMain.handle('dhfl:status',e=>{guard(e);return {...publicState(),review:review.panel,last_event:lastEvent};});
ipcMain.handle('dhfl:open-source',async(e,id)=>{
  guard(e);if(!/^(WEB0[1-9]|WEB10|CUSTOM11)$/.test(id))throw Error('Unknown workspace');
  const base=landing;
  const rows=(await json(base+'api/v1/sources')).sources;
  const s=rows.find(s=>s.source_id===id);
  if(!s?.enabled||s.mode!=='WEB')throw Error('Web source unavailable');
  const prior=tabs.get(id);
  if(prior?.generation===s.generation && !prior.win.isDestroyed()){prior.win.focus();return;}
  if(opening.has(id))return;
  opening.add(id);
  try{
  if(prior)prior.win.close();
  const win=await openSource({BrowserWindow,session},s,async result=>{
    try{await json(base+'api/v1/workspace',{...result,action:'observe',source_id:id,generation:s.generation});event('SOURCE_REFRESHED');}catch{}
  },()=>{if(tabs.get(id)?.generation===s.generation)tabs.delete(id);event('SOURCE_CLOSED');});
  tabs.set(id,{win,generation:s.generation});event('SOURCE_OPENED');
  }finally{opening.delete(id);}
});
ipcMain.handle('dhfl:review',async(e,op,id)=>{
  guard(e);
  if(op==='connect')await review.connect();
  else if(op==='interrupt')await review.interrupt();
  else if(op==='challenge' && /^[a-z0-9_-]{1,80}$/i.test(id)){
    const context=await json(landing+'api/v1/research',{intent:'Challenge',fixture:id});
    await review.start(context.context);
  }else throw Error('Unsupported review request');
  return review.panel;
});
app.whenReady().then(async()=>{
  const ses=session.fromPartition('dhfl-match-centre');
  ses.setPermissionRequestHandler((_w,_p,cb)=>cb(false));ses.setPermissionCheckHandler(()=>false);
  ses.webRequest.onBeforeRequest((d,cb)=>{
    const u=new URL(d.url), permitted=[gateway,primary].some(base=>{
      const b=new URL(base);return u.origin===b.origin&&u.pathname.startsWith(b.pathname);
    });
    cb({cancel:!permitted});
  });
  main=new BrowserWindow({width:1380,height:900,minWidth:720,title:'DragonHydra Football Live',autoHideMenuBar:true,
    webPreferences:{...isolated,session:ses,preload:path.join(__dirname,'preload.cjs')}});
  main.webContents.setWindowOpenHandler(()=>({action:'deny'}));
  main.webContents.on('will-navigate',(e,url)=>{if(url!==landing)e.preventDefault();});
  main.webContents.on('will-redirect',e=>e.preventDefault());
  main.webContents.on('will-frame-navigate',e=>{if(!e.isMainFrame)e.preventDefault();});
  main.webContents.on('did-finish-load',()=>{renderer='READY';event('RENDERER_READY');});
  let crashes=[];
  main.webContents.on('render-process-gone',()=>{
    renderer='FAILED';crashes=crashes.filter(t=>Date.now()-t<60000);crashes.push(Date.now());
    if(!closing&&crashes.length<=2)setTimeout(()=>{if(!closing)void main.loadURL(landing).catch(()=>{});},500);
  });
  main.on('closed',()=>{closing=true;for(const {win} of tabs.values())win.destroy();app.quit();});
  await route();monitor=setInterval(route,15000);
});
app.on('before-quit',()=>{closing=true;clearInterval(monitor);review.stop();});
app.on('window-all-closed',()=>app.quit());
