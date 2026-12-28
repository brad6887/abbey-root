import json
from pathlib import Path
import tempfile
import unittest

from scripts.health_snapshot import example, normalize, publish


class Snapshot(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(normalize(100, [])["systems"], {})
        for key, value in (("host", "raw"), ("units", True), ("units", -1),
                           ("copy", "recent"), ("sync", "failed"), ("address", "ok")):
            with self.assertRaises(ValueError):
                normalize(100, [dict(system="vault",check=key, at=99, value=value)])
        item = dict(system="vault",check="copy", at=80, value="unverified")
        for items in ([dict(item, system="private")], [item,item], [dict(item, log="private")], [dict(item, at=101)]):
            with self.assertRaises(ValueError):
                normalize(100, items)
        self.assertEqual(normalize(100,[item])["systems"]["vault"]["copy"]["at"],80)

    def test_private_replacement(self):
        with tempfile.TemporaryDirectory() as root:
            d = Path(root)/"preview"
            p = d/"preview.json"
            for case in ("healthy","degraded","failed","backup","incomplete","stale","recovered","empty","multiple","missing"):
                result = example(1800000000000,case)
                publish(d,result)
                self.assertEqual(p.stat().st_mode & 0o777,0o600)
                self.assertEqual(json.loads(p.read_bytes()),result)
                self.assertEqual(result["source"],"simulation")
            d.chmod(0o755)
            with self.assertRaises(ValueError):
                publish(d,result)
