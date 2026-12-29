"""Offline DNS acceptance. Even dry runs have the socket replaced."""
from contextlib import redirect_stdout
from dataclasses import replace
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import yaml

from scripts import health_consumer as consumer, health_daily as daily, health_dns as dns
from scripts import health_evidence as e, health_observe as op, health_verified as verified
from health_daily_preview import attempt, connection, example

try:
    from scripts.health_callbacks.abbey_units import Handoff
except ModuleNotFoundError as exc:
    if exc.name != "ansible":
        raise
    raise unittest.SkipTest("Requires offline Ansible")

NOW = 1800000000000
IP = "192.0.2.1"
OTHER = "192.0.2.2"
PEER = (IP, 53)
QUESTION = b"\x06edge01\x04home\x04arpa\x00\x00\x01\x00\x01"


def answer(ident, flags=0x8400, count=1, address=IP, question=QUESTION):
    packet = struct.pack("!6H", ident, flags, 1, count, 0, 0) + question
    if count:
        packet += struct.pack("!HHHIH", 0xc00c, 1, 1, 60, 4) + dns.socket.inet_aton(address)
    return packet


class Dns(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, HOME=str(base)))
        self.enterContext(patch.object(op, "ROOT", base))
        self.enterContext(patch.object(op.socket, "gethostname", return_value=op.CONTROLLER))
        self.enterContext(patch.object(op.os, "geteuid", return_value=1000))
        self.enterContext(patch.object(e, "ENROLLMENT", base/"health.yml"))
        inventory = base/"ansible/inventory"
        self.enterContext(patch.object(dns, "INVENTORY", inventory))
        (inventory/"host_vars").mkdir(parents=True)
        self.primary = inventory/"host_vars/edge01.yml"
        self.primary.write_text("primary_ip: "+IP)
        hosts = {dns.HOST: dict(ansible_host=IP, ansible_user="fiction"),
                 "fixture-h0001": dict(ansible_host=OTHER, ansible_user="fiction")}
        (inventory/"hosts.yml").write_text(yaml.safe_dump(dict(all=dict(children=dict(test=dict(hosts=hosts))))))
        e.ENROLLMENT.write_text(yaml.safe_dump({dns.HOST: dict(id=e.EDGE, zone="UTC"),
                                                "fixture-h0001": dict(id="h0001", zone="UTC")}))
        self.sock = self.enterContext(patch.object(dns.socket, "socket")).return_value.__enter__.return_value
        self.sock.send.side_effect = len
        self.sock.recvfrom.side_effect = lambda size: (answer(self.ident()), PEER)
        self.enterContext(patch.object(e, "now_ms", return_value=NOW))
        self.enterContext(patch.object(op, "now_ms", return_value=NOW))
        self.enterContext(patch.object(consumer, "now_ms", return_value=NOW))
        self.enterContext(patch("scripts.health_callbacks.abbey_units.now_ms", return_value=NOW))
        self.clock = self.enterContext(patch.object(verified, "now_ms", return_value=NOW))
        self.root = base/".local/state/abbey-health"
        self.root.mkdir(parents=True, mode=0o700)
        self.state = e.slot(self.root, e.EDGE, e.DNS)

    def ident(self):
        return int.from_bytes(self.sock.send.call_args.args[0][:2], "big")

    def run_dns(self, dry=False):
        with redirect_stdout(io.StringIO()) as output:
            code = op.observe(dns.HOST, dry, e.DNS)
        self.assertNotIn(IP, output.getvalue())
        return code

    def test_scope_and_preflight(self):
        with self.assertRaises(op.Rejected):
            op.observe("fixture-h0001", False, e.DNS)
        with self.assertRaises(ValueError):
            e.slot(self.root, "h0001", e.DNS)
        self.assertEqual(self.run_dns(True), 0)
        self.assertFalse((self.state/"intent.json").exists())
        self.primary.write_text("primary_ip: "+OTHER)
        with self.assertRaises(ValueError):
            self.run_dns(True)
        self.sock.connect.assert_not_called()
        self.sock.send.assert_not_called()

    def test_wire_and_storage(self):
        self.assertEqual(self.run_dns(), 0)
        self.sock.connect.assert_called_once_with(PEER)
        self.sock.send.assert_called_once_with(struct.pack("!6H", self.ident(), 0, 1, 0, 0, 0)+QUESTION)
        self.sock.recvfrom.assert_called_once_with(513)
        current = verified.current(self.state)["observation"]
        self.assertEqual((current["value"], current["at"]), ("healthy", NOW))
        for f in self.state.glob("*.json"):
            for text in (IP, "home.arpa", "packet", "edge01"):
                self.assertNotIn(text, f.read_text())
        self.primary.write_text("primary_ip: "+OTHER)
        self.assertEqual(verified.current(self.state)["status"], "invalid")

    def test_authoritative_failures(self):
        for case in [dict(address=OTHER), dict(count=0), dict(count=0, flags=0x8403),
                     dict(count=0, flags=0x8002), dict(flags=0x8000), dict(flags=0x8600)]:
            self.sock.recvfrom.side_effect = lambda size: (answer(self.ident(), **case), PEER)
            self.assertEqual(self.run_dns(), 1)
            self.assertEqual(verified.current(self.state)["observation"]["value"], "failed")

    def test_wrong_server_question_and_malformed(self):
        for bad in [lambda i: (answer(i), (OTHER, 53)), lambda i: (answer(i), (IP, 54)),
                    lambda i: (answer(i ^ 1), PEER), lambda i: (b"private text", PEER),
                    lambda i: (answer(i, question=QUESTION.replace(b"edge01", b"edge02")), PEER),
                    lambda i: (answer(i, question=QUESTION[:-3]+b"\x1c\x00\x01"), PEER),
                    lambda i: (answer(i)[:-1], PEER)]:
            self.sock.recvfrom.side_effect = lambda size: bad(self.ident())
            self.assertEqual(self.run_dns(), 1)
            self.assertEqual(verified.current(self.state)["status"], "missing")

    def test_timeout_expiry_and_recovery(self):
        self.assertEqual(self.run_dns(), 0)
        old = verified.current(self.state)["observation"]
        self.sock.recvfrom.side_effect = TimeoutError()
        self.assertEqual(self.run_dns(), 1)
        self.assertEqual(self.sock.send.call_count, 2)
        self.assertEqual(verified.current(self.state)["attempt"]["value"], "unreachable")
        self.sock.recvfrom.side_effect = OSError("private")
        self.assertEqual(self.run_dns(), 1)
        self.assertEqual(verified.current(self.state)["status"], "missing")
        self.sock.recvfrom.side_effect = lambda size: (answer(self.ident()), PEER)
        self.assertEqual(self.run_dns(), 0)
        self.assertNotEqual(verified.current(self.state)["observation"]["run"], old["run"])
        self.clock.return_value += e.FRESH_MS
        self.assertEqual(verified.current(self.state), {"status": "stale"})

    def test_replay_missing_and_conflicting_result(self):
        self.run_dns(True)
        old = e.prepare(self.state)
        token = e.prepare(self.state)
        batch = Handoff(self.state, run=token.run)
        event = dns.probe(token, IP)
        def consume(t, sample=event, rc=0):
            return consumer.consume(self.state, t, execution_rc=rc, exchange=sample)["status"]
        self.assertEqual(consume(token), "interrupted")
        batch.accept_dns(event, token)
        batch.finish(NOW)
        self.assertEqual(consume(old), "superseded")
        for bad in [None, replace(event, run=old.run), replace(event, elapsed=4),
                    replace(event, packet=answer(event.identifier, address=OTHER))]:
            self.assertEqual(consume(token, bad), "invalid")
        self.assertEqual(consume(replace(token, check=e.AVAIL)), "invalid")
        self.assertEqual(consume(token, rc=2), "execution_failed")
        self.assertEqual(verified.current(self.state)["status"], "missing")

    def test_expired_dns_only(self):
        self.run_dns()
        current = verified.current(self.state)
        aliases = {key: alias for _, key, alias in daily.ROSTER}
        with patch.object(daily, "roster", return_value=(aliases, {e.EDGE})):
            report = daily._assemble([], NOW+e.FRESH_MS, availability=[], dns=current)
        self.assertEqual(report["today"]["edgeDns"], {"status": "stale", "at": NOW})
        self.assertEqual(report["today"]["systems"]["edge"], {"status": "missing"})
        self.assertEqual(report["today"]["availability"]["edge"], {"status": "missing"})

    def test_neighbors(self):
        attempt(self.root, e.EDGE, NOW-100, 0)
        connection(self.root, "h0001", NOW-100, "ok")
        def files():
            return {f: f.read_bytes() for f in self.root.glob("*/*.json") if f.parent != self.state}
        before = files()
        self.run_dns()
        self.sock.recvfrom.side_effect = TimeoutError()
        self.run_dns()
        self.assertEqual(before, files())


