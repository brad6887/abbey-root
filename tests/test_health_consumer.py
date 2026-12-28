"""Fictional controller artifacts. No inventory discovery or host operations."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import health_consumer as reader
from scripts import health_evidence as evidence

NOW = 1800000000000


class Consumer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.mapping = {"h0001": "screen", "h0002": "library"}
        self.scope = {f"private{i}": dict(id=f"h000{i}", zone="UTC") for i in (1, 2)}
        evidence.publish(self.root, self.scope, "expected.json")
        self.clock = patch.object(reader, "now_ms", return_value=NOW+30)
        self.time = self.clock.start()
        self.addCleanup(self.clock.stop)

    def plan(self):
        with patch.object(evidence, "now_ms", return_value=NOW):
            return evidence.prepare(self.root)

    def begin(self, token):
        with evidence.locked(self.root):
            evidence.claim(self.root, token.run, NOW+1)
            evidence.publish(self.root, dict(schema=1, run=token.run, started=NOW+1,
                             expected=list(token.expected), status="collecting"), "run.json")

    def complete(self, token):
        self.begin(token)
        row = dict(status="observed", at=NOW+2, received=NOW+10, clock="target_wall", value=0)
        report = dict(schema=1, run=token.run, source="lab-check/failed_systemd_units",
                      check="units", expected=list(token.expected), started=NOW+1,
                      generated=NOW+20, complete=True, status="completed",
                      records={"h0001": row, "h0002": dict(row, value=2)})
        evidence.publish(self.root, report)
        return report

    def status(self, token):
        return reader.consume(self.root, token)["status"]

    def systems(self, token):
        return reader.synthetic_day(self.root, token, self.mapping)["systems"]

    def test_a_success_b_never_starts_c_recovers(self):
        a = self.plan()
        self.complete(a)
        self.assertEqual(self.status(a), "verified")
        self.assertEqual(self.status(None), "missing")
        paths = [self.root/name for name in ("run.json", "units.json")]
        saved = [p.read_bytes() for p in paths]
        b = self.plan()
        self.assertEqual([p.read_bytes() for p in paths], saved)
        self.assertEqual(self.status(b), "missing")
        self.assertEqual(self.status(a), "superseded")
        self.assertEqual(self.systems(b), {})
        c = self.plan()
        self.complete(c)
        self.assertEqual(self.status(b), "superseded")
        self.assertEqual(self.systems(c), {
            "screen": {"units": {"value": 0, "at": NOW+2}},
            "library": {"units": {"value": 2, "at": NOW+2}}})

    def test_failed_preparation_and_missing_marker(self):
        first = self.plan()
        self.complete(first)
        # The independent caller clears its handle before every attempt.
        token = None
        with patch.object(evidence.os, "replace", side_effect=OSError("fixture")):
            with self.assertRaises(OSError):
                token = self.plan()
        self.assertEqual(self.systems(token), {})
        token = self.plan()
        with evidence.locked(self.root):
            evidence.claim(self.root, token.run, NOW+1)
        self.assertEqual(self.status(token), "interrupted")
        self.assertEqual(self.systems(token), {})

    def test_single_use_and_scope(self):
        a = self.plan()
        self.complete(a)
        with self.assertRaises(ValueError):
            self.begin(a)
        with patch.object(evidence.uuid, "uuid4", return_value=a.run):
            with self.assertRaises(ValueError):
                self.plan()
        b = self.plan()
        self.scope["replacement"] = self.scope.pop("private1")
        evidence.publish(self.root, self.scope, "expected.json")
        with self.assertRaises(ValueError):
            self.begin(b)
        self.assertEqual(self.status(b), "missing")

    def test_partial_no_projection(self):
        token = self.plan()
        report = self.complete(token)
        for state in ("unreachable", "skipped", "absent", "missing_result", "command_failed"):
            row = {"status": state}
            if state not in ("absent", "missing_result"):
                row["received"] = NOW+3
            report["records"]["h0002"] = row
            evidence.publish(self.root, report)
            self.assertEqual(self.status(token), "invalid")
            evidence.publish(self.root, dict(report, complete=False, status="partial"))
            result = reader.consume(self.root, token)
            self.assertEqual(result["status"], "partial")
            self.assertEqual(result["checks"]["h0002"], state)
            self.assertEqual(self.systems(token), {})

    def test_fresh_generation_cannot_revive_measurement(self):
        token = self.plan()
        report = self.complete(token)
        row = report["records"]["h0001"]
        row.update(at=NOW-10, before_start=True)
        report["status"] = "clock_uncertain"
        evidence.publish(self.root, report)
        self.assertEqual(self.status(token), "clock_uncertain")
        row["at"] = NOW-reader.FRESH_MS
        evidence.publish(self.root, report)
        self.assertEqual(self.status(token), "stale")
        self.assertEqual(self.systems(token), {})
        self.time.return_value = NOW+reader.FRESH_MS
        self.assertEqual(self.status(token), "stale")

    def test_marker_race_and_lock_contention(self):
        token = self.plan()
        self.complete(token)
        with evidence.locked(self.root):
            self.assertEqual(self.status(token), "busy")
            with self.assertRaises(BlockingIOError):
                self.plan()

        def race(directory, name):
            result = evidence.read_private(directory, name)
            if name == "units.json":
                evidence.publish(directory, {}, "run.json")
            return result

        with patch.object(reader, "read_private", side_effect=race):
            self.assertEqual(self.status(token), "invalid")

    def test_corrupt_and_private(self):
        token = self.plan()
        report = self.complete(token)
        for patch_data in ({"generated": NOW+31}, {"generated": NOW+5},
                           {"expected": ["h0001"]}, {"complete": 1}, {"schema": True},
                           {"extra": "private"}, {"records": {}}):
            evidence.publish(self.root, dict(report, **patch_data))
            self.assertEqual(reader.consume(self.root, token), {"status": "invalid"})
        for value in (False, -1, 10000, "private"):
            report["records"]["h0001"]["value"] = value
            evidence.publish(self.root, report)
            self.assertEqual(self.status(token), "invalid")
        path = self.root/"units.json"
        for raw in (b'x'*16385, b'{"run":1,"run":2}', b'not json'):
            path.write_bytes(raw)
            self.assertEqual(self.status(token), "invalid")
        path.chmod(0o644)
        self.assertEqual(self.status(token), "invalid")
        path.unlink()
        path.symlink_to(self.root/"run.json")
        self.assertEqual(self.status(token), "invalid")
        self.assertNotIn("private", json.dumps(reader.consume(self.root, token)))
