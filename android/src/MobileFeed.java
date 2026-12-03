package org.dragonhydra.footballlive;
import org.json.*;
import java.security.MessageDigest;
import java.time.*;
import java.util.*;
import java.nio.charset.StandardCharsets;

final class MobileFeed {
    static String digest(String s) throws Exception{StringBuilder b=new StringBuilder();for(byte x:MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8)))b.append(String.format(Locale.ROOT,"%02x",x));return b.toString();}
    static JSONObject update(MatchCentre app,JSONObject state,String target) throws Exception{
        JSONArray old=state.getJSONArray("fixtures");Map<String,JSONObject> rows=new LinkedHashMap<>(),external=new HashMap<>();
        LocalDate today=LocalDate.now(ZoneOffset.UTC),requested=null;
        for(int i=0;i<old.length();i++){JSONObject f=old.getJSONObject(i);if(f.getString("event_at").substring(0,10).compareTo(today.minusDays(35).toString())<0)continue;rows.put(f.getString("id"),f);
            JSONArray ev=f.getJSONArray("evidence");for(int j=0;j<ev.length();j++){JSONObject e=ev.getJSONObject(j);if(e.optString("provider").equals("espn"))external.put(e.optString("pid"),f);}
            if(f.getString("id").equals(target))requested=LocalDate.parse(f.getString("event_at").substring(0,10));}
        JSONObject catalog=new JSONObject(app.asset("leagues.json")).getJSONObject("leagues");
        JSONObject mappings=new JSONObject(app.asset("mobile-mapping.json")),models=new JSONObject(app.asset("models.json"));
        LocalDate start=requested==null?today:requested,end=requested==null?today.withDayOfMonth(today.lengthOfMonth()):requested;
        if(requested==null&&end.isBefore(today.plusDays(6)))end=today.plusDays(6);
        int accepted=0,queries=0,fetched=0,hits=0,changedMarkets=0;
        Set<String> changedFixtures=new HashSet<>();
        String stamp="",outcome="VERIFIED";
        for(LocalDate d=start;!d.isAfter(end);d=d.plusDays(1)){
            String key="pull_"+d.toString();long last=app.prefs().getLong(key,0);if(System.currentTimeMillis()-last<(d.equals(today)?180000:21600000)){hits++;continue;}
            if(queries>0)Thread.sleep(1050);String url="https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard?dates="+d.toString().replace("-","")+"&limit=180";
            queries++;
            JSONArray events;String hash;
            try{String raw=app.network(url,null,"");events=new JSONObject(raw).getJSONArray("events");hash=digest(raw);}
            catch(Exception err){outcome="UNAVAILABLE";break;}
            stamp=Instant.now().toString();fetched++;
            for(int j=0;j<events.length();j++){
                JSONObject e=events.getJSONObject(j);if(!e.optString("uid").startsWith("s:600~"))continue;
                JSONObject c=e.getJSONArray("competitions").getJSONObject(0),h=null,a=null;JSONArray teams=c.getJSONArray("competitors");
                for(int k=0;k<teams.length();k++){JSONObject t=teams.getJSONObject(k);if(t.optString("homeAway").equals("home"))h=t;else if(t.optString("homeAway").equals("away"))a=t;}
                if(h==null||a==null||h.getString("id").equals(a.getString("id")))continue;
                String pid=e.getString("id"),dt=OffsetDateTime.parse(c.getString("date")).toInstant().toString(),hn=h.getJSONObject("team").getString("displayName"),an=a.getJSONObject("team").getString("displayName");
                JSONObject f=external.get(pid);if(f!=null&&(!f.getString("home").equals(hn)||!f.getString("away").equals(an)))continue;
                String slug=e.getJSONObject("season").optString("slug").replaceFirst("^(?:\\d{4}[-/])+(?:\\d{2}-)?","");String div=mappings.getJSONObject("slugs").optString(slug);
                JSONArray league=mappings.getJSONObject("divisions").optJSONArray(div);String cid=league!=null?league.getString(0):"espn-"+e.getString("uid").split("~")[1].substring(2);
                JSONArray meta=catalog.optJSONArray(e.getString("uid").split("~")[1].substring(2));if(meta!=null){league=meta;cid=meta.getString(0);}
                if(f==null){f=new JSONObject().put("id","mobile-"+pid).put("home",hn).put("away",an).put("competition_id",cid).put("competition",league!=null?league.getString(1):slug.replace('-',' ')).put("country",league!=null?league.getString(2):"").put("conflicts",new JSONArray()).put("market",new JSONArray());rows.put(f.getString("id"),f);}
                JSONObject type=c.getJSONObject("status").getJSONObject("type");String st=type.optString("state"),status=st.equals("in")?"LIVE":st.equals("post")?"FINAL":"SCHEDULED";
                if(type.optString("name").matches(".*(POSTPONED|CANCELED|DELAYED|ABANDONED|SUSPENDED).*"))status=type.optString("description").toUpperCase(Locale.ROOT);
                Object score=JSONObject.NULL;if((status.equals("FINAL")||status.equals("LIVE"))&&h.optString("score").matches("\\d{1,2}")&&a.optString("score").matches("\\d{1,2}"))score=new JSONArray().put(h.getInt("score")).put(a.getInt("score"));
                if(!f.has("status") || !status.equals(f.optString("status")) || !dt.equals(f.optString("event_at"))
                        || !String.valueOf(score).equals(String.valueOf(f.opt("score")))){
                    changedFixtures.add(f.getString("id"));state.put("last_fixture_update",stamp);
                }
                JSONObject ev=new JSONObject().put("provider","espn").put("pid",pid).put("event_at",dt).put("retrieved_at",stamp).put("observed_at",stamp).put("available_at",stamp).put("normalized_at",stamp).put("hash",hash).put("url",url).put("parser","android/1").put("score",score).put("status",status);
                JSONArray refs=new JSONArray().put(ev),prior=f.optJSONArray("evidence");if(prior!=null)for(int z=0;z<prior.length();z++)if(!prior.getJSONObject(z).optString("provider").equals("espn"))refs.put(prior.get(z));
                f.put("score",score).put("status",status).put("observed_at",stamp).put("event_at",dt).put("freshness","FRESH").put("cached",false).put("evidence",refs);
                if(!f.has("model")){
                    JSONObject m=models.optJSONObject(cid);if(m!=null&&dt.substring(0,10).compareTo(m.getString("cutoff"))>0){
                        JSONArray p=m.getJSONObject("model").getJSONArray("frequency"),fair=new JSONArray();for(int k=0;k<3;k++)fair.put(1/p.getDouble(k));
                        f.put("model",new JSONObject().put("state","AVAILABLE").put("probabilities",p).put("fair",fair).put("engines",new JSONObject().put("frequency",p)).put("agreement","UNKNOWN").put("uncertainty",new JSONArray().put("Competition baseline only")));
                    }else f.put("model",new JSONObject().put("state","NOT_AVAILABLE").put("reason","Insufficient prior results"));
                }
                JSONArray odds=c.optJSONArray("odds");if(odds!=null&&odds.length()>0){try{JSONObject o=odds.getJSONObject(0),ml=o.getJSONObject("moneyline");JSONArray prices=new JSONArray(),norm=new JSONArray();double total=0;
                    for(String side:new String[]{"home","draw","away"}){int us=ml.getJSONObject(side).getJSONObject("close").getInt("odds");if(Math.abs(us)<100)throw new JSONException("price");double dec=1+(us>0?us/100.0:100.0/-us);prices.put(dec);total+=1/dec;}
                    for(int k=0;k<3;k++)norm.put(1/prices.getDouble(k)/total);
                    String bookmaker=o.getJSONObject("provider").getString("name");
                    JSONArray priorQuotes=f.getJSONArray("market");String quoteAt=stamp;boolean same=false;
                    for(int k=0;k<priorQuotes.length();k++){
                        JSONObject q=priorQuotes.getJSONObject(k);
                        if("espn".equals(q.optString("provider"))&&bookmaker.equals(q.optString("book"))
                            && prices.toString().equals(q.optString("prices"))){same=true;quoteAt=q.optString("observed_at",stamp);break;}
                    }
                    if(!same){changedMarkets++;state.put("last_market_update",stamp);}
                    JSONArray kept=new JSONArray().put(new JSONObject().put("book",bookmaker).put("provider","espn").put("prices",prices).put("normalized",norm).put("overround",total-1).put("observed_at",quoteAt));JSONArray previous=f.getJSONArray("market");for(int k=0;k<previous.length();k++)if(!previous.getJSONObject(k).optString("provider").equals("espn"))kept.put(previous.get(k));f.put("market",kept);
                }catch(JSONException ignored){}}
                accepted++;
            }
            state.put("fixtures",new JSONArray(rows.values())).put("last_refresh",stamp).put("last_successful_acquisition",stamp);app.save();app.prefs().edit().putLong(key,System.currentTimeMillis()).apply();
        }
        if(queries>0){
            JSONArray providers=state.getJSONArray("providers");
            for(int i=0;i<providers.length();i++){
                JSONObject p=providers.getJSONObject(i);if(!"espn".equals(p.optString("provider")))continue;
                p.put("state",outcome).put("fixtures",accepted);
                if(fetched>0)p.put("last_success",stamp);
            }
        }
        JSONObject provider=new JSONObject().put("provider","espn").put("requests",queries).put("acquired",fetched)
                .put("fixtures",accepted).put("cached",hits).put("state",outcome);
        return new JSONObject().put("state","COMPLETE").put("providers",new JSONArray().put(provider))
                .put("http_requests",queries).put("successful_acquisitions",fetched)
                .put("fixtures_updated",changedFixtures.size()).put("market_snapshots_updated",changedMarkets)
                .put("last_successful_acquisition",state.opt("last_successful_acquisition"));
    }
}

