'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {isolated,publicURL,publicAddress}=require('../desktop/public-web.cjs');
const {Review}=require('../desktop/codex.cjs');
test('public web contexts and network boundary',()=>{
  assert.equal(isolated.nodeIntegration,false);assert.ok(isolated.sandbox&&isolated.contextIsolation&&isolated.webSecurity);
  for(const ip of ['127.0.0.1','10.0.0.2','172.20.1.1','169.254.1.1','::1'])assert.equal(publicAddress(ip),false);
  assert.ok(publicAddress('1.1.1.1'));
  for(const url of ['file:///x','http://localhost','https://127.0.0.1','https://user:pass@site.org'])assert.throws(()=>publicURL(url));
});
test('review stream publishes final text and bounded activity, suppresses reasoning, refuses approval',()=>{
  const events=[],sent=[];const r=new Review('.',x=>events.push(x));r.send=v=>sent.push(v);
  r.panel.thread='t';r.panel.state='RUNNING';
  r.receive({method:'item/reasoning/textDelta',params:{threadId:'t',delta:'private'}});
  r.receive({method:'item/agentMessage/delta',params:{threadId:'t',delta:'Evidence A'}});
  r.receive({id:7,method:'item/commandExecution/requestApproval',params:{threadId:'t'}});
  r.receive({method:'turn/completed',params:{threadId:'t',turn:{status:'completed'}}});
  assert.equal(r.panel.result,'Evidence A');assert.equal(r.panel.state,'COMPLETE');assert.equal(r.panel.approval,'DENIED');
  assert.equal(sent[0].id,7);assert.ok(sent[0].error);assert.doesNotMatch(JSON.stringify(r.panel),/private/);
});

test('offline CLI and bounded interruption',async()=>{
  const previous={...process.env};
  try{
    delete process.env.DHFL_CODEX_EXE;process.env.APPDATA='';process.env.PATH='';
    const r=new Review('.',()=>{});
    await r.connect();assert.equal(r.panel.connection,'UNAVAILABLE');
    r.panel.thread='fixture-thread';r.turn='fixture-turn';r.child={};
    let call;r.call=async(method,params)=>{call={method,params};};
    await r.interrupt();assert.deepEqual(call,{method:'turn/interrupt',params:{threadId:'fixture-thread',turnId:'fixture-turn'}});
  }finally{for(const key of ['DHFL_CODEX_EXE','APPDATA','PATH']){if(previous[key]===undefined)delete process.env[key];else process.env[key]=previous[key];}}
});

test('review requires a tool-free profile and starts an ephemeral evidence-only turn',async()=>{
  const r=new Review('.',()=>{});
  r.connect=async()=>{r.panel.connection='READY';};
  const methods=[];
  r.call=async(method,params)=>{
    methods.push([method,params]);
    if(method==='mcpServerStatus/list')return {data:[]};
    if(method==='thread/start')return {thread:{id:'t'}};
    if(method==='turn/start')return {turn:{id:'1'}};
    throw Error('Unexpected protocol method');
  };
  try{
    await r.start({id:'fixture',evidence:[{provider:'example'}]});
    assert.deepEqual(methods.map(v=>v[0]),['mcpServerStatus/list','thread/start','turn/start']);
    assert.equal(methods[1][1].ephemeral,true);assert.equal(methods[1][1].approvalPolicy,'never');
    assert.deepEqual(methods[2][1].sandboxPolicy,{type:'readOnly',networkAccess:false});
    assert.equal(JSON.parse(methods[2][1].input[0].text).id,'fixture');
    r.receive({method:'turn/completed',params:{threadId:'t',turn:{status:'completed'}}});
    r.call=async method=>{assert.equal(method,'mcpServerStatus/list');return {data:[{name:'untrusted'}]};};
    await r.start({id:'fixture'});
    assert.equal(r.panel.state,'FAILED');
  }finally{r.stop();}
});
