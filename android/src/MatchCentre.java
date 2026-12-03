package org.dragonhydra.footballlive;
import android.app.*;
import android.os.Bundle;
import android.webkit.*;
import android.widget.*;
import android.view.*;
import android.content.*;
import android.net.Uri;
import java.io.*;
import java.net.*;
import java.util.*;
import java.util.concurrent.*;
import java.time.*;
import org.json.*;

public final class MatchCentre extends Activity {
    WebView view;
    RuntimeStorage store;
    boolean pairedReachable=false;
    boolean forcedOffline=false;
    long pairedAt,probedAt;
    JSONObject peerHealth=new JSONObject();
    JSONObject runtime(long since,boolean deep) throws Exception{
        String network=RuntimeNetwork.state(this);
        String desktop=prefs().getString("desktop","");
        long tick=android.os.SystemClock.elapsedRealtime();
        if(!desktop.isEmpty()&&!forcedOffline&&!network.equals("OFFLINE")&&(deep||probedAt==0||tick-probedAt>30000)){
            probedAt=tick;
            try{JSONObject health=new JSONObject(network(desktop+"/health",null,prefs().getString("token","")));
                pairedReachable="1".equals(health.optString("schema_version"));if(pairedReachable){pairedAt=tick;peerHealth=health;}
            }catch(Exception err){pairedReachable=false;}
        }
        String peer=desktop.isEmpty()?"NONE":pairedReachable && android.os.SystemClock.elapsedRealtime()-pairedAt<120000?"CONNECTED":"CONFIGURED";
        JSONObject receipt=new JSONObject(mobile.Mobile.observe(network,store.health(deep),peer,peerHealth.toString(),state==null?"":state.optString("last_refresh"),forcedOffline,since));
        long revision=receipt.optLong("revision");
        if(revision!=prefs().getLong("runtime_revision",-1))prefs().edit().putLong("runtime_revision",revision).putString("runtime_snapshot",mobile.Mobile.getRuntimeState()).apply();
        return receipt;
    }
    final ExecutorService queue=Executors.newSingleThreadExecutor();
    JSONObject state;
    static final String HOST="matchcentre.invalid";
    String asset(String name) throws Exception {try(InputStream s=getAssets().open(name)){return text(s,16000000);}}
    static String text(InputStream s,int max) throws IOException{
        ByteArrayOutputStream b=new ByteArrayOutputStream();byte[] chunk=new byte[8192];int n;
        while((n=s.read(chunk))!=-1){if(b.size()+n>max)throw new IOException("Size limit");b.write(chunk,0,n);}return b.toString("UTF-8");
    }
    @Override public void onCreate(Bundle saved){
        super.onCreate(saved);store=new RuntimeStorage(this);setTitle("Football Live");view=new WebView(this);
        android.content.pm.PackageInfo web=WebView.getCurrentWebViewPackage();if(web!=null)mobile.Mobile.setBrowserVersion(web.versionName);
        FrameLayout frame=new FrameLayout(this);frame.setBackgroundColor(0xff113e36);frame.addView(view);setContentView(frame);
        frame.setOnApplyWindowInsetsListener((v,insets)->{v.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom());return insets.consumeSystemWindowInsets();});frame.requestApplyInsets();
        WebSettings w=view.getSettings();w.setJavaScriptEnabled(true);w.setAllowFileAccess(false);w.setAllowContentAccess(false);w.setDomStorageEnabled(false);w.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        view.addJavascriptInterface(new Bridge(),"Mobile");
        view.setWebViewClient(new WebViewClient(){
            public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest q){return !HOST.equals(q.getUrl().getHost());}
            public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest q){
                String path=q.getUrl().getPath();String file=path==null?"":path.replaceFirst("^/","");
                if(HOST.equals(q.getUrl().getHost())&&Arrays.asList("index.html","app.js","workspace.js","runtime.js","style.css","favicon.ico").contains(file)){
                    try{return new WebResourceResponse(file.endsWith(".js")?"application/javascript":file.endsWith(".css")?"text/css":file.endsWith(".ico")?"image/x-icon":"text/html","utf-8",getAssets().open(file));}catch(IOException ignored){}
                }
                return new WebResourceResponse("text/plain","utf-8",new ByteArrayInputStream(new byte[0]));
            }
        });
        queue.execute(()->{try{mobile.Mobile.restore(prefs().getString("runtime_snapshot",""));loadState();runtime(-1,false);}catch(Exception ignored){}
            runOnUiThread(()->{if(!isDestroyed())view.loadUrl("https://"+HOST+"/index.html");});});
    }
    public boolean onCreateOptionsMenu(Menu menu){menu.add("Desktop connection");return true;}
    public boolean onOptionsItemSelected(MenuItem item){
        LinearLayout box=new LinearLayout(this);box.setOrientation(1);EditText host=new EditText(this),token=new EditText(this),pin=new EditText(this);
        host.setHint("Desktop HTTPS URL");host.setText(prefs().getString("desktop",""));token.setHint("Pairing token");token.setInputType(129);box.addView(host);box.addView(token);pin.setHint("Private certificate SHA-256 (optional)");pin.setText(prefs().getString("pin",""));box.addView(pin);
        new AlertDialog.Builder(this).setTitle("Desktop connection").setView(box).setNegativeButton("Cancel",null).setPositiveButton("Save",(dlg,which)->{
            String val=host.getText().toString().trim();
            Uri uri=Uri.parse(val);
            if(!val.isEmpty()&&(!"https".equals(uri.getScheme())||uri.getHost()==null||uri.getUserInfo()!=null||uri.getQuery()!=null||uri.getFragment()!=null)){Toast.makeText(this,"HTTPS URL required",0).show();return;}
            String hash=pin.getText().toString().trim().replace(":","").toLowerCase(Locale.ROOT);
            if(!hash.isEmpty()&&!hash.matches("[0-9a-f]{64}")){Toast.makeText(this,"Invalid SHA-256 fingerprint",0).show();return;}
            pairedReachable=false;probedAt=0;SharedPreferences.Editor ed=prefs().edit().putString("desktop",val).putString("pin",hash);
            if(!val.equals(prefs().getString("desktop","")))ed.remove("token");
            if(!token.getText().toString().isEmpty()||val.isEmpty())ed.putString("token",token.getText().toString());ed.apply();view.reload();
        }).show();return true;
    }
    SharedPreferences prefs(){return getSharedPreferences("football",MODE_PRIVATE);}
    void loadState() throws Exception{
        if(state!=null)return;File cache=new File(getFilesDir(),"fixtures.json");
        try{state=store.read();}catch(Exception ignored){}
        if(state==null){try(FileInputStream s=new FileInputStream(cache)){state=new JSONObject(text(s,16000000));}catch(Exception e){state=new JSONObject(asset("seed.json"));}
            try{store.write(state);}catch(Exception ignored){}}

        markCached(state);
        JSONObject settings=state.optJSONObject("settings");
        if(settings==null){settings=new JSONObject();state.put("settings",settings);}
        settings.put("timezone",java.util.TimeZone.getDefault().getID());
        if(prefs().contains("settings")){JSONObject custom=new JSONObject(prefs().getString("settings","{}"));for(Iterator<String> k=custom.keys();k.hasNext();){String key=k.next();settings.put(key,custom.get(key));}}
        int interval=settings.optInt("refresh_interval",300);
        settings.put("refresh_interval",interval>=180 && interval<=86400?interval:300);
    }
    void markCached(JSONObject snapshot) throws Exception{
        JSONArray fixtures=snapshot.getJSONArray("fixtures");
        for(int i=0;i<fixtures.length();i++)fixtures.getJSONObject(i).put("cached",true).put("freshness","STALE");
        if(snapshot.optJSONObject("football")!=null)snapshot.getJSONObject("football").put("live",0);
        snapshot.put("status","DEGRADED");
    }
    String network(String url,String body,String token) throws Exception{
        HttpURLConnection c=(HttpURLConnection)new URL(url).openConnection();c.setInstanceFollowRedirects(false);c.setConnectTimeout(6000);c.setReadTimeout(body==null?12000:180000);
        String peer=prefs().getString("desktop",""),pin=prefs().getString("pin","");
        if(!peer.isEmpty()&&(url.equals(peer+"/api")||url.equals(peer+"/health")||url.equals(peer+"/sources"))&&!pin.isEmpty())RuntimeNetwork.pin((javax.net.ssl.HttpsURLConnection)c,pin);
        c.setRequestProperty("User-Agent","DragonHydraFootballLive-Android/0.1");if(!token.isEmpty())c.setRequestProperty("Authorization","Bearer "+token);
        if(body!=null){c.setDoOutput(true);c.setRequestProperty("Content-Type","application/json");try(OutputStream s=c.getOutputStream()){s.write(body.getBytes("UTF-8"));}}
        try{if(c.getResponseCode()!=200)throw new IOException("Source unavailable");try(InputStream s=c.getInputStream()){return text(s,16000000);}}finally{c.disconnect();}
    }
    void save() throws Exception{store.write(state);}
    JSONObject perform(JSONObject req) throws Exception{
        loadState();String op=req.optString("op",""),desktop=prefs().getString("desktop","");
        if(op.equals("browser-health")){
            android.content.pm.PackageInfo info=WebView.getCurrentWebViewPackage();
            return new JSONObject().put("browser_engine","Chromium WebView").put("browser_version",info==null?"UNKNOWN":info.versionName)
                 .put("electron_version","Desktop only").put("renderer_health","READY").put("source_tabs",0).put("api_state",pairedReachable?"READY":"OFFLINE").put("codex_state","Desktop only").put("qwen_state",pairedReachable?"Desktop":"OFFLINE");
        }
        if(op.equals("workspace")){
            String last=prefs().getString("source_snapshot","");
            if(!forcedOffline&&!desktop.isEmpty()&&"READY".equals(RuntimeNetwork.state(this))){
                try{String raw=network(desktop+"/sources",null,prefs().getString("token",""));JSONObject result=new JSONObject(raw);
                    if(result.getJSONArray("sources").length()==11 && raw.length()<96000){prefs().edit().putString("source_snapshot",raw).apply();return result;}}
                catch(Exception unavailable){}
            }
            JSONObject result=new JSONObject(last.isEmpty()?asset("browser-sources.json"):last);
            JSONArray rows=result.getJSONArray("sources");for(int i=0;i<rows.length();i++){JSONObject s=rows.getJSONObject(i);if(!s.isNull("last_success"))s.put("freshness","STALE").put("state","STALE");}
            return result;
        }
        if(op.equals("research")){
            String intent=req.optString("intent"),id=req.optString("fixture");JSONArray rows=state.getJSONArray("fixtures");
            for(int i=0;i<rows.length();i++){
                JSONObject f=rows.getJSONObject(i);if(!id.equals(f.optString("id")))continue;
                JSONObject out=new JSONObject().put("route","DETERMINISTIC").put("context",f);
                if(intent.equals("Analyze")||intent.equals("Research need")){
                    boolean deep=intent.equals("Research need");out.put("route",deep?"QWEN_DEEP":"QWEN_QUICK");
                    if(!desktop.isEmpty()&&!forcedOffline)out.put("analysis",perform(new JSONObject().put("op","ai").put("role",deep?"deep":"quick").put("fixture",id)));
                    else out.put("analysis",new JSONObject().put("reason","Desktop Qwen unavailable"));
                }return out;
            }throw new IOException("Unknown fixture");
        }
        if(op.equals("runtime")){forcedOffline=req.optBoolean("offline",false);return runtime(req.optLong("since",-1),req.optString("probe").equals("verify"));}
        if(op.equals("offline_snapshot") || forcedOffline && op.isEmpty()){
            JSONObject cached=new JSONObject(state.toString());markCached(cached);return cached;
        }
        if(forcedOffline && (op.equals("refresh")||op.equals("ai")))return new JSONObject().put("error","Offline mode");
        if(op.equals("settings")){JSONObject values=req.getJSONObject("values");prefs().edit().putString("settings",values.toString()).apply();state.put("settings",values);return new JSONObject().put("state","COMPLETE");}
        if(!desktop.isEmpty()&&(op.isEmpty()||op.equals("ai")||op.equals("refresh"))){
            try{
                if(op.equals("ai"))return new JSONObject(network(desktop+"/api",req.toString(),prefs().getString("token","")));
                JSONObject observed=new JSONObject(network(desktop+"/api",null,prefs().getString("token","")));
                if(!"1".equals(observed.optString("schema_version"))||observed.optJSONArray("fixtures")==null||observed.optJSONObject("settings")==null)throw new IOException("Invalid peer snapshot");
                state=observed;peerHealth=new JSONObject().put("backend",observed.opt("backend")).put("ai",observed.opt("ai"));pairedReachable=true;pairedAt=android.os.SystemClock.elapsedRealtime();save();return op.isEmpty()?state:new JSONObject().put("state","COMPLETE").put("desktop_snapshot_read",true).put("http_requests",0);
            }catch(Exception e){pairedReachable=false;markCached(state);if(op.equals("ai"))return new JSONObject().put("error","Desktop AI service unavailable");}
        }
        if(op.isEmpty())return state;
        if(op.equals("ai"))return new JSONObject().put("error","Configure a desktop connection for AI analysis");
        if(!op.equals("refresh"))throw new IOException("Unknown operation");
        String provider=req.optString("provider","espn");if(!provider.equals("espn"))return new JSONObject().put("error","Use desktop acquisition for this source");
        JSONArray disabled=state.getJSONObject("settings").optJSONArray("disabled");if(disabled!=null)for(int i=0;i<disabled.length();i++)if(disabled.getString(i).equals("espn"))return new JSONObject().put("error","ESPN disabled");
        JSONObject result=MobileFeed.update(this,state,req.optString("fixture",""));
        if(result.optInt("successful_acquisitions")>0)state.remove("status");
        save();return result;
    }
    public final class Bridge{
        @JavascriptInterface public void configure(){runOnUiThread(()->onOptionsItemSelected(null));}
        @JavascriptInterface public void request(String id,String json){if(!id.matches("r[a-z0-9]{1,22}")||json.length()>8192)return;
            queue.execute(()->{JSONObject res;try{res=perform(new JSONObject(json));}catch(Exception e){res=new JSONObject();try{res.put("error","Football source temporarily unavailable");}catch(Exception ignored){}}
                final String output=res.toString();runOnUiThread(()->{if(!isFinishing()&&!isDestroyed())view.evaluateJavascript("window["+JSONObject.quote(id)+"]("+output+")",null);});});
        }
    }
    @Override protected void onDestroy(){queue.shutdownNow();store.close();view.removeJavascriptInterface("Mobile");view.destroy();super.onDestroy();}
}

