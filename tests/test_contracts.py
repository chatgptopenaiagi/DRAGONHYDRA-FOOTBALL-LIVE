import json,os,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from dragonhydra_football_live import agents,providers
from dragonhydra_football_live.common import *
from dragonhydra_football_live.server import make_server
from dragonhydra_football_live.reviews import import_review,compare,movements
from dragonhydra_football_live.store import record,read_fixtures
from dragonhydra_football_live.service import save_settings
class Contracts(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        env=patch.dict(os.environ,DHFL_HOME=folder.name);env.start();self.addCleanup(env.stop)
    def fixture(self,db,day,pid):
        stamp=now()
        db.execute("INSERT OR IGNORE INTO captures VALUES(?,?,?,?,?,?,?)",("cap","espn","https://example.org/","0"*64,stamp,stamp,"test"))
        x=providers.row(pid,"Team "+pid,"Away "+pid,day,"cup","International cup",status="LIVE",score=[1,1])
        return record(db,"espn",x,"cap",stamp,stamp)
    def test_month_boundaries_and_live_score(self):
        with database() as db:
            lower,upper=day_bounds("month","UTC")
            f=self.fixture(db,lower,"in");self.fixture(db,upper,"out")
            self.assertEqual([r["id"] for r in read_fixtures(db,"month",zone="UTC")],[f])
            self.assertEqual(read_fixtures(db,fid=f)[0]["freshness"],"LIVE")
    def test_html_parser_and_betfred(self):
        self.assertEqual(providers.fixtures_link('<script>ignore()</script><a href="fixtures.csv">fixtures</a>'),"https://football-data.co.uk/fixtures.csv")
        data=b"Div,Date,Time,HomeTeam,AwayTeam,BFDH,BFDD,BFDA\nE0,02/12/2026,19:30,A,B,2,3,4"
        self.assertEqual(list(providers.parse("uk",data))[0]["markets"],[["Betfred",[2.,3.,4.]]])
    def test_codex_snapshot_binding_and_import(self):
        with database() as db:fid=self.fixture(db,now(),"handoff")
        save_settings({"codex":True})
        with patch.object(agents,"health",return_value={"codex":True}):
            result=agents.analyze(fid,"codex")
        self.assertEqual(result["state"],"READY")
        task=result["task"];req=json.loads((home()/"handoff"/(task+".json")).read_text())
        obj={"task":task,"snapshot":"wrong","model":"reviewer","text":"Evidence insufficient","stance":"INSUFFICIENT"}
        dest=home()/"answer.json";dest.write_text(json.dumps(obj))
        with self.assertRaises(ValueError):import_review(dest)
        obj["snapshot"]=req["payload"]["snapshot"];dest.write_text(json.dumps(obj));self.assertEqual(import_review(dest)["classification"],"INTERPRETATION")
        self.assertEqual(len(compare(fid)["analyses"]),1)
        with database() as db:self.assertEqual([r[0] for r in db.execute("SELECT state FROM task_events ORDER BY seq")],["CREATED","READY","RUNNING","READY","COMPLETE"])
    def test_server_rejects_external_actions(self):
        srv=make_server();worker=threading.Thread(target=srv.serve_forever,daemon=True);worker.start()
        try:
            base=f"http://127.0.0.1:{srv.server_port}"
            with urlopen(base+"/") as r:self.assertIn(b"Today",r.read())
            for h in ({"Host":"external.example"},{"Origin":"https://external.example","X-DHFL-Action":"1"},{}):
                with self.assertRaises(HTTPError) as err:urlopen(Request(base+"/api",data=b"{}",headers=h))
                self.assertEqual(err.exception.code,403)
        finally:srv.shutdown();srv.server_close();worker.join()
    def test_mixed_sportsdb_payload(self):
        payload={"events":[{"strSport":"Basketball","idEvent":"x"}]}
        self.assertEqual(list(providers.parse("sportsdb",json.dumps(payload).encode())),[])
    def test_slots_and_future_queries(self):
        self.assertGreaterEqual(len(providers.SLOTS),10)
        for p in providers.SLOTS:
            spec=next(providers.requests_for(p))
            self.assertTrue(spec[0].startswith("https://"));self.assertGreaterEqual(spec[2],180)

