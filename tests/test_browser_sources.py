import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from dragonhydra_football_live import browser_sources as b
from dragonhydra_football_live.cognitive import browser_health, resource


class BrowserSources(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        env=patch.dict(os.environ,DHFL_HOME=self.temp.name)
        env.start();self.addCleanup(env.stop)

    def test_slots_and_semantic_changes(self):
        slots=b.workspace({})["sources"]
        self.assertEqual([s["source_id"] for s in slots],[f"WEB{i:02}" for i in range(1,11)]+["CUSTOM11"])
        request=dict(action="observe",source_id="WEB01",generation=0,state="READY",observation={"home":"Arad","away":"Köln","score":"1–0"},last_url=slots[0]["url"])
        first=b.workspace(request)
        updated=b.workspace(dict(request,observation={**request["observation"],"score":"2–0"}))
        self.assertNotEqual(first["content_hash"],updated["content_hash"])
        self.assertEqual(updated["delta"],{"score":"2–0"})
        self.assertEqual(b.fixture_sources({"home":"Arad","away":"Köln"})[0]["observation"]["score"],"2–0")
        config=b.workspace(dict(action="configure",source_id="WEB01",config={"url":"https://example.org/football","name":"Moved"}))
        self.assertEqual(config["generation"],1)
        with self.assertRaises(ValueError):b.workspace(request)

    def test_failure_is_local_and_old_evidence_survives(self):
        for s in b.workspace({})["sources"][:10]:
            b.workspace(dict(action="observe",source_id=s["source_id"],state="BLOCKED",generation=0))
        self.assertTrue(all(s["state"]=="BLOCKED" for s in b.workspace({})["sources"][:10]))
        self.assertEqual(resource("fixtures",{"fixtures":[{"id":"x"}]})["data"],[{"id":"x"}])

    def test_custom_auth_timeout_and_cooldown(self):
        config=dict(name="API",url="https://data.example.org/",mode="API",auth="BEARER",enabled=True,mapping={"home":"0.home.name"})
        req=dict(source_id="CUSTOM11",action="refresh")
        b.workspace(dict(source_id="CUSTOM11",action="configure",config=config))
        with patch.dict(os.environ,DHFL_CUSTOM11_HOST="",DHFL_CUSTOM11_SECRET="fixture-secret"):
            result=b.workspace(req)
            self.assertEqual(result["state"],"AUTH_REQUIRED")
            self.assertNotIn("fixture-secret",json.dumps(result))
        with patch.object(b,"fetch_json",side_effect=TimeoutError) as fetch:
            b.workspace(req);fetch.assert_not_called()
            config["name"]="Second";b.workspace(dict(source_id="CUSTOM11",action="configure",config=config))
            self.assertEqual(b.workspace(req)["state"],"UNAVAILABLE")

    def test_invalid_address_and_secret_headers(self):
        for url in ("file:///data","https://name:secret@example.com","http://localhost/","https://example.com/?token=abc"):
            with self.assertRaises(ValueError):b.url_parts(url)
        with self.assertRaises(ValueError):b.validate_config("CUSTOM11",{"url":"https://example.com","headers":{"Authorization":"secret"}})
        self.assertEqual(browser_health()["renderer_health"],"UNKNOWN")
        data=dict(browser_version="120.0",electron_version="45.6.0",source_tabs=2,renderer_health="READY",api_state="READY",qwen_state="OFFLINE",codex_state="UNKNOWN")
        browser_health(data);self.assertEqual(browser_health()["source_tabs"],2)
        with self.assertRaises(ValueError):browser_health(dict(data,source_tabs=12))

    def test_json_mapping_http_status_and_address_policy(self):
        from unittest.mock import MagicMock
        slot=dict(b.defaults()["CUSTOM11"],url="https://scores.example.org/",mapping={"home":"0.team.name"})
        with patch.object(b.socket,"getaddrinfo",return_value=[(0,0,0,"",("127.0.0.1",443))]):
            self.assertEqual(b.fetch_json(slot)["state"],"BLOCKED")
        conn=MagicMock();response=conn.getresponse.return_value
        with patch.object(b.socket,"getaddrinfo",return_value=[(0,0,0,"",("8.8.8.8",443))]), patch.object(b.socket,"create_connection"), patch.object(b.http.client,"HTTPSConnection",return_value=conn):
            for code,expected in [(401,"AUTH_REQUIRED"),(403,"BLOCKED"),(429,"BLOCKED"),(503,"UNAVAILABLE")]:
                response.status=code
                self.assertEqual(b.fetch_json(slot)["state"],expected)
            response.status=200
            response.read1.side_effect=[json.dumps([{"team":{"name":"Köln"}}]).encode(),b""]
            self.assertEqual(b.fetch_json(slot)["observation"],{"home":"Köln"})
