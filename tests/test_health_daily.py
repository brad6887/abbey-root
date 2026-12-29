"""Seven-system contract, exclusively fictional controller state."""
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from health_daily_preview import example, fictional
from scripts import health_daily as daily
from scripts.health_evidence import FRESH_MS

NOW = 1800000000000
SNAPSHOT = os.getenv("GLASS_ONION_SNAPSHOT")


class Daily(unittest.TestCase):
    def test_inventory_and_enrollment(self):
        names, enrolled = daily.roster()
        self.assertEqual(len(names), 7)
        self.assertEqual(enrolled, {spec["id"] for spec in daily.enrollment().values()})
        self.assertIn("h0001", enrolled)
        self.assertEqual(names["h0002"], "ai")
        self.assertEqual(names["h0001"], "dev")
        with patch.object(daily, "ROSTER", daily.ROSTER[:-1]):
            with self.assertRaises(ValueError):
                daily.roster()

    def test_supported_boundary(self):
        result = fictional("h0001", NOW-100, 3, NOW)
        with patch.object(daily.health_verified, "retained", side_effect=[[result], [], []]) as read, \
                patch.object(daily, "now_ms", return_value=NOW):
            report = daily.assemble(Path("fixture"))
            self.assertEqual(read.call_count, 3)
            read.assert_any_call(Path("fixture"), sorted(daily.roster()[1]), daily.AVAIL)
            read.assert_called_with(Path("fixture"), [daily.EDGE], daily.DNS)
        self.assertEqual(report["source"], "verified-handoff")
        self.assertEqual(report["today"]["systems"]["dev"],
                         dict(status="verified", at=NOW-98, value=3, expires=NOW-100+FRESH_MS))
        raw = json.dumps(report)
        self.assertLess(len(raw), 4096)
        for name, key, _ in daily.ROSTER:
            self.assertNotIn(name, raw)
            self.assertNotIn(key, raw)
        self.assertNotIn(result["observation"]["run"], raw)
        self.assertNotIn("yesterday", report)

    def test_duplicate_conflict_and_unenrolled(self):
        a = fictional("h0001", NOW-100, 0, NOW)
        b = fictional("h0001", NOW-100, 3, NOW)
        c = fictional("h0002", NOW-100, 3, NOW)
        # Exercise a roster member without enrollment regardless of live configuration.
        aliases, _ = daily.roster()
        with patch.object(daily, "roster", return_value=(aliases, {"h0001"})):
            for rows in ([a, a], [a, b], [c]):
                with self.assertRaises(ValueError):
                    daily._assemble(rows, NOW)
        c["observation"]["run"] = a["observation"]["run"]
        with self.assertRaises(ValueError):
            daily._assemble([a, c], NOW, development=True)

    def test_expiry_failure_and_recovery(self):
        for status in ("missing", "busy", "invalid"):
            report = daily._assemble([{"status": status}], NOW)
            self.assertEqual(list(report["today"]["systems"].values()), [{"status": "missing"}]*7)
        self.assertEqual(example("failed", NOW), example("empty", NOW))
        expired = example("stale", NOW)["today"]["systems"]["dev"]
        self.assertEqual(expired, dict(status="stale", at=NOW-FRESH_MS+2))
        self.assertEqual(example("zero", NOW)["today"]["systems"]["dev"]["value"], 0)

    @unittest.skipUnless(SNAPSHOT, "Set GLASS_ONION_SNAPSHOT for the development contract test")
    def test_transform(self):
        reports = [example(case, NOW) for case in ("empty", "zero", "problem", "mixed", "stale", "failed")]
        module = Path(SNAPSHOT).resolve().with_name("daily.ts")
        subprocess.run(["node", "--input-type=module", "-e", TRANSFORM, module.as_uri()],
                       input=json.dumps(reports), text=True, check=True, timeout=15)


TRANSFORM = """
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const {parseDaily,summarizeDaily}=await import(process.argv[1])
const data=JSON.parse(readFileSync(0,'utf8'))
const reports=data.map(d=>summarizeDaily(parseDaily(d,d.today.created),d.today.created))
assert.deepEqual(reports.map(r=>r.status),['Unknown','Unknown','Degraded','Degraded','Stale','Unknown'])
assert.ok(reports.every(r=>r.systems.length===7&&!r.comparison))
assert.deepEqual(reports[3].systems.slice(0,3).map(s=>s.items[0].status),['Healthy','Degraded','Stale'])
assert.equal(reports[1].systems[0].items[0].at,data[1].today.systems.dev.at)
assert.equal(reports[2].systems[0].items[0].label,'3 · Degraded')
"""
