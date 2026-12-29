"""Exercise operator boundaries with a disposable checkout and fictional inventory."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

from scripts import health_observe as op, health_verified, health_evidence as store

HOST = "fixture-one"
ARGS = ["observe", "--host", HOST, "--check", "failed-units"]
UNIT = {"id": "h0001", "zone": "UTC"}

# Only the final child uses this in-memory action double. Neither the fixture
# inventory nor the action can reach a managed machine.
CHILD = """
from ansible.plugins.action import ActionBase
from ansible.cli.playbook import main
from datetime import datetime, timezone
import os, sys
def synthetic(self, *args, **kwargs):
    state = os.environ['FIXTURE_OUTCOME']
    if state == 'unreachable':
        return dict(unreachable=True, msg='PRIVATE_LOG')
    if state == 'skip':
        return dict(skipped=True, msg='PRIVATE_LOG')
    if os.environ.get('ABBEY_HEALTH_CHECK') == 'availability':
        if state == 'error':
            return dict(failed=True, msg='PRIVATE_LOG')
        return dict(ping='pong', changed=False)
    lines=[f'fiction{i}.service loaded failed failed PRIVATE_LOG' for i in range(3)] if state == 'problem' else []
    return dict(cmd=['systemctl','--failed','--no-legend','--plain'], changed=False,
                rc=1 if state == 'error' else 0, end=str(datetime.now(timezone.utc).replace(tzinfo=None)),
                stderr='', stdout='\\n'.join(lines), stdout_lines=lines)
