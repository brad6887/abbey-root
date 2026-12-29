"""Disposable events and storage only. Never start a network connection."""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from health_daily_preview import attempt, connection, example, fixture_store
from scripts import health_consumer as consumer, health_daily as daily
from scripts import health_evidence as store, health_verified as verified

try:
    from scripts.health_callbacks import abbey_units as plugin
except ModuleNotFoundError as exc:
    if exc.name != "ansible":
        raise
    raise unittest.SkipTest("Requires offline Ansible")

NOW = 1800000000000
KEY = "h0001"


class Availability(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(fixture_store([KEY, "h0002"]))
        self.state = store.slot(self.root, KEY, store.AVAIL)
        self.clock = self.enterContext(patch.object(verified, "now_ms", return_value=NOW))
        self.enterContext(patch.object(consumer, "now_ms", return_value=NOW))

    def event(self, kind, raw):
        state = self.state
        state.mkdir(mode=0o700, exist_ok=True)
        (state/"observe").mkdir(mode=0o700, exist_ok=True)
        with patch.object(store, "now_ms", return_value=NOW-100):
            verified.withdraw(state)
            token = store.prepare(state)
        with patch.dict(os.environ, ABBEY_HEALTH_RUN=token.run), patch.object(plugin, "now_ms", return_value=NOW-90):
            batch = plugin.Handoff(state)
            batch.accept("fixture-"+KEY, kind, raw, NOW-50)
            batch.finish(NOW-20)
        return token

    def test_transport_causes_are_not_inferred(self):
        for msg in ("connection refused", "timeout", "authentication rejected", "host key changed"):
            token = self.event("unreachable", dict(msg=msg, unreachable=True, authentication_failed=True))
            self.assertEqual(consumer.consume(self.state, token, execution_rc=4)["status"], "diagnostic")
            record = verified.current(self.state)
            self.assertEqual(record["status"], "diagnostic")
            self.assertEqual(record["attempt"]["value"], "unreachable")
            self.assertIsNone(record["attempt"]["at"])
            self.assertNotIn("observation", record)
            for file in self.state.glob("*.json"):
                self.assertNotIn(msg, file.read_text())

    def test_no_false_success(self):
        for raw in ({}, {"ping": "fake"}, {"ping": "pong", "changed": True},
                    {"ping": "pong", "changed": False, "unreachable": True}):
            with self.assertRaises(ValueError):
                self.event("ok", raw)
        for kind, rc in (("skipped", 0), ("failed", 0), ("unreachable", 2)):
            token = self.event(kind, {})
            consumer.consume(self.state, token, execution_rc=rc)
            self.assertEqual(verified.current(self.state)["status"], "missing")

    def test_replay_and_scope(self):
        old = self.event("ok", dict(ping="pong", changed=False))
        token = self.event("ok", dict(ping="pong", changed=False))
        for wrong in (old, replace(token, expected=("h0002",)), replace(token, check=store.CHECK)):
            self.assertNotEqual(consumer.consume(self.state, wrong, execution_rc=0)["status"], "verified")
        original = store.read_private(self.state, "availability.json")
        for change in (dict(run=old.run), dict(check="units"), dict(expected=["h0002"]),
                       dict(generated=NOW+1), dict(source="other")):
            store.publish(self.state, dict(original, **change), "availability.json")
            self.assertNotEqual(consumer.consume(self.state, token, execution_rc=0)["status"], "verified")
            self.assertEqual(verified.current(self.state)["status"], "missing")
        store.publish(self.state, original, "availability.json")
        self.assertEqual(consumer.consume(self.state, token, execution_rc=2)["status"], "execution_failed")
        self.assertEqual(verified.current(self.state)["status"], "missing")

    def test_diagnostic_and_positive_handoffs_cannot_be_swapped(self):
        connection(self.root, KEY, NOW-100, "failed")
        old = store.read_private(self.state, verified.FILE)
        for change in (dict(complete=True), dict(value="pong"), dict(at=NOW-90),
                       dict(system="h0002"), dict(received=NOW+1), dict(check=store.CHECK)):
            store.publish(self.state, dict(old, **change), verified.FILE)
            self.assertEqual(verified.current(self.state)["status"], "invalid")
        connection(self.root, KEY, NOW-50, "ok")
        store.publish(self.state, old, verified.FILE)
        self.assertEqual(verified.current(self.state)["status"], "invalid")

    def test_report_read_is_independent(self):
        attempt(self.root, KEY, NOW-100, 0)
        connection(self.root, KEY, NOW-store.FRESH_MS, "unreachable")
        aliases = {key: alias for _, key, alias in daily.ROSTER}
        with patch.object(daily, "roster", return_value=(aliases, {KEY})), \
                patch.object(daily, "now_ms", return_value=NOW):
            day = daily.assemble(self.root)["today"]
            self.assertEqual(day["availability"]["dev"], {"status": "stale", "at": NOW-store.FRESH_MS+10})
            self.assertEqual(day["systems"]["dev"]["value"], 0)
            connection(self.root, KEY, NOW-50, "ok")
            updated = daily.assemble(self.root)["today"]
            self.assertEqual(day["systems"], updated["systems"])
            self.assertEqual(updated["availability"]["dev"]["value"], "reachable")
            result = verified.current(self.state)
            with self.assertRaises(ValueError):
                daily._assemble([], NOW, availability=[result, result])

    def test_independence_and_recovery(self):
        attempt(self.root, KEY, NOW-200, 2)
        units = store.slot(self.root, KEY)
        other = store.slot(self.root, "h0002", store.AVAIL)
        connection(self.root, "h0002", NOW-150, "ok")

        def frozen():
            return {p: p.read_bytes() for state in (units, other) for p in state.glob("*.json")}

        before = frozen()
        for kind, status in (("ok", "verified"), ("failed", "diagnostic"), ("ok", "verified")):
            connection(self.root, KEY, NOW-100, kind)
            self.assertEqual(verified.current(self.state)["status"], status)
            self.assertEqual(frozen(), before)
        x = verified.current(self.state)["observation"]
        self.assertEqual((x["at"], x["received"], x["verified"]), (NOW-90, NOW-90, NOW-70))
        self.clock.return_value = NOW-200+store.FRESH_MS
        self.assertEqual(verified.current(units)["status"], "stale")
        self.assertEqual(verified.current(self.state)["status"], "verified")
        self.clock.return_value += 100
        self.assertEqual(verified.current(self.state), {"status": "stale"})


class Preview(unittest.TestCase):
    @unittest.skipUnless(os.getenv("GLASS_ONION_SNAPSHOT"), "Requires development transformer")
    def test_seven_cards(self):
        report = example("availability", NOW)
        day = report["today"]
        self.assertEqual(day["systems"]["sites"]["value"], 2)
        self.assertEqual(day["availability"]["edge"]["status"], "diagnostic")
        self.assertEqual(day["availability"]["sensor"], {"status": "missing"})
        self.assertNotIn("value", day["availability"]["display"])
        module = Path(os.environ["GLASS_ONION_SNAPSHOT"]).resolve().with_name("daily.ts")
        subprocess.run(["node", "--input-type=module", "-e", TRANSFORM, module.as_uri()],
                       input=json.dumps(report), text=True, check=True, timeout=15)


TRANSFORM = """
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const {parseDaily,summarizeDaily}=await import(process.argv[1])
const x=JSON.parse(readFileSync(0,'utf8')),t=x.today.created
const r=summarizeDaily(parseDaily(x,t),t)
assert.deepEqual(r.systems.map(s=>s.items[1].label),['Reachable','Reachable','Local check passed',
    'Unreachable from controller','No evidence','Reachable','Stale'])
assert.deepEqual(r.systems.map(s=>s.items[0].status),['Healthy','Healthy','Healthy','Unknown','Unknown','Degraded','Healthy'])
assert.equal(r.systems[0].status,'Unknown')
assert.equal(r.systems[0].items[1].at,x.today.availability.dev.at)
assert.equal(r.systems[0].items[0].at,x.today.systems.dev.at)
assert.equal(r.checks.backup,'Unknown')
assert.ok(!r.comparison)
"""
