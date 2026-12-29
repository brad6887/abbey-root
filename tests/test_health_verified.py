"""Fictional controller only. Optional Glass Onion test imports its pure v2 transformer."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import uuid
from unittest.mock import patch

from scripts import health_consumer as consumer, health_evidence as store, health_verified as handoff
from scripts.health_snapshot import normalize
from scripts.health_units import SOURCE

NOW = 1800000000000
SYSTEM = "h9876"
SNAPSHOT = os.getenv("GLASS_ONION_SNAPSHOT")


class VerifiedObservation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / handoff.FILE
        (self.root / "observe").mkdir(mode=0o700)
        store.publish(self.root, {"fiction": dict(id=SYSTEM, zone="UTC")}, "expected.json")
        for module in (consumer, handoff):
            clock = patch.object(module, "now_ms", return_value=NOW+30)
            clock.start()
            self.addCleanup(clock.stop)

    def attempt(self, count=0, issued=NOW):
        handoff.withdraw(self.root)
        with patch.object(store, "now_ms", return_value=issued):
            token = store.prepare(self.root)
        with store.locked(self.root):
            store.claim(self.root, token.run, issued+1)
            store.publish(self.root, dict(schema=1, run=token.run, started=issued+1,
                          expected=[SYSTEM], status="collecting"), "run.json")
            row = dict(status="observed", at=issued+2, received=issued+10,
                       clock="target_wall", value=count)
            report = dict(schema=1, run=token.run, source=SOURCE, check="units",
                          expected=[SYSTEM], started=issued+1, generated=issued+20,
                          complete=True, status="completed", records={SYSTEM: row})
            store.publish(self.root, report)
        return token, report

    def finish(self, token, rc=0):
        return consumer.consume(self.root, token, execution_rc=rc)["status"]

    def accepted(self, count=0, issued=NOW):
        token, _ = self.attempt(count, issued)
        self.assertEqual(self.finish(token), "verified")
        item = handoff.current(self.root)["observation"]
        self.assertEqual(item, dict(schema=1, run=token.run, system=SYSTEM, check="failed-units",
                                    issued=issued, at=issued+2, verified=issued+30,
                                    complete=True, value=count))
        return item

    def test_zero_three_and_read_only_consumer(self):
        token, _ = self.attempt()
        self.assertEqual(consumer.consume(self.root, token)["status"], "verified")
        self.assertFalse(self.path.exists())
        self.assertNotEqual(self.accepted()["run"], self.accepted(3)["run"])
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertLess(self.path.stat().st_size, 512)

    def test_failure_withdraws_previous_and_requires_current_handle(self):
        self.accepted()
        token, _ = self.attempt()
        self.assertEqual(self.finish(None), "missing")
        self.assertEqual(self.finish(token, 2), "execution_failed")
        self.assertFalse(self.path.exists())
        self.assertEqual(handoff.current(self.root), {"status": "missing"})
        self.accepted(3)

    def test_partial_and_invalid(self):
        for state in ("missing_result", "absent", "skipped", "unreachable", "command_failed"):
            token, report = self.attempt()
            row = {"status": state}
            if state not in ("missing_result", "absent"):
                row["received"] = NOW+10
            report.update(records={SYSTEM: row}, status="partial", complete=False)
            store.publish(self.root, report)
            self.assertEqual(self.finish(token), "partial")
            self.assertFalse(self.path.exists())
        for changes in ({"run": str(uuid.uuid4())}, {"generated": NOW+9}, {"records": {}}):
            token, report = self.attempt()
            store.publish(self.root, dict(report, **changes))
            self.assertNotEqual(self.finish(token), "verified")
            self.assertFalse(self.path.exists())

    def test_replay_and_expiry(self):
        old = self.accepted()
        with patch.object(handoff, "now_ms", return_value=NOW+store.FRESH_MS):
            self.assertEqual(handoff.current(self.root), {"status": "stale"})
        token, _ = self.attempt()
        store.publish(self.root, old, handoff.FILE)
        self.assertEqual(handoff.current(self.root), {"status": "invalid"})
        self.assertEqual(self.finish(token), "invalid")
        expired, _ = self.attempt(issued=NOW-store.FRESH_MS)
        self.assertEqual(self.finish(expired), "stale")
        self.assertFalse(self.path.exists())

    def test_scope_drift_and_new_pending_intent(self):
        self.accepted()
        original = store.read_private(self.root, "expected.json")
        store.publish(self.root, {"other": dict(id=SYSTEM, zone="UTC")}, "expected.json")
        self.assertEqual(handoff.current(self.root), {"status": "invalid"})
        store.publish(self.root, original, "expected.json")
        with patch.object(store, "now_ms", return_value=NOW+30):
            store.prepare(self.root)
        self.assertEqual(handoff.current(self.root), {"status": "invalid"})

    def test_protection_and_schema(self):
        item = self.accepted()
        with store.locked(self.root / "observe"):
            self.assertEqual(handoff.current(self.root), {"status": "busy"})
        for changes in (dict(extra="fiction"), dict(schema=True), dict(complete=1),
                        dict(check="other"), dict(value=True), dict(value=10000),
                        dict(at=NOW-1), dict(verified=NOW+31), dict(system="fiction"),
                        dict(run="unknown"), dict(issued=NOW+1)):
            store.publish(self.root, dict(item, **changes), handoff.FILE)
            self.assertEqual(handoff.current(self.root), {"status": "invalid"})
        for raw in (b"x"*16385, b'{"run":1,"run":2}', b"{"):
            self.path.write_bytes(raw)
            self.assertEqual(handoff.current(self.root), {"status": "invalid"})
        store.publish(self.root, item, handoff.FILE)
        self.path.chmod(0o644)
        self.assertEqual(handoff.current(self.root), {"status": "invalid"})
        self.path.chmod(0o600)
        os.link(self.path, self.root / "copy")
        self.assertEqual(handoff.current(self.root), {"status": "invalid"})
        self.path.unlink()
        self.path.symlink_to(self.root / "copy")
        self.assertEqual(handoff.current(self.root), {"status": "invalid"})

    def test_interrupted_replace_and_recovery(self):
        token, _ = self.attempt()
        before = set(self.root.iterdir())
        with patch.object(store.os, "replace", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.finish(token)
        self.assertEqual(set(self.root.iterdir()), before)
        self.assertFalse(self.path.exists())
        self.accepted(3)

    @unittest.skipUnless(SNAPSHOT, "set GLASS_ONION_SNAPSHOT for the development contract test")
    def test_glass_onion_simulation(self):
        def preview(created):
            result = handoff.current(self.root)
            rows = []
            if result["status"] == "verified":
                item = result["observation"]
                self.assertEqual(item["system"], SYSTEM)
                rows.append(dict(system="library", check="units", at=item["at"], value=item["value"]))
            return dict(schema=2, source="simulation", today=normalize(created, rows))

        self.accepted(3)
        problem = preview(NOW+30)
        self.attempt()
        missing = preview(NOW+30)
        later = NOW+store.FRESH_MS
        with patch.object(consumer, "now_ms", return_value=later+30), \
                patch.object(handoff, "now_ms", return_value=later+30):
            self.accepted(0, later)
            recovered = preview(later+30)
        # Only fictional normalized simulation fields cross this test boundary.
        payload = json.dumps([problem, missing, recovered])
        self.assertNotIn(SYSTEM, payload)
        subprocess.run(["node", "--input-type=module", "-e", TRANSFORM,
                        Path(SNAPSHOT).resolve().as_uri()], input=payload, text=True,
                       timeout=15, check=True)


TRANSFORM = """
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
const {parseSnapshot,summarize}=await import(process.argv[1])
const [problem,missing,recovered]=JSON.parse(readFileSync(0,'utf8'))
const now=1800000000030
assert.throws(()=>parseSnapshot({...problem,source:'live'},now))
for(const [data,time,status,label,at] of [
  [problem,now,'Degraded','3',now-28],
  [missing,now,'Unknown','Unknown',undefined],
  [problem,now+14400000,'Stale','Stale',now-28],
  [recovered,now+14400000,'Healthy','None',now+14400000-28],
]){
  const report=summarize(parseSnapshot(data,time),time)
  const system=report.systems.find(s=>s.id==='library')
  const units=system.items.find(i=>i.key==='units')
  assert.deepEqual([units.status,units.label,units.at],[status,label,at])
  assert.equal(system.checked,undefined)
  assert.equal(report.checks.hosts,'Unknown')
  assert.equal(report.checks.backup,'Unknown')
  assert.equal(report.comparison,undefined)
  assert.equal(report.status,status==='Healthy'?'Unknown':status)
  assert.ok(system.items.filter(i=>i.key!=='units').every(i=>i.status==='Unknown'))
}
"""
