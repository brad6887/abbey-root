"""Scheduled and operator rounds, using only synthetic protected evidence."""
from contextlib import ExitStack, redirect_stdout, redirect_stderr
import datetime as dt
import io
import json
import subprocess
from unittest import TestCase
from unittest.mock import patch

from health_daily_preview import attempt, connection, fictional_dns, fixture_store
from scripts import health_round as r, health_dns, health_observe

REAL_DELIVER = r.deliver
REAL_OBSERVE = r.observe
START = int(dt.datetime(2027, 3, 14, 5, 45, tzinfo=r.CENTRAL).timestamp()*1000)


class Round(TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.log = stack.enter_context(redirect_stdout(io.StringIO()))
        stack.enter_context(redirect_stderr(self.log))
        aliases, allowed = r.daily.roster()
        self.root = stack.enter_context(fixture_store(allowed))
        self.keys = {host: key for host, key, _ in r.daily.ROSTER}
        for obj, name, value in [(r.daily, "roster", (aliases, allowed)), (r.evidence, "now_ms", START),
                                 (r.daily, "now_ms", START), (r.health_verified, "now_ms", START+100),
                                 (health_dns, "endpoint", ("192.0.2.1", 53))]:
            stack.enter_context(patch.object(obj, name, return_value=value))
        stack.enter_context(patch.object(health_dns, "HOST", "fixture-h0004"))
        stack.enter_context(patch.object(r, "ready"))
        self.check = stack.enter_context(patch.object(r, "observe", side_effect=self.fake))
        self.send = stack.enter_context(patch.object(r, "deliver"))
        r.daily.now_ms.return_value = START+100
        r.evidence.now_ms.side_effect = lambda: START+100 if r.daily.now_ms.called else START

    def fake(self, host, check):
        key = self.keys[host]
        if check == "availability":
            connection(self.root, key, START, "ok")
        elif check == "failed-units":
            attempt(self.root, key, START, 3 if key == "h0002" else 0)
        else:
            fictional_dns(self.root, START)
        return 0

    def report(self):
        self.send.assert_called_once()
        return json.loads(self.send.call_args.args[0])["report"]["today"]

    def test_full_and_duplicate_start(self):
        self.assertEqual(r.execute(self.root), 0)
        self.assertEqual(r.execute(self.root), 2)
        self.assertEqual(self.check.call_count, 15)
        day = self.report()
        self.assertEqual(day["systems"]["ai"]["value"], 3)
        self.assertEqual(day["availability"]["automation"]["value"], "local")
        self.assertEqual(day["edgeDns"]["value"], "healthy")
        self.assertNotIn("fixture-", self.log.getvalue())

    def test_refresh_all_dispatch(self):
        with patch.object(r, "main", return_value=0) as entry, self.assertRaises(SystemExit):
            health_observe.arguments(["refresh", "--all"])
        entry.assert_called_once_with(r.PLAN)
        self.assertEqual(r.execute(self.root, r.selection(1, [], [])), 0)
        self.assertEqual(self.check.call_count, 15)
        self.report()

    def test_targeted_dns_preserves_other_slots(self):
        attempt(self.root, "h0001", START-500, 2)
        connection(self.root, "h0004", START-r.evidence.FRESH_MS, "ok")
        before = {p: p.read_bytes() for p in self.root.glob("*/verified.json")}
        self.assertEqual(r.execute(self.root, r.selection(0, ["edge01"], ["dns"])), 0)
        self.check.assert_called_once_with("edge01", "dns")
        day = self.report()
        self.assertEqual(day["systems"]["dev"]["at"], START-498)
        self.assertEqual(day["systems"]["dev"]["expires"], START-500+r.evidence.FRESH_MS)
        self.assertEqual(day["availability"]["edge"]["status"], "stale")
        self.assertEqual(day["systems"]["edge"], {"status": "missing"})
        self.assertEqual(day["edgeDns"]["at"], START+10)
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_invalid_cli(self):
        for option in ("", "--all --all", "--host nowhere --check availability",
                       "--host sites01 --check dns", "--host edge01 --check dns --all",
                       "--host edge01 --host edge01 --check dns", "--host edge01 --check dns --check dns",
                       "--host edge01 --check dns --server example", "--host edge01", "--check dns"):
            result = subprocess.run([r.ROOT/"tools/bin/abbey", "health", "refresh", *option.split()],
                                    capture_output=True)
            self.assertEqual(result.returncode, 2, option)

    def test_partial_and_unreachable(self):
        def partial(host, check):
            if host == "edge01" and check == "availability":
                connection(self.root, "h0004", START, "unreachable")
                return 1
            if host == "edge01":
                return 1
            return self.fake(host, check)
        self.check.side_effect = partial
        self.assertEqual(r.execute(self.root), 1)
        day = self.report()
        self.assertEqual(day["availability"]["edge"]["value"], "unreachable")
        self.assertEqual(day["edgeDns"], {"status": "missing"})
        self.assertEqual(day["systems"]["edge"], {"status": "missing"})
        self.assertEqual(day["systems"]["ai"]["value"], 3)

    def test_dns_functional_failure(self):
        from scripts.health_callbacks import abbey_units
        accept = abbey_units.Handoff.accept_dns

        def wrong(batch, event, token):
            # Change the synthetic wire response before either verifier sees it.
            object.__setattr__(event, "packet", event.packet[:-1]+b"\x02")
            accept(batch, event, token)

        with patch.object(abbey_units.Handoff, "accept_dns", wrong):
            self.assertEqual(r.execute(self.root, r.PLAN[-1:]), 1)
        self.assertEqual(self.report()["edgeDns"]["value"], "failed")

    def test_all_preflights_rejected(self):
        self.check.side_effect = None
        self.check.return_value = 1
        self.assertEqual(r.execute(self.root), 1)
        self.assertEqual(self.check.call_count, 15)
        self.assertTrue(all(row == {"status": "missing"} for row in self.report()["systems"].values()))

    def test_failed_verification_then_recovery(self):
        def broken(*args):
            attempt(self.root, "h0001", START-200, 0, 1)
            return 1
        self.check.side_effect = broken
        self.assertEqual(r.execute(self.root, r.PLAN[7:8]), 1)
        self.assertEqual(self.report()["systems"]["dev"], {"status": "missing"})
        self.send.reset_mock()
        r.daily.now_ms.reset_mock()
        self.check.side_effect = self.fake
        self.assertEqual(r.execute(self.root, r.PLAN[7:8]), 0)
        self.assertEqual(self.report()["systems"]["dev"]["value"], 0)

    def test_old_record_never_counts_as_new(self):
        attempt(self.root, "h0001", START-500, 0)
        self.check.side_effect = lambda *_: 1
        self.assertEqual(r.execute(self.root, r.PLAN[7:8]), 1)
        self.assertIn("no-new-evidence", self.log.getvalue())
        self.assertEqual(self.report()["systems"]["dev"]["at"], START-498)

    def test_assembly_error(self):
        with patch.object(r.daily, "assemble", side_effect=ValueError):
            self.assertEqual(r.execute(self.root, r.PLAN[:1]), 2)
        self.send.assert_not_called()

    def test_publish_failure_never_retries(self):
        for fault in (ConnectionRefusedError(), PermissionError(), ValueError("private")):
            self.send.reset_mock()
            self.send.side_effect = fault
            self.assertEqual(r.execute(self.root, r.PLAN[:1]), 2)
            self.send.assert_called_once()
            self.assertIn("Publication not confirmed", self.log.getvalue())
            self.assertNotIn("private", self.log.getvalue())

    def test_contention_and_interruption(self):
        directory = self.root/"rounds"
        directory.mkdir(mode=0o700)
        with r.evidence.locked(directory):
            for plan in (None, r.PLAN[:1]):
                self.assertEqual(r.execute(self.root, plan), 2)
        self.check.assert_not_called()
        self.check.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            r.execute(self.root)
        self.assertEqual(r.execute(self.root), 2)
        self.check.assert_called_once()
        self.send.assert_not_called()

    def test_window_dst_no_catchup(self):
        for date in ("2027-03-13", "2027-03-14", "2027-11-06", "2027-11-07"):
            for slot in r.SLOTS:
                now = dt.datetime.fromisoformat(date+"T"+slot).replace(tzinfo=r.CENTRAL)
                stamp = int(now.timestamp()*1000)
                self.assertEqual(r.window(stamp), slot)
                with self.assertRaises(ValueError):
                    r.window(stamp+120000)
        timer = (r.ROOT/"ansible/playbooks/templates/health_round/abbey-health-round.timer.j2").read_text()
        self.assertEqual([s for s in timer.splitlines() if s.startswith("OnCalendar=")],
                         [f"OnCalendar=*-*-* {slot}:00 America/Chicago" for slot in r.SLOTS])
        self.assertIn("Persistent=false", timer)

    def test_targeted_dispatch(self):
        with patch.object(r, "main", return_value=0) as entry, self.assertRaises(SystemExit):
            health_observe.arguments(["refresh", "--host", "edge01", "--check", "dns"])
        entry.assert_called_once_with(r.PLAN[-1:])

    def test_observer_invocation(self):
        with patch.object(subprocess, "Popen") as proc:
            proc.return_value.__enter__.return_value.wait.return_value = 0
            self.assertEqual(REAL_OBSERVE("edge01", "dns"), 0)
        proc.assert_called_once()
        self.assertEqual(proc.call_args.args[0][1:], ["health", "observe", "--host", "edge01", "--check", "dns"])
        self.assertNotIn("SSH_AUTH_SOCK", proc.call_args.kwargs["env"])

    def test_publisher_channel(self):
        import socket
        from threading import Thread
        for response in (b"Health publication accepted\n", b"", b"unexpected"):
            path = str(self.root/"test.sock")
            received = []
            with socket.socket(socket.AF_UNIX) as service:
                service.settimeout(3)
                service.bind(path)
                service.listen(1)

                def accept():
                    with service.accept()[0] as client:
                        received.append(client.recv(128))
                        client.sendall(response)

                worker = Thread(target=accept)
                worker.start()
                with patch.object(r, "SOCKET", path):
                    if response.startswith(b"Health"):
                        REAL_DELIVER(b"synthetic")
                    else:
                        with self.assertRaises(ValueError):
                            REAL_DELIVER(b"synthetic")
                worker.join(5)
                self.assertEqual(received, [b"synthetic"])
            (self.root/"test.sock").unlink()