ActionBase._execute_module = synthetic
sys.exit(main())
"""


class Operator(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.base = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.home = self.base/"home"
        self.home.mkdir()
        self.root = self.home/".local/state/abbey-health"
        self.root.mkdir(mode=0o700, parents=True)
        self.state = store.slot(self.root, UNIT["id"])
        stack.enter_context(patch.object(store, "ENROLLMENT", self.base/"config/health.yml"))
        self.inventory = self.base/"ansible/inventory/hosts.yml"
        self.inventory.parent.mkdir(parents=True)
        self.inventory.write_text(yaml.safe_dump({"all": {"children": {"fiction": {"hosts": {
            HOST: {"ansible_host": "192.0.2.1", "ansible_user": "fiction"}}}}}}))
        (self.base/"config").mkdir()
        (self.base/"config/health.yml").write_text(yaml.safe_dump({HOST: UNIT}))
        for name in ("tools/bin/abbey", "tools/bin/abbey-health", "tools/lib/project.sh",
                     "ansible/playbooks/health-availability.yml",
                     "ansible/playbooks/lab-check.yml", "scripts/health_callbacks/abbey_units.py",
                     "scripts/health_observe.py", "scripts/health_evidence.py", "scripts/health_consumer.py",
                     "scripts/health_verified.py", "scripts/health_units.py", "scripts/health_snapshot.py"):
            (self.base/name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(op.ROOT/name, self.base/name)
        stack.enter_context(patch.multiple(op, ROOT=self.base, PLAY=self.base/"ansible/playbooks/lab-check.yml",
                                           CALLBACKS=self.base/"scripts/health_callbacks"))
        stack.enter_context(patch.dict(os.environ, HOME=str(self.home)))

    def cli(self, *args):
        return subprocess.run([self.base/"tools/bin/abbey", "health", *args],
                              cwd=self.home, capture_output=True, text=True, timeout=20)

    def test_dispatch_and_restrictions(self):
        self.assertIn("--preflight-only", self.cli("observe", "--help").stdout)
        for args in ([], ["observe"], ARGS[:-2], ARGS+["--host", HOST], ARGS[:-1]+["other"]):
            self.assertEqual(self.cli(*args).returncode, 2)
        if op.socket.gethostname().split(".")[0] == op.CONTROLLER:
            # Actual Rocky dispatch with no task execution and fictional scope.
            result = self.cli(*ARGS, "--preflight-only")
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertFalse((self.state/"intent.json").exists())
        else:
            self.assertIn("Rocky controller required", self.cli(*ARGS, "--preflight-only").stderr)

    def test_target_and_task(self):
        for host in ("", "all", "*", "fiction", "foo:bar", "host,other", "missing", "@list", "-a"):
            with self.assertRaises(op.Rejected):
                op.select(host)
        self.assertEqual(op.select(HOST)[0], {HOST: UNIT})
        op.check_play()
        op.PLAY.write_text(op.PLAY.read_text().replace("Read root filesystem usage",
                           "Read root filesystem usage\n      tags: [health_failed_units]"))
        with self.assertRaises(op.Rejected):
            op.check_play()

    def local_inventory(self, host, transport="local"):
        data = yaml.safe_load(self.inventory.read_text())
        data["all"]["children"]["fiction"]["hosts"] = {
            host: dict(ansible_connection=transport, ansible_user="fiction", ansible_host="192.0.2.1")}
        self.inventory.write_text(yaml.safe_dump(data))

    def test_local_requires_exact_controller_and_account(self):
        self.assertEqual(op.select(HOST)[1]["ansible_connection"], "ssh")
        self.local_inventory(HOST)
        with self.assertRaises(op.Rejected):
            op.select(HOST)
        with patch.object(op, "CONTROLLER", HOST), patch.object(op.os, "geteuid", return_value=1234), \
                patch.object(op.pwd, "getpwuid") as account, patch.object(op.socket, "gethostname") as name:
            name.return_value = HOST
            account.return_value.pw_name = "fiction"
            self.assertEqual(op.select(HOST)[1], {"ansible_connection": "local",
                                                 "ansible_python_interpreter": "/usr/bin/python3"})
            name.return_value = "other"
            with self.assertRaises(op.Rejected):
                op.select(HOST)
            name.return_value = HOST
            with patch.object(op.os, "geteuid", return_value=0), self.assertRaises(op.Rejected):
                op.select(HOST)
            account.return_value.pw_name = "other"
            with self.assertRaises(op.Rejected):
                op.select(HOST)
            account.return_value.pw_name = "fiction"
            self.local_inventory(HOST, "ssh")
            with self.assertRaises(op.Rejected):
                op.select(HOST)

    def test_effective_scope(self):
        hosts = ("hosts (1):\n  "+HOST+"\n")*3
        ok = (0, "", False)
        for outputs in ([ (1, "", True) ], [ok, (0, hosts.replace(HOST,"other"), False)],
                        [ok, (0, hosts+"hosts (2): x", False)],
                        [ok, (0, hosts, False), (0, "extra TAGS: []", False)]):
            with patch.object(op, "invoke", side_effect=outputs) as child:
                with self.assertRaises(op.Rejected):
                    op.preflight(self.home, HOST, {})
                self.assertEqual(child.call_count, len(outputs))

    def run_main(self, host=HOST, check="failed-units"):
        stream = io.StringIO()
        with patch.object(op.socket, "gethostname", return_value=op.CONTROLLER), \
                patch.object(sys, "argv", ["abbey-health", "observe", "--host", host, "--check", check]), \
                contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            code = op.main()
        text = stream.getvalue()
        self.assertNotIn("PRIVATE_LOG", text)
        self.assertNotIn(str(self.base), text)
        return code, text

    @unittest.skipUnless(os.getenv("ABBEY_SYNTHETIC_CONTROLLER") == "1", "isolated Ansible only")
    def test_remote_ping_without_transport(self):
        from scripts.health_callbacks import abbey_units as plugin
        original = op.invoke
        state = store.slot(self.root, UNIT["id"], store.AVAIL)

        def synthetic(args, env, folder):
            if "ABBEY_HEALTH_RUN" not in env:
                self.assertTrue("--list-tasks" in args or "--list-hosts" in args or "-c" in args)
                return original(args, env, folder)
            self.assertEqual(env["ANSIBLE_HOST_KEY_CHECKING"], "True")
            self.assertEqual(env["ANSIBLE_SSH_RETRIES"], "0")
            self.assertIn("StrictHostKeyChecking=yes", env["ANSIBLE_SSH_ARGS"])
            self.assertIn("ConnectionAttempts=1", env["ANSIBLE_SSH_ARGS"])
            inventory = yaml.safe_load((folder/"single.yml").read_text())
            hosts = inventory["all"]["hosts"]
            self.assertEqual(list(hosts), [HOST])
            self.assertEqual(hosts[HOST]["ansible_connection"], "ssh")
            with patch.dict(os.environ, env):
                batch = plugin.Handoff(state)
                batch.accept(HOST, kind, payload, store.now_ms())
                batch.finish(store.now_ms())
            return rc, "PRIVATE_LOG", False

        with patch.object(op, "invoke", side_effect=synthetic):
            for kind, payload, rc, label in (("unreachable", {"msg": "PRIVATE_LOG"}, 4, "Unreachable"),
                                             ("ok", {"changed": False, "ping": "pong"}, 0, "Reachable")):
                code, text = self.run_main(check=store.AVAIL)
                self.assertEqual(code, int(bool(rc)), text)
                self.assertIn(label, text)
                self.assertFalse(self.state.exists())

    def test_exact_ping_scope(self):
        self.assertEqual(op.arguments(ARGS[:-1]+["availability"]), (HOST, False, "availability"))
        path = op.play_for("availability")
        self.assertEqual(op.check_play("availability")[-1], 1)
        original = path.read_text()
        for old, new in (("ping", "command"), ("false", "true"), ("abbey_availability", "other"),
                         ("{}", "{data: fake}"), ("health_availability", "health_failed_units")):
            path.write_text(original.replace(old, new))
            with self.assertRaises(op.Rejected):
                op.check_play("availability")

    @unittest.skipUnless(os.getenv("ABBEY_SYNTHETIC_CONTROLLER") == "1", "isolated Ansible only")
    def test_ping_launch(self):
        original = op.invoke
        state = store.slot(self.root, UNIT["id"], "availability")

        def child(args, env, folder):
            self.assertIn("StrictHostKeyChecking=yes", env["ANSIBLE_SSH_ARGS"])
            self.assertEqual(env["ANSIBLE_SSH_RETRIES"], "0")
            if "ABBEY_HEALTH_RUN" in env:
                self.assertIn("health_availability", args)
                self.assertNotIn("health_failed_units", args)
                self.assertEqual(env["ABBEY_HEALTH_CHECK"], "availability")
                if outcome == "interrupt":
                    raise KeyboardInterrupt
                if outcome == "missing":
                    return 0, "", False
                env["FIXTURE_OUTCOME"] = outcome
                args = [sys.executable, "-c", CHILD, *args[3:]]
            return original(args, env, folder)

        self.local_inventory(HOST)
        with patch.object(op, "CONTROLLER", HOST), patch.object(op.os, "geteuid", return_value=1234), \
                patch.object(op.pwd, "getpwuid") as account, patch.object(op, "invoke", side_effect=child):
            account.return_value.pw_name = "fiction"
            for outcome, rc, status in (("ok", 0, "verified"), ("error", 1, "diagnostic"),
                                        ("skip", 1, "missing"), ("missing", 1, "missing"),
                                        ("interrupt", 130, "missing"), ("ok", 0, "verified")):
                code, output = self.run_main(check="availability")
                self.assertEqual(code, rc, (outcome, output))
                if not rc:
                    self.assertIn("Local check passed", output)
                self.assertEqual(health_verified.current(state)["status"], status)
                self.assertFalse(self.state.exists())

    def test_busy_and_interrupted(self):
        guard = self.state/"observe"
        guard.mkdir(mode=0o700, parents=True)
        self.state.chmod(0o700)
        with op.locked(guard), patch.object(op, "preflight") as check:
            self.assertIn("active", self.run_main()[1])
            check.assert_not_called()
        with patch.object(op, "preflight", return_value=([], {})), \
                patch.object(op, "invoke", side_effect=KeyboardInterrupt):
            self.assertEqual(self.run_main()[0], 130)
        self.assertFalse((self.state/"units.json").exists())

    def test_failed_preflight_withdraws_only_for_real_attempt(self):
        self.state.mkdir(mode=0o700, parents=True)
        previous = self.state / health_verified.FILE
        store.publish(self.state, {}, health_verified.FILE)
        with patch.object(op.socket, "gethostname", return_value=op.CONTROLLER), \
                patch.object(op, "preflight", side_effect=op.Rejected("rejected")):
            for dry in (True, False):
                with self.assertRaises(op.Rejected), contextlib.redirect_stdout(io.StringIO()):
                    op.observe(HOST, dry)
                self.assertEqual(previous.exists(), dry)

    def test_protected_scope_and_publication_failure(self):
        self.state.mkdir(mode=0o700, parents=True)
        with patch.object(op, "preflight", return_value=([], {})), \
                patch.object(op, "invoke") as launch:
            with patch.object(store, "publish", side_effect=OSError("PRIVATE_LOG")):
                self.assertEqual(self.run_main()[0], 1)
            with patch.object(op, "select", return_value=({HOST: dict(UNIT, zone="America/Chicago")}, {})):
                self.assertIn("Conflicting protected scope", self.run_main()[1])
            launch.assert_not_called()

    def test_callback_missing(self):
        if not os.getenv("ABBEY_SYNTHETIC_CONTROLLER"):
            self.skipTest("requires Ansible")
        (op.CALLBACKS/"abbey_units.py").unlink()
        self.assertIn("callback unavailable", self.run_main()[1])
        self.assertFalse((self.state/"intent.json").exists())

    def test_no_false_success(self):
        cases = {"stale": "expired", "invalid": "verification failed",
                 "interrupted": "unpublished", "superseded": "superseded",
                 "missing": "No new evidence"}
        for status, reason in cases.items():
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(op.summary({"status": status}, 0), 1)
            self.assertIn(reason, out.getvalue())
        for status in ("missing_result", "absent", "clock_uncertain"):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(op.summary({"status": "partial", "checks": {"h0001": status}}, 0), 1)

    @unittest.skipUnless(os.getenv("ABBEY_SYNTHETIC_CONTROLLER") == "1", "isolated Ansible only")
    def test_isolated_workflow(self):
        original = op.invoke
        second = "fixture-two"
        members = {HOST: UNIT, second: dict(id="h0002", zone="UTC")}
        store.ENROLLMENT.write_text(yaml.safe_dump(members))
        active = HOST

        def simulate_controller():
            self.local_inventory(active)
            with patch.object(op, "CONTROLLER", active), patch.object(op.os, "geteuid", return_value=1234), \
                    patch.object(op.pwd, "getpwuid") as account:
                account.return_value.pw_name = "fiction"
                return self.run_main(active)

        def child(args, env, folder):
            self.assertIn("StrictHostKeyChecking=yes", env["ANSIBLE_SSH_ARGS"])
            if "ABBEY_HEALTH_RUN" in env:
                self.assertEqual(env["ABBEY_HEALTH_SYSTEM"], members[active]["id"])
                inventory = yaml.safe_load((folder/"single.yml").read_text())
                self.assertEqual(inventory["all"]["hosts"], {active: {
                    "ansible_connection": "local", "ansible_python_interpreter": "/usr/bin/python3"}})
                if outcome == "no_start":
                    return 0, "PRIVATE_LOG", False
                env["FIXTURE_OUTCOME"] = outcome
                args = [sys.executable, "-c", CHILD, *args[3:]]
            return original(args, env, folder)

        with patch.object(op, "invoke", side_effect=child):
            for outcome, expected, reason in (("zero", 0, "0 failed units"),
                                              ("no_start", 1, "No new evidence"),
                                              ("problem", 0, "attention required"),
                                              ("error", 1, "command failed"),
                                              ("skip", 1, "skipped"),
                                              ("unreachable", 1, "unreachable"),
                                              ("zero", 0, "Verified")):
                code, output = simulate_controller()
                self.assertEqual(code, expected, (outcome, output))
                self.assertIn(reason, output)
                handoff = health_verified.current(self.state)
                if expected:
                    self.assertEqual(handoff, {"status": "missing"})
                else:
                    self.assertEqual(handoff["observation"]["value"], 3 if outcome == "problem" else 0)
                    self.assertNotIn("PRIVATE_LOG", json.dumps(handoff))
            first = (self.state/health_verified.FILE).read_bytes()
            active = second
            for outcome, code in (("problem", 0), ("error", 1)):
                self.assertEqual(simulate_controller()[0], code)
                self.assertEqual((self.state/health_verified.FILE).read_bytes(), first)
                rows = health_verified.retained(self.root, ["h0001", "h0002"])
                self.assertEqual(rows[0]["observation"]["value"], 0)
                if code:
                    self.assertEqual(rows[1], {"status": "missing"})
                else:
                    self.assertEqual(rows[1]["observation"]["value"], 3)
        report = (self.state/"units.json").read_text()
        self.assertNotIn(HOST, report)
        self.assertNotIn("PRIVATE_LOG", report)
        self.assertEqual(json.loads(report)["status"], "completed")
        self.assertEqual(list((self.state/"observe").iterdir()), [])
