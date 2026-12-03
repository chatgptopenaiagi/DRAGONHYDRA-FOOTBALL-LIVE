package org.dragonhydra.footballlive.runtimeqa;
import android.app.*;
import android.os.Bundle;
import android.content.*;
import android.webkit.WebView;
import java.lang.reflect.*;
import java.util.concurrent.*;
import org.json.*;

// Separate test APK on the dedicated emulator. Uses the same native and WebView entry points as the product.
public final class RuntimeAcceptance extends Instrumentation {
    Bundle options;
    public void onCreate(Bundle args){super.onCreate(args);options=args;start();}
    void require(boolean condition,String message){if(!condition)throw new IllegalStateException(message);}
    JSONObject request(Activity a,JSONObject req) throws Exception{
        Field f=a.getClass().getDeclaredField("queue");f.setAccessible(true);ExecutorService queue=(ExecutorService)f.get(a);
        Method method=a.getClass().getDeclaredMethod("perform",JSONObject.class);method.setAccessible(true);
        return queue.submit(()->(JSONObject)method.invoke(a,req)).get(50,TimeUnit.SECONDS);
    }
    JSONObject observe(Activity a,boolean offline)throws Exception{return request(a,new JSONObject().put("op","runtime").put("probe","verify").put("since",-1).put("offline",offline));}
    String browser(Activity a,String js)throws Exception{
        Field f=a.getClass().getDeclaredField("view");f.setAccessible(true);WebView web=(WebView)f.get(a);
        CountDownLatch done=new CountDownLatch(1);String[] value={""};
        runOnMainSync(()->web.evaluateJavascript(js,res->{value[0]=res;done.countDown();}));
        if(!done.await(12,TimeUnit.SECONDS))throw new Exception("WebView timeout");return value[0];
    }
    public void onStart(){
        Bundle result=new Bundle();Activity activity=null;
        SharedPreferences prefs=getTargetContext().getSharedPreferences("football",0);
        String peer=prefs.getString("desktop",""),key=prefs.getString("token",""),pin=prefs.getString("pin","");
        try{
            prefs.edit().remove("desktop").remove("token").remove("pin").commit();
            Intent i=new Intent();i.setClassName(getTargetContext(),"org.dragonhydra.footballlive.MatchCentre");i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            activity=startActivitySync(i);
            JSONObject init=observe(activity,false);require(init.getInt("schema_version")==1 && init.getString("platform").equals("android"),"Native contract");
            require(init.getJSONObject("components").getJSONObject("sqlite").getString("status").equals("READY"),"SQLite integrity");
            if("offline".equals(options.getString("scenario"))){
                require(init.getString("mode").equals("LOCAL_OFFLINE"),"Disconnected OS network");
                require(request(activity,new JSONObject()).getJSONArray("fixtures").length()>0,"Offline fixtures");result.putString("network","LOCAL_OFFLINE");
            }else{
                for(int n=0;n<30 && !init.getString("mode").equals("LOCAL_CACHE");n++){Thread.sleep(1000);init=observe(activity,false);}
                require(init.getString("mode").equals("LOCAL_CACHE"),"Local cache mode: "+init.getString("mode"));
                prefs.edit().putString("desktop",options.getString("peer")).putString("pin",options.getString("pin")).putString("token",options.getString("auth")).commit();
                JSONObject snap=request(activity,new JSONObject());
                require(snap.optString("connection_origin").equals("XAMPP") && snap.getJSONArray("fixtures").length()>0,"TLS XAMPP fixture read");
                JSONObject connected=observe(activity,false);
                require(connected.getString("mode").equals("DESKTOP_CONNECTED"),"Paired native mode");
                require("READY".equals(connected.getJSONObject("components").getJSONObject("mariadb").getString("status")),"Shared MariaDB");
                String reply="";
                for(int n=0;n<25;n++){reply=browser(activity,"typeof window.DHRuntime");if(reply.contains("object"))break;Thread.sleep(400);}
                require(reply.contains("object"),"JS controller loaded");
                browser(activity,"document.querySelector('[data-view=system]').click();void window.DHRuntime.check('verify')");
                for(int n=0;n<25;n++){reply=browser(activity,"document.querySelector('#living-runtime')?.innerText");if(reply.contains("DESKTOP_CONNECTED"))break;Thread.sleep(400);}
                require(reply.contains("DESKTOP_CONNECTED"),"System displays paired mode");
                prefs.edit().putString("desktop","https://127.0.0.1:1").commit();request(activity,new JSONObject());
                require(observe(activity,false).getString("mode").equals("REMOTE_CONFIGURED"),"Unreachable peer");
                require(observe(activity,true).getString("mode").equals("LOCAL_OFFLINE"),"Explicit offline");
                result.putString("network","LOCAL_CACHE DESKTOP_CONNECTED REMOTE_CONFIGURED LOCAL_OFFLINE");
            }
            String workspace="";
            for(int n=0;n<30;n++){workspace=browser(activity,"typeof window.DHWorkspace");if(workspace.contains("object"))break;Thread.sleep(300);}
            require(workspace.contains("object"),"Shared workspace JS loaded");
            browser(activity,"document.querySelector('[data-view=browser]').click()");
            for(int n=0;n<40;n++){workspace=browser(activity,"document.querySelectorAll('#page button[aria-pressed]').length");if(workspace.equals("11"))break;Thread.sleep(300);}
            require(workspace.equals("11"),"All eleven source slots");
            browser(activity,"document.querySelector('[data-view=workspace]').click()");
            for(int n=0;n<40;n++){workspace=browser(activity,"document.querySelector('#page').innerText");if(workspace.contains("Forecast and interpretation"))break;Thread.sleep(300);}
            require(workspace.contains("Forecast and interpretation"),"Fixture AI workspace");
            result.putString("runtime","PASS");finish(Activity.RESULT_OK,result);
        }catch(Throwable e){result.putString("runtime","FAIL "+e.getClass().getSimpleName()+" "+e.getMessage());finish(Activity.RESULT_CANCELED,result);}
        finally{prefs.edit().putString("desktop",peer).putString("pin",pin).putString("token",key).commit();if(activity!=null){Activity a=activity;runOnMainSync(a::finish);}}
    }
}
