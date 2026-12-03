'use strict';
// Inspect only the QA-launched Chromium instance on loopback.
const assert = require('node:assert/strict');
async function check(port,id) {
  assert(/^\d+$/.test(port));
  const rows=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json();
  const target=rows.find(t=>t.id===id);
  assert(target);
  const ws=new WebSocket(target.webSocketDebuggerUrl);
  const timer=setTimeout(()=>{ws.close();process.exitCode=1;},15000);
  ws.onopen=()=>ws.send(JSON.stringify({id:1,method:'Runtime.evaluate',params:{
     expression:"typeof window.require+' '+typeof window.DHDesktop",returnByValue:true}}));
  ws.onmessage=event=>{
    const value=JSON.parse(event.data);
    if(value.id!==1)return;
    try{assert.equal(value.result.result.value,'undefined undefined');}
    finally{clearTimeout(timer);ws.close();}
  };
}
check(...process.argv.slice(2)).catch(error=>{console.error(error.message);process.exitCode=1;});
