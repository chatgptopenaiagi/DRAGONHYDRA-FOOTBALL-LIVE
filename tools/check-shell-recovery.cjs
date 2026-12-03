'use strict';
const assert=require('node:assert/strict');
const path=require('node:path');
async function verify() {
  const [engine,profile,driver]=process.argv.slice(2);
  const {_electron}=require(driver);
  const application=await _electron.launch({executablePath:engine,args:['--user-data-dir='+profile],cwd:path.dirname(engine),timeout:45000});
  try {
    const page=await application.firstWindow();
    await page.waitForSelector('.match',{timeout:90000});
    await page.evaluate(async()=>{await DHDesktop.openSource('WEB01');await DHDesktop.openSource('WEB03');});
    const check=await application.evaluate(async({BrowserWindow})=>{
      const views=BrowserWindow.getAllWindows().map(w=>w.webContents);
      const primary=views.find(w=>/^http:\/\/(localhost|127\.0\.0\.1)[:/]/.test(w.getURL()));
      const sites=views.filter(w=>w!==primary);
      if(sites.length!==2)throw Error('Expected two source windows');
      if(sites.some(site=>site.session===primary.session)||sites[0].session===sites[1].session)throw Error('Session isolation');
      const origin='https://dhfl-isolation.invalid/';
      await sites[0].session.cookies.set({url:origin,name:'qa_marker',value:'isolated',secure:true});
      const query={url:origin,name:'qa_marker'};
      return [(await sites[0].session.cookies.get(query)).length,(await sites[1].session.cookies.get(query)).length,(await primary.session.cookies.get(query)).length];
    });
    assert.deepEqual(check,[1,0,0]);
    const capture=await page.evaluate(async()=>{
      for(let i=0;i<55;i++){
        const list=await (await fetch('api/v1/sources')).json();
        const source=list.sources.find(s=>s.source_id==='WEB03');
        if(source.observation?.title && source.state==='READY')return {source:source.source_id,title:source.observation.title,sha256:source.content_hash};
        await new Promise(r=>setTimeout(r,1000));
      }
      throw Error('OpenLigaDB public page did not produce a current structured observation');
    });
    await application.evaluate(({BrowserWindow})=>{
      const w=BrowserWindow.getAllWindows().find(w=>/^http:\/\/(localhost|127\.0\.0\.1)[:/]/.test(w.webContents.getURL()));
      return new Promise(resolve=>{
        w.webContents.once('did-finish-load',()=>resolve(true));
        w.webContents.forcefullyCrashRenderer();
      });
    });
    const visible=await application.evaluate(async({BrowserWindow})=>{
      const wc=BrowserWindow.getAllWindows().find(w=>/^http:\/\/(localhost|127\.0\.0\.1)[:/]/.test(w.webContents.getURL())).webContents;
      for(let i=0;i<50;i++){
        const n=await wc.executeJavaScript("document.querySelectorAll('.match').length");
        if(n)return n;
        await new Promise(r=>setTimeout(r,250));
      }
      return 0;
    });
    assert(visible>0);
    console.log(JSON.stringify({capture,isolated_sessions:true,renderer_recovered:true,post_recovery_fixtures:visible}));
  }finally{await application.close();}
}
verify().catch(err=>{console.error(err.message);process.exitCode=1;});
