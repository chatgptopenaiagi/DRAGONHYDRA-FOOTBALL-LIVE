'use strict';
// Run the installed protocol binary against a deterministic loopback response fixture.
// No model, account credentials, external requests or engineering jobs are used.
const fs=require('node:fs/promises'),path=require('node:path'),os=require('node:os'),http=require('node:http'),assert=require('node:assert/strict');
const {Review}=require(path.resolve(process.argv[2]));
async function check(){
  const room=await fs.mkdtemp(path.join(os.tmpdir(),'dhfl-review-qa-'));
  const result='Fixture observation received.';
  let requests=0;
  const server=http.createServer((req,res)=>{
    req.resume();
    if(req.method!=='POST'||!req.url.endsWith('/responses')){res.writeHead(404);res.end();return;}
    requests++;
    res.writeHead(200,{'Content-Type':'text/event-stream','Cache-Control':'no-cache'});
    const emit=(type,fields)=>res.write('event: '+type+'\ndata: '+JSON.stringify({type,...fields})+'\n\n');
    const item={type:'message',id:'msg_test',role:'assistant',status:'in_progress',content:[]};
    emit('response.created',{response:{id:'resp_test',object:'response',status:'in_progress',output:[]}});
    emit('response.output_item.added',{output_index:0,item});
    emit('response.content_part.added',{item_id:item.id,output_index:0,content_index:0,part:{type:'output_text',text:'',annotations:[]}});
    emit('response.output_text.delta',{item_id:item.id,output_index:0,content_index:0,delta:result});
    item.content=[{type:'output_text',text:result,annotations:[]}];item.status='completed';
    emit('response.output_text.done',{item_id:item.id,output_index:0,content_index:0,text:result});
    emit('response.output_item.done',{output_index:0,item});
    emit('response.completed',{response:{id:'resp_test',object:'response',status:'completed',output:[item],usage:{input_tokens:1,output_tokens:1,total_tokens:2}}});
    res.end();
  });
  await new Promise(r=>server.listen(0,'127.0.0.1',r));
  const events=[];const review=new Review(room,event=>events.push(event));
  try{
    delete process.env.OPENAI_API_KEY;delete process.env.CODEX_API_KEY;
    const profile=path.join(room,'codex-profile');await fs.mkdir(profile);
    const config=['model_provider="dhfl_test"','model="fixture-test"','[model_providers.dhfl_test]','name="DHFL protocol test"','base_url="http://127.0.0.1:'+server.address().port+'/v1"','wire_api="responses"','requires_openai_auth=false'].join('\n');
    await fs.writeFile(path.join(profile,'config.toml'),config);
    await review.connect();
    assert.equal(review.panel.connection,'READY');
    await review.start({id:'protocol-test',evidence:[{provider:'synthetic-test',status:'SCHEDULED'}]});
    for(let i=0;i<120 && review.panel.state==='RUNNING';i++)await new Promise(r=>setTimeout(r,250));
    assert.equal(review.panel.state,'COMPLETE',JSON.stringify({requests,state:review.panel.state,events:review.panel.events.map(e=>e.kind)}));
    assert.equal(review.panel.result,result);assert(requests>0);
    console.log(JSON.stringify({protocol:'local app-server stdio',model:'deterministic loopback transport fixture',result:review.panel.state,events:review.panel.events.map(e=>e.kind),model_requests:requests}));
  }finally{
    review.stop();server.closeAllConnections();await new Promise(r=>server.close(r));
    await new Promise(r=>setTimeout(r,500));
    assert.equal(path.dirname(await fs.realpath(room)),await fs.realpath(os.tmpdir()));
    assert(path.basename(room).startsWith('dhfl-review-qa-'));
    await fs.rm(room,{force:true,recursive:true,maxRetries:8,retryDelay:200});
  }
}
check().catch(e=>{console.error(e.message);process.exitCode=1;});
