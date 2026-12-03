import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from dragonhydra_football_live import providers
from dragonhydra_football_live.acquire import refresh
from dragonhydra_football_live.common import database
from dragonhydra_football_live.service import snapshot


class RefreshAccounting(unittest.TestCase):
    def test_fetch_cache_error_and_material_changes_have_separate_clocks(self):
        with tempfile.TemporaryDirectory() as state, patch.dict(os.environ, DHFL_HOME=state):
            day=datetime.now(timezone.utc).strftime("%d/%m/%Y")
            csv=f"Div,Date,Time,HomeTeam,AwayTeam,BFDH,BFDD,BFDA\nE0,{day},15:00,Club Alpha,Club Beta,2,3,4\n".encode()
            old=(datetime.now(timezone.utc)-timedelta(days=2)).strftime("%a, %d %b %Y %H:%M:%S GMT")
            def download(body):
                return patch.object(providers,"fetch",side_effect=[(b'<a href="fixtures.csv">Fixtures</a>',{}),(body,{"Last-Modified":old})])
            with download(csv):
                first=refresh("uk")
            self.assertEqual((2,1,1,1),(first["http_requests"],first["successful_acquisitions"],first["fixtures_updated"],first["market_snapshots_updated"]))
            a=snapshot()
            self.assertEqual(a["last_successful_acquisition"],first["last_successful_acquisition"])
            self.assertIsNotNone(a["last_market_update"])
            match=next(f for f in a["fixtures"] if f["home"]=="Club Alpha")
            self.assertEqual(match["market"][0]["freshness"],"STALE")
            self.assertEqual(match["freshness"],"STALE")
            with patch.object(providers,"fetch",side_effect=AssertionError("Cache hit performed network IO")):
                cached=refresh("uk")
            self.assertEqual((0,0,0,0),(cached["http_requests"],cached["successful_acquisitions"],cached["fixtures_updated"],cached["market_snapshots_updated"]))
            self.assertEqual(first["last_successful_acquisition"],cached["last_successful_acquisition"])
            with database() as db:db.execute("DELETE FROM cache")
            with download(csv):again=refresh("uk")
            self.assertEqual((2,1,0,0),(again["http_requests"],again["successful_acquisitions"],again["fixtures_updated"],again["market_snapshots_updated"]))
            self.assertGreater(again["last_successful_acquisition"],first["last_successful_acquisition"])
            with database() as db:db.execute("DELETE FROM cache")
            with download(csv.replace(b",2,3,4",b",2.1,3,4")):changed=refresh("uk")
            self.assertEqual((0,1),(changed["fixtures_updated"],changed["market_snapshots_updated"]))
            with database() as db:db.execute("DELETE FROM cache")
            with patch.object(providers,"fetch",side_effect=OSError("offline")):failed=refresh("uk")
            self.assertEqual(failed["providers"][0]["state"],"UNAVAILABLE")
            self.assertEqual(failed["http_requests"],1)
            self.assertEqual(failed["last_successful_acquisition"],changed["last_successful_acquisition"])
            self.assertEqual(a["last_fixture_update"],snapshot()["last_fixture_update"])

