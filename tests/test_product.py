import csv,json,os,sqlite3,tempfile,unittest
from datetime import UTC,datetime,timedelta
from unittest.mock import patch
from dragonhydra_football_live import providers,models,agents
from dragonhydra_football_live.common import *
from dragonhydra_football_live.store import record,read_fixtures
from dragonhydra_football_live.service import save_settings
from dragonhydra_football_live.score_models import fit_scores,outcomes,simulate

class Product(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        env=patch.dict(os.environ,DHFL_HOME=self.tmp.name);env.start();self.addCleanup(env.stop)
    def ingest(self,db,p="one",n=1,**change):
        x=providers.row("10","Alpha","Beta","2026-12-02T18:00Z","cup","Cup","Country","2026")
        x.update(change);dt=f"2026-12-02T15:{n:02d}:00Z";cap=p+str(n)
        db.execute("insert into captures values(?,?,?,?,?,?,?)",(cap,p,"https://example.org/",str(n),dt,dt,"test"))
        return record(db,p,x,cap,dt,dt)
    def test_other_sports_and_malformed_html(self):
        self.assertEqual(list(providers.espn({"events":[{"uid":"s:40~l:46~e:1"}]})),[])
        with self.assertRaises(ValueError):providers.fixtures_link('<a href="bad.csv">changed</a>')
        with self.assertRaises(ValueError):list(providers.parse("uk",b"x,y\n1,2"))
        with database() as db:
            with self.assertRaisesRegex(ValueError,"SPORT_EXCLUDED"):self.ingest(db,sport="basketball")
    def test_reconcile_and_revision_sources(self):
        with database() as db:
            f=self.ingest(db);self.assertEqual(self.ingest(db,"two",status="LIVE",score=[0,1]),f)
            self.ingest(db,n=2,status="FINAL",score=[1,1])
            result=read_fixtures(db,fid=f)[0];self.assertIn("score",result["conflicts"]);self.assertEqual(2,len(result["evidence"]))
            self.assertEqual(3,db.execute("select count(*) from revisions").fetchone()[0])
    def test_ambiguous_and_invalid_scores(self):
        with database() as db:
            with self.assertRaisesRegex(ValueError,"AMBIGUOUS_TEAM"):self.ingest(db,away="Alpha")
            with self.assertRaisesRegex(ValueError,"INVALID_SCORE"):self.ingest(db,"other",score=[-1,0])
    def test_bin_timezones(self):
        lo,hi=day_bounds("today","Europe/Vienna",datetime(2026,3,29,10,tzinfo=UTC))
        self.assertEqual((datetime.fromisoformat(hi)-datetime.fromisoformat(lo)).total_seconds(),23*3600)
        self.assertEqual(day_bounds("month","UTC",datetime(2026,12,2,tzinfo=UTC))[1][:10],"2027-01-01")
        self.assertEqual(freshness("2000-01-01T00:00:00Z","LIVE"),"STALE")
    def test_odds_models(self):
        q=models.market([2,3,4]);self.assertAlmostEqual(sum(q["normalized"]),1);self.assertAlmostEqual(q["overround"],1/12)
        with self.assertRaises(ValueError):models.calculate_fair_odds([1,0,0])
        self.assertEqual(models.calculate_probabilities({"competition_id":"missing","event_at":"2030-01-01"})["state"],"NOT_AVAILABLE")
        self.assertEqual(models.calculate_fair_odds([.5,.3,.2]),[2,1/.3,5])
        games=[("2020-01-01",h,a,x,y,None) for _ in range(15) for h,a,x,y in [("A","B",2,0),("B","A",0,1),("A","B",1,1),("B","A",0,0)]]
        out,_=outcomes(fit_scores(games),"A","B");self.assertIn("dixon_coles",out)
        for v in out.values():self.assertAlmostEqual(sum(v),1);self.assertGreater(min(v),0)
        self.assertAlmostEqual(sum(simulate(out["poisson_glm"],100)["frequencies"]),1)
    def test_quote_snapshots(self):
        with database() as db:
            f=self.ingest(db,markets=[["A",[2,3,4]]]);self.ingest(db,n=2,markets=[["A",[2.1,3,4]]])
            self.assertEqual(db.execute("select count(*) from markets").fetchone()[0],2)
            self.assertEqual(read_fixtures(db,fid=f)[0]["market"][0]["prices"][0],2.1)
    def test_agent_dedupe_and_block(self):
        calls=[]
        def work(*_):calls.append(1);return {"ok":True}
        a=agents.task("TEST","f",{"x":1},work);b=agents.task("TEST","f",{"x":1},work)
        self.assertEqual(a,b);self.assertEqual(len(calls),1)
        def block(*_):raise RuntimeError("QWEN NOT RUNNING")
        self.assertEqual(agents.task("TEST","f",{"x":2},block)["state"],"BLOCKED")
    def test_acquisition_failure_redaction(self):
        from dragonhydra_football_live.acquire import refresh,safe_url
        from urllib.error import HTTPError
        self.assertNotIn("testsecret",safe_url("https://example.org/?APIkey=testsecret&league=3"))
        with patch.object(providers,"fetch",side_effect=HTTPError("url",403,"blocked",{},None)):
            out=refresh("espn");self.assertEqual(out["providers"][0]["error"],"ACCESS_BLOCKED")
        with self.assertRaises(ValueError):save_settings({"qwen_endpoint":"http://example.org/v1"})
    def test_unavailable_ai(self):
        with patch("dragonhydra_football_live.agents.req",side_effect=OSError()),patch("shutil.which",return_value=None):
            s=agents.health(DEFAULTS);self.assertFalse(s["codex"]);self.assertEqual(s["status"],"QWEN NOT RUNNING")
if __name__=="__main__":unittest.main()

