import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from dragonhydra_football_live.common import database, settings
from dragonhydra_football_live.service import save_settings, snapshot


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        env = patch.dict(os.environ, DHFL_HOME=directory.name, DHFL_WEB_SETTINGS="{}")
        env.start()
        self.addCleanup(env.stop)

    def test_persisted_interval(self):
        with database() as db:
            for raw in ('null','0','-1','"bad"','"600"','90000','1.5','false','invalid'):
                with self.subTest(raw=raw):
                    db.execute("INSERT OR REPLACE INTO settings VALUES('refresh_interval',?)",(raw,))
                    self.assertEqual(settings(db)["refresh_interval"],300)
        save_settings({"refresh_interval":600})
        with database() as db:
            self.assertEqual(settings(db)["refresh_interval"],600)
            with patch.dict(os.environ,DHFL_WEB_SETTINGS='{"refresh_interval":720}'):
                self.assertEqual(settings(db)["refresh_interval"],720)
            self.assertEqual(settings(db)["refresh_interval"],600)

    def test_portable_contract(self):
        data=snapshot()
        self.assertEqual(data["schema_version"],"1")
        self.assertEqual(data["settings"]["refresh_interval"],300)
        self.assertEqual(data["backend"]["sqlite"],"READY")
        self.assertEqual(set(data["football"]),{"live","today","tomorrow","week","month"})
        self.assertTrue(all(f.get("cached") for f in data["fixtures"]))
