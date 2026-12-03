'use strict';
const http = require('node:http');
const net = require('node:net');
const dns = require('node:dns').promises;

function publicAddress(ip) {
  if (!net.isIPv4(ip)) return false;
  const [a,b,c] = ip.split('.').map(Number);
  return !(a===0 || a===10 || a===127 || a>=224 || (a===100 && b>=64 && b<=127) ||
    (a===169 && b===254) || (a===172 && b>=16 && b<=31) ||
    (a===192 && (b===168 || b===0 || (b===88 && c===99))) ||
    (a===198 && (b===18 || b===19 || (b===51 && c===100))) ||
    (a===203 && b===0 && c===113));
}

function publicURL(value) {
  const u = new URL(value);
  if (u.protocol!=='https:' || u.port || u.username || u.password ||
      !/^[a-z0-9-]+(?:\.[a-z0-9-]+)+$/.test(u.hostname) ||
      /\.(localhost|internal|local)$/.test(u.hostname) || net.isIP(u.hostname)) throw Error('Public HTTPS host required');
  return u;
}

async function tunnel(host) {
  const clients = new Set();
  const server = http.createServer((_req,res)=>{res.writeHead(403);res.end();});
  server.on('connection',socket=>{
    clients.add(socket);socket.once('close',()=>clients.delete(socket));socket.on('error',()=>{});
  });
  server.on('connect',async (req,client,head)=>{
    if (req.url!==host+':443' || clients.size>48) return client.destroy();
    try {
      const ips = await dns.resolve4(host);
      if (!ips.length || !ips.every(publicAddress) || client.destroyed) return client.destroy();
      const peer = net.connect({host:ips[0],port:443});
      client.once('close',()=>peer.destroy());peer.once('close',()=>client.destroy());
      peer.on('error',()=>client.destroy());peer.setTimeout(30000,()=>peer.destroy());
      peer.once('connect',()=>{
        client.write('HTTP/1.1 200 Connection Established\r\n\r\n');
        if (head.length) peer.write(head);
        client.pipe(peer);peer.pipe(client);
      });
    } catch {client.destroy();}
  });
  await new Promise((ok,fail)=>{server.once('error',fail);server.listen(0,'127.0.0.1',ok);});
  return {port:server.address().port,close(){for(const s of clients)s.destroy();server.close();}};
}

function extract() {
  if(/^(just a moment|access denied|captcha|verify you are human|checking your browser)/i.test(document.title))return {blocked:true};
  const obs={title:document.title.slice(0,160)};
  const text=v=>typeof v==='string'?v.slice(0,160):'';
  for(const script of Array.from(document.querySelectorAll('script[type="application/ld+json"]')).slice(0,10)) {
    if (script.textContent.length>65536) continue;
    try {
      const doc=JSON.parse(script.textContent);
      const rows=Array.isArray(doc)?doc:(doc['@graph']||[doc]);
      const item=rows.slice(0,40).find(x=>x && [x['@type']].flat().includes('SportsEvent'));
      if(item) {
        Object.assign(obs,{home:text(item.homeTeam?.name),away:text(item.awayTeam?.name),kickoff:text(item.startDate),
          competition:text(item.superEvent?.name),status:text(item.eventStatus)});
        break;
      }
    } catch {}
  }
  return obs;
}

const isolated = Object.freeze({nodeIntegration:false,nodeIntegrationInWorker:false,nodeIntegrationInSubFrames:false,
  contextIsolation:true,sandbox:true,webSecurity:true,allowRunningInsecureContent:false,webviewTag:false,devTools:false});

async function openSource({BrowserWindow,session},slot,onResult,onClose) {
  const origin=publicURL(slot.url);
  const proxy=await tunnel(origin.hostname);
  const partition='dhfl-source-'+slot.source_id+'-'+slot.generation;
  const ses=session.fromPartition(partition,{cache:false});
  try {
    await ses.setProxy({mode:'fixed_servers',proxyRules:'http://127.0.0.1:'+proxy.port,proxyBypassRules:'<-loopback>'});
    await ses.closeAllConnections();
    ses.setPermissionRequestHandler((_wc,_p,cb)=>cb(false));
    ses.setPermissionCheckHandler(()=>false);
    ses.setDevicePermissionHandler(()=>false);
    if (ses.listenerCount('will-download')===0) ses.on('will-download',e=>e.preventDefault());
    const allowed=value=>{try{return publicURL(value).origin===origin.origin;}catch{return false;}};
    ses.webRequest.onBeforeRequest((d,cb)=>cb({cancel:!allowed(d.url)}));
    const win=new BrowserWindow({title:slot.name,width:950,height:720,autoHideMenuBar:true,webPreferences:{...isolated,session:ses}});
    const wc=win.webContents;wc.setWindowOpenHandler(()=>({action:'deny'}));
    wc.setWebRTCIPHandlingPolicy('disable_non_proxied_udp');
    wc.on('will-attach-webview',e=>e.preventDefault());
    wc.on('will-navigate',(e,target)=>{if(!allowed(target))e.preventDefault();});
    wc.on('will-redirect',(e,target)=>{if(!allowed(target))e.preventDefault();});
    const start=Date.now();let state='READY';
    wc.on('did-navigate',(_e,_url,code)=>{state=code===401?'AUTH_REQUIRED':[403,429].includes(code)?'BLOCKED':code>=400?'UNAVAILABLE':'READY';});
    wc.on('did-finish-load',async()=>{
      if (!allowed(wc.getURL())) return;
      const here=new URL(wc.getURL());here.search='';here.hash='';
      try {
        const observation=state==='READY'?await wc.executeJavaScriptInIsolatedWorld(1001,[{code:'('+extract.toString()+')()'}]):{};
        await onResult({state:observation.blocked?"BLOCKED":state,last_url:here.href,observation,latency:Date.now()-start});
      } catch {await onResult({state:'UNAVAILABLE'});}
    });
    wc.on('did-fail-load',(_e,code,_message,_u,main)=>{if(main&&code!==-3)void onResult({state:'UNAVAILABLE'});});
    wc.on('render-process-gone',()=>void onResult({state:'UNAVAILABLE'}));
    win.on('closed',()=>{proxy.close();onClose();});
    void wc.loadURL(origin.href).catch(()=>{});
    return win;
  } catch(e){proxy.close();throw e;}
}
module.exports={openSource,isolated,publicURL,publicAddress,tunnel};