@unittest.skipUnless(os.getenv("GLASS_ONION_SNAPSHOT"), "Requires development transformer")
class DnsPreview(unittest.TestCase):
    def test_transform(self):
        data = example("dns", NOW)
        raw = json.dumps(data)
        for private in (IP, "home.arpa", "edge01", "packet", "h0004"):
            self.assertNotIn(private, raw)
        module = Path(os.environ["GLASS_ONION_SNAPSHOT"]).resolve().with_name("daily.ts")
        subprocess.run(["node", "--input-type=module", "-e", TRANSFORM, module.as_uri()],
                       input=raw, text=True, check=True, timeout=15)


TRANSFORM = """
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const {parseDaily,summarizeDaily}=await import(process.argv[1])
const x=JSON.parse(readFileSync(0,'utf8')),t=x.today.created
const r=summarizeDaily(parseDaily(x,t),t)
const edge=r.systems.find(s=>s.id==='edge')
assert.equal(edge.status,'Unknown')
assert.deepEqual(edge.items.map(i=>i.label),['0 · Healthy','Reachable','Healthy'])
assert.equal(x.today.edgeDns.at,t-30000+10)
assert.equal(edge.items[2].at,x.today.edgeDns.at)
assert.equal(x.today.edgeDns.expires,t-30000+14400000)
assert.equal(r.systems.filter(s=>s.items.length===3).length,1)
"""
