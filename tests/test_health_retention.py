"""No SSH, playbooks or managed state. Each case uses one shared fictional store."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import yaml

from health_daily_preview import attempt, example, fixture_store
from scripts import health_daily as daily, health_evidence as store, health_verified as verified

NOW = 1800000000000
KEYS = ("h0001", "h0002", "h0003")
SNAPSHOT = os.getenv("GLASS_ONION_SNAPSHOT")


class Retention(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = stack.enter_context(fixture_store(KEYS))
        self.clock = stack.enter_context(patch.object(verified, "now_ms", return_value=NOW))
        self.a, self.b, self.c = [store.slot(self.root, key) for key in KEYS]

    def seed(self):
        for key, count in zip(KEYS, (0, 2, 3)):
            self.assertEqual(attempt(self.root, key, NOW-200, count)["status"], "verified")

    def read(self):
        return verified.retained(self.root, KEYS)

    def states(self):
        return [r["status"] for r in self.read()]

    def others(self):
        return {p: p.read_bytes() for parent in (self.a, self.c) for p in parent.glob("*.json")}

    def test_empty_and_single(self):
        self.assertEqual(self.states(), ["missing"]*3)
        attempt(self.root, KEYS[0], NOW-100, 0)
        self.assertEqual(self.states(), ["verified", "missing", "missing"])
        self.assertEqual(self.read()[0], verified.current(self.a))
        self.assertEqual(self.read()[0]["observation"]["at"], NOW-98)
        for key in ("../h0001", "h0001/other", "h00001"):
            with self.assertRaises(ValueError):
                store.slot(self.root, key)
        with self.assertRaises(ValueError):
            store.slot(self.root, KEYS[0], "service")

    def test_replacement_and_bounded_private_files(self):
        self.seed()
        before = self.others()
        old = self.read()[1]["observation"]
        attempt(self.root, KEYS[1], NOW-80, 7)
        rows = [r["observation"] for r in self.read()]
        self.assertEqual([r["value"] for r in rows], [0, 7, 3])
        self.assertEqual([r["at"] for r in rows], [NOW-198, NOW-78, NOW-198])
        self.assertNotEqual(old["run"], rows[1]["run"])
        self.assertEqual(before, self.others())
        for p in self.root.rglob("*"):
            if p.is_dir():
                self.assertEqual(p.stat().st_mode & 0o777, 0o700)
            else:
                self.assertEqual(p.stat().st_mode & 0o777, 0o600)
                self.assertLessEqual(p.stat().st_size, 16384)
                self.assertNotRegex(p.read_text(), "fixture-|stdout|stderr|systemctl|ansible_host")

    def test_failure_replay_and_recovery(self):
        self.seed()
        before = self.others()
        saved = (self.b/verified.FILE).read_bytes()
        self.assertEqual(attempt(self.root, KEYS[1], NOW-120, 0, 2)["status"], "execution_failed")
        self.assertEqual(self.states(), ["verified", "missing", "verified"])
        store.publish(self.b, json.loads(saved), verified.FILE)
        self.assertEqual(self.states(), ["verified", "invalid", "verified"])
        attempt(self.root, KEYS[1], NOW-50, 0)
        self.assertEqual(self.read()[1]["observation"]["value"], 0)
        self.assertEqual(before, self.others())

    def test_independent_expiry_and_assembly(self):
        aliases = {key: alias for _, key, alias in daily.ROSTER}
        attempt(self.root, KEYS[0], NOW-store.FRESH_MS, 0)
        attempt(self.root, KEYS[1], NOW-100, 2)
        with patch.object(daily, "roster", return_value=(aliases, set(KEYS))), \
                patch.object(daily, "now_ms", return_value=NOW) as clock:
            def systems():
                return daily.assemble(self.root)["today"]["systems"]
            first = systems()
            self.assertEqual(first["dev"], dict(status="stale", at=NOW-store.FRESH_MS+2))
            self.assertEqual(first["ai"]["value"], 2)
            self.assertEqual(sum(r["status"] == "missing" for r in first.values()), 5)
            clock.return_value += 500
            self.clock.return_value += 500
            self.assertEqual(systems(), first)
            attempt(self.root, KEYS[0], NOW+100, 0)
            self.assertEqual(systems()["dev"]["status"], "verified")
            self.assertEqual(systems()["ai"], first["ai"])

    def test_scope_conflict_and_duplicate_keys(self):
        self.seed()
        with self.assertRaises(ValueError):
            verified.retained(self.root, [KEYS[0], KEYS[0]])
        config = yaml.safe_load(store.ENROLLMENT.read_text())
        config["renamed"] = config.pop("fixture-h0002")
        store.ENROLLMENT.write_text(yaml.safe_dump(config))
        self.assertEqual(self.states(), ["verified", "invalid", "verified"])
        config["duplicate"] = config["renamed"]
        store.ENROLLMENT.write_text(yaml.safe_dump(config))
        with self.assertRaises(ValueError):
            store.enrollment()

    def test_duplicate_enrollment_alias_and_frozen_selection(self):
        self.a.mkdir(mode=0o700)
        wrong = {"other": dict(id=KEYS[0], zone="UTC")}
        with self.assertRaises(ValueError):
            store.prepare(self.a, selected=wrong)
        self.assertFalse((self.a/"intent.json").exists())
        store.ENROLLMENT.write_text("fixture: {id: h0001, zone: UTC}\nfixture: {id: h0002, zone: UTC}\n")
        with self.assertRaises(ValueError):
            store.enrollment()

    def test_wrong_record_and_unsafe_storage_are_isolated(self):
        self.seed()
        store.publish(self.b, self.read()[0]["observation"], verified.FILE)
        self.assertEqual(self.states(), ["verified", "invalid", "verified"])
        path = self.b/verified.FILE
        path.write_bytes(b'{"system":1,"system":2}')
        self.assertEqual(self.states(), ["verified", "invalid", "verified"])
        path.unlink()
        path.symlink_to(self.a/verified.FILE)
        self.assertEqual(self.states(), ["verified", "invalid", "verified"])
        self.b.rename(self.root/"held")
        self.b.symlink_to(self.a, target_is_directory=True)
        self.assertEqual(self.states(), ["verified", "invalid", "verified"])

    def test_lock_contention_and_interrupted_collection(self):
        self.seed()
        before = self.others()
        for lock in (self.b/"observe", self.b):
            with store.locked(lock):
                self.assertEqual(self.states(), ["verified", "busy", "verified"])
        with patch.object(store, "claim", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                attempt(self.root, KEYS[1], NOW-80, 0)
        self.assertEqual(self.states(), ["verified", "missing", "verified"])
        self.assertEqual(before, self.others())

    def test_interrupted_withdrawal_revokes_claim_first(self):
        self.seed()
        before = self.others()
        unlink = Path.unlink

        def interrupt(path, **kwargs):
            if path == self.b/verified.FILE:
                raise KeyboardInterrupt
            unlink(path, **kwargs)

        with patch.object(Path, "unlink", interrupt):
            with self.assertRaises(KeyboardInterrupt):
                attempt(self.root, KEYS[1], NOW-100, 0)
        self.assertTrue((self.b/verified.FILE).exists())
        self.assertEqual(self.states(), ["verified", "missing", "verified"])
        self.assertEqual(before, self.others())
        attempt(self.root, KEYS[1], NOW-60, 1)
        self.assertEqual(self.states(), ["verified"]*3)

    def test_interrupted_atomic_publication(self):
        self.seed()
        before = self.others()
        replace = os.replace

        def interrupt(src, dst):
            if dst == self.b/verified.FILE:
                raise KeyboardInterrupt
            replace(src, dst)

        with patch.object(store.os, "replace", side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                attempt(self.root, KEYS[1], NOW-100, 0)
        self.assertEqual(self.states(), ["verified", "missing", "verified"])
        self.assertEqual(before, self.others())
        attempt(self.root, KEYS[1], NOW-60, 1)
        self.assertEqual(self.states(), ["verified"]*3)

    def test_no_legacy_promotion_or_deletion(self):
        self.seed()
        (self.root/"observe").mkdir(mode=0o700)
        expected = {"fixture-h0002": dict(id=KEYS[1], zone="UTC")}
        store.publish(self.root, expected, "expected.json")
        for name in (verified.FILE, "intent.json"):
            store.publish(self.root, store.read_private(self.b, name), name)
        originals = {p: p.read_bytes() for p in self.root.glob("*.json")}
        attempt(self.root, KEYS[1], NOW-60, 0, 2)
        self.assertEqual(self.states(), ["verified", "missing", "verified"])
        self.assertEqual(verified.current(self.root), {"status": "missing"})
        self.assertEqual({p: p.read_bytes() for p in self.root.glob("*.json")}, originals)


class ReportCompatibility(unittest.TestCase):
    @unittest.skipUnless(SNAPSHOT, "Set GLASS_ONION_SNAPSHOT to check the development report")
    def test_seven_cards(self):
        report = example("partial", NOW)
        module = Path(SNAPSHOT).resolve().with_name("daily.ts")
        subprocess.run(["node", "--input-type=module", "-e", TRANSFORM, module.as_uri()],
                       input=json.dumps(report), text=True, timeout=15, check=True)


TRANSFORM = """
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const {parseDaily,summarizeDaily}=await import(process.argv[1])
const x=JSON.parse(readFileSync(0,'utf8'))
const report=summarizeDaily(parseDaily(x,x.today.created),x.today.created)
assert.equal(report.status,'Degraded')
assert.equal(report.systems.length,7)
assert.deepEqual(report.systems.map(s=>s.items[0].status),
 ['Healthy','Degraded','Unknown','Stale','Unknown','Healthy','Unknown'])
assert.equal(report.systems[1].items[0].label,'2 · Degraded')
assert.equal(report.systems[3].items[0].at,x.today.systems.edge.at)
assert.equal(report.systems[0].status,'Unknown')
assert.equal(report.checks.hosts,'Unknown')
assert.equal(report.checks.backup,'Unknown')
assert.equal(report.comparison,undefined)
assert.match(report.explanation,/incomplete/)
"""
