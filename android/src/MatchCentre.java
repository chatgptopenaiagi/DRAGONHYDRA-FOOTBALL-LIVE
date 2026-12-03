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
    final ExecutorService queue=Executors.newSingleThreadExecutor();
    JSONObject state;
    static final String HOST="matchcentre.invalid";
    String asset(String name) throws Exception {try(InputStream s=getAssets().open(name)){return text(s,16000000);}}
    static String text(InputStream s,int max) throws IOException{
        ByteArrayOutputStream b=new ByteArrayOutputStream();byte[] chunk=new byte[8192];int n;
        while((n=s.read(chunk))!=-1){if(b.size()+n>max)throw new IOException("Size limit");b.write(chunk,0,n);}return b.toString("UTF-8");
    }
    @Override public void onCreate(Bundle saved){
        super.onCreate(saved);setTitle("Football Live");view=new WebView(this);
        FrameLayout frame=new FrameLayout(this);frame.setBackgroundColor(0xff113e36);frame.addView(view);setContentView(frame);
        frame.setOnApplyWindowInsetsListener((v,insets)->{v.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom());return insets.consumeSystemWindowInsets();});frame.requestApplyInsets();
        WebSettings w=view.getSettings();w.setJavaScriptEnabled(true);w.setAllowFileAccess(false);w.setAllowContentAccess(false);w.setDomStorageEnabled(false);w.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        view.addJavascriptInterface(new Bridge(),"Mobile");
        view.setWebViewClient(new WebViewClient(){
            public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest q){return !HOST.equals(q.getUrl().getHost());}
            public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest q){
                String path=q.getUrl().getPath();String file=path==null?"":path.replaceFirst("^/","");
                if(HOST.equals(q.getUrl().getHost())&&Arrays.asList("index.html","app.js","style.css").contains(file)){
                    try{return new WebResourceResponse(file.endsWith(".js")?"application/javascript":file.endsWith(".css")?"text/css":"text/html","utf-8",getAssets().open(file));}catch(IOException ignored){}
                }
                return new WebResourceResponse("text/plain","utf-8",new ByteArrayInputStream(new byte[0]));
            }
        });view.loadUrl("https://"+HOST+"/index.html");
    }
    public boolean onCreateOptionsMenu(Menu menu){menu.add("Desktop connection");return true;}
    public boolean onOptionsItemSelected(MenuItem item){
        LinearLayout box=new LinearLayout(this);box.setOrientation(1);EditText host=new EditText(this),token=new EditText(this);
        host.setHint("Desktop HTTPS URL");host.setText(prefs().getString("desktop",""));token.setHint("Pairing token");token.setInputType(129);box.addView(host);box.addView(token);
        new AlertDialog.Builder(this).setTitle("Desktop connection").setView(box).setNegativeButton("Cancel",null).setPositiveButton("Save",(dlg,which)->{
            String val=host.getText().toString().trim();
            if(!val.isEmpty()&&(!val.startsWith("https://")||Uri.parse(val).getUserInfo()!=null)){Toast.makeText(this,"HTTPS URL required",0).show();return;}
            SharedPreferences.Editor ed=prefs().edit().putString("desktop",val);
            if(!token.getText().toString().isEmpty()||val.isEmpty())ed.putString("token",token.getText().toString());ed.apply();view.reload();
        }).show();return true;
    }
    SharedPreferences prefs(){return getSharedPreferences("football",MODE_PRIVATE);}
    void loadState() throws Exception{
        if(state!=null)return;File cache=new File(getFilesDir(),"fixtures.json");
        try(FileInputStream s=new FileInputStream(cache)){state=new JSONObject(text(s,16000000));}catch(Exception e){state=new JSONObject(asset("seed.json"));}
        JSONArray fixtures=state.getJSONArray("fixtures");
        for(int i=0;i<fixtures.length();i++){
            fixtures.getJSONObject(i).put("cached",true).put("freshness","STALE");
        }
        JSONObject settings=state.optJSONObject("settings");
        if(settings==null){settings=new JSONObject();state.put("settings",settings);}
        settings.put("timezone",java.util.TimeZone.getDefault().getID());
        if(prefs().contains("settings")){JSONObject custom=new JSONObject(prefs().getString("settings","{}"));for(Iterator<String> k=custom.keys();k.hasNext();){String key=k.next();settings.put(key,custom.get(key));}}
        int interval=settings.optInt("refresh_interval",300);
        settings.put("refresh_interval",interval>=180 && interval<=86400?interval:300);
    }
    String network(String url,String body,String token) throws Exception{
        HttpURLConnection c=(HttpURLConnection)new URL(url).openConnection();c.setInstanceFollowRedirects(false);c.setConnectTimeout(6000);c.setReadTimeout(body==null?12000:180000);
        c.setRequestProperty("User-Agent","DragonHydraFootballLive-Android/0.1");if(!token.isEmpty())c.setRequestProperty("Authorization","Bearer "+token);
        if(body!=null){c.setDoOutput(true);c.setRequestProperty("Content-Type","application/json");try(OutputStream s=c.getOutputStream()){s.write(body.getBytes("UTF-8"));}}
        try{if(c.getResponseCode()!=200)throw new IOException("Source unavailable");try(InputStream s=c.getInputStream()){return text(s,16000000);}}finally{c.disconnect();}
    }
    void save() throws Exception{File f=new File(getFilesDir(),"fixtures.tmp"),dest=new File(getFilesDir(),"fixtures.json");try(FileOutputStream s=new FileOutputStream(f)){s.write(state.toString().getBytes("UTF-8"));}java.nio.file.Files.move(f.toPath(),dest.toPath(),java.nio.file.StandardCopyOption.REPLACE_EXISTING);}
    JSONObject perform(JSONObject req) throws Exception{
        loadState();String op=req.optString("op",""),desktop=prefs().getString("desktop","");
        if(op.equals("settings")){JSONObject values=req.getJSONObject("values");prefs().edit().putString("settings",values.toString()).apply();state.put("settings",values);return new JSONObject().put("state","COMPLETE");}
        if(!desktop.isEmpty()&&(op.isEmpty()||op.equals("ai")||op.equals("refresh"))){
            try{
                if(op.equals("ai"))return new JSONObject(network(desktop+"/api",req.toString(),prefs().getString("token","")));
                state=new JSONObject(network(desktop+"/api",null,prefs().getString("token","")));save();return op.isEmpty()?state:new JSONObject().put("state","COMPLETE");
            }catch(Exception e){if(op.equals("ai"))return new JSONObject().put("error","Desktop AI service unavailable");}
        }
        if(op.isEmpty())return state;
        if(op.equals("ai"))return new JSONObject().put("error","Configure a desktop connection for AI analysis");
        if(!op.equals("refresh"))throw new IOException("Unknown operation");
        String provider=req.optString("provider","espn");if(!provider.equals("espn"))return new JSONObject().put("error","Use desktop acquisition for this source");
        JSONArray disabled=state.getJSONObject("settings").optJSONArray("disabled");if(disabled!=null)for(int i=0;i<disabled.length();i++)if(disabled.getString(i).equals("espn"))return new JSONObject().put("error","ESPN disabled");
        MobileFeed.update(this,state,req.optString("fixture",""));save();return new JSONObject().put("state","COMPLETE");
    }
    public final class Bridge{
        @JavascriptInterface public void configure(){runOnUiThread(()->onOptionsItemSelected(null));}
        @JavascriptInterface public void request(String id,String json){if(!id.matches("r[a-z0-9]{1,22}")||json.length()>8192)return;
            queue.execute(()->{JSONObject res;try{res=perform(new JSONObject(json));}catch(Exception e){res=new JSONObject();try{res.put("error","Football source temporarily unavailable");}catch(Exception ignored){}}
                final String output=res.toString();runOnUiThread(()->{if(!isFinishing()&&!isDestroyed())view.evaluateJavascript("window["+JSONObject.quote(id)+"]("+output+")",null);});});
        }
    }
    @Override protected void onDestroy(){queue.shutdownNow();view.removeJavascriptInterface("Mobile");view.destroy();super.onDestroy();}
}

