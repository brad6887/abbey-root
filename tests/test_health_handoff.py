"""Fictional controller events only. No inventory loader or task execution."""
import json
import os
from scripts import health_evidence as evidence
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

try:
    from ansible.executor.task_result import TaskResult
except ModuleNotFoundError as exc:
    if exc.name != "ansible":
        raise
    raise unittest.SkipTest("Requires offline ansible-core 2.18 validation environment")

from scripts.health_callbacks import abbey_units as plugin
from scripts.health_snapshot import normalize

END = 1798376400123
OK = dict(cmd=["systemctl", "--failed", "--no-legend", "--plain"], rc=0,
          end="2026-12-27 07:00:00.123456", stderr="", stdout="", stdout_lines=[],
          invocation={"token": "sensitive"})
PLAY = SimpleNamespace(name="Check Abbey Root lab health")


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.folder = root / ".local/state/abbey-health"
        self.folder.mkdir(parents=True, mode=0o700)
        self.config = self.folder / "expected.json"
        self.out = self.folder / "units.json"
        for target, value in (("Path.home", root), ("now_ms", END+90)):
            mock = patch("scripts.health_callbacks.abbey_units."+target, return_value=value)
            self.addCleanup(mock.stop)
            self.clock = mock.start()
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        self.marker = self.folder / "run.json"
        self.start()

    def start(self, count=1):
        expected = {f"private{i}": dict(id=f"h{i:04}", zone="America/Chicago")
                    for i in range(count)}
        self.config.write_text(json.dumps(expected))
        self.config.chmod(0o600)
        self.cb = plugin.CallbackModule()
        self.cb._display = Mock()
        with patch.object(evidence, "now_ms", return_value=END-20):
            os.environ["ABBEY_HEALTH_RUN"] = evidence.prepare(self.folder).run
        self.clock.return_value = END-10
        self.cb.v2_playbook_on_start(SimpleNamespace(_file_name=plugin.PLAYBOOK))
        self.clock.return_value = END+90
        self.cb.v2_playbook_on_play_start(PLAY)

    def send(self, index=0, kind="ok", data=OK, register=plugin.REGISTER):
        task = SimpleNamespace(register=register, action="ansible.builtin.command",
                               name="Read failed systemd units", no_log=False)
        host = SimpleNamespace(get_name=lambda: f"private{index}")
        event = TaskResult(host, task, data).clean_copy()
        getattr(self.cb, "v2_runner_on_"+kind)(event)

    def finish(self):
        self.cb.v2_playbook_on_stats(None)
        self.cb._display.warning.assert_not_called()
        return json.loads(self.out.read_bytes())

    def rejected(self):
        self.cb.v2_playbook_on_stats(None)
        self.cb._display.warning.assert_called_once_with(
            "Abbey failed-unit export rejected. No new evidence.")

    def test_complete_delayed_projection(self):
        self.start(2)
        self.config.write_text("{}")  # scope already frozen
        self.send()
        lines = ["a.service loaded failed failed sensitive", "b.service loaded failed failed private"]
        self.send(1, data=dict(OK, stdout="\n".join(lines), stdout_lines=lines))
        self.clock.return_value = END+86400000
        report = self.finish()
        self.assertTrue(report["complete"])
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["started"], END-10)
        self.assertEqual(report["expected"], ["h0000", "h0001"])
        self.assertEqual(report["generated"], END+86400000)
        first, second = report["records"].values()
        self.assertEqual(first, dict(at=END, clock="target_wall", received=END+90, status="observed", value=0))
        self.assertEqual(second["value"], 2)
        item = dict(system="screen", check="units", at=first["at"], value=first["value"])
        day = normalize(report["generated"], [item])
        self.assertEqual(day["systems"]["screen"]["units"]["at"], END)
        self.assertEqual(self.out.stat().st_mode & 0o777, 0o600)
        self.assertNotRegex(self.out.read_text(), r"private|sensitive|service|America|systemctl")

    def test_outcomes(self):
        self.start(8)
        self.send(0, data=dict(OK, rc=1))
        self.send(1, "failed", {"failed": True})
        self.send(2, "skipped", {"skipped": True})
        self.send(3, "unreachable", {"msg": "private"})
        self.send(4, "unreachable", {}, register=None)
        self.send(5, register="other")
        self.send(6)
        report = self.finish()
        self.assertFalse(report["complete"])
        self.assertEqual([r["status"] for r in report["records"].values()],
                         ["command_failed", "command_failed", "skipped", "unreachable",
                          "unreachable", "missing_result", "observed", "absent"])

    def test_invalid_batches(self):
        for index, data in [(1, OK), (0, {}), (0, dict(OK, rc=False)),
                            (0, dict(OK, stdout="x"*(plugin.MAX_BYTES+1))),
                            (0, dict(OK, end="2026-12-28 07:00:00"))]:
            self.start()
            self.send(index, data=data)
            self.rejected()
            self.assertFalse(self.out.exists())
        self.start()
        self.send()
        self.send()
        self.rejected()
        self.assertFalse(self.out.exists())

    def test_interruption_failure_recovery(self):
        self.send()
        self.finish()
        previous = self.out.read_bytes()
        self.start()
        self.send(kind="skipped", data={})
        self.assertEqual(self.out.read_bytes(), previous)
        self.assertNotEqual(json.loads(self.marker.read_bytes())["run"], json.loads(previous)["run"])
        self.assertEqual(self.marker.stat().st_mode & 0o777, 0o600)
        with patch.object(plugin.os, "replace", side_effect=OSError("sensitive")):
            self.rejected()
        self.assertEqual(self.out.read_bytes(), previous)
        self.assertEqual(set(self.folder.iterdir()), {self.out, self.config, self.marker, self.folder/"intent.json"})
        self.start()
        self.send(kind="skipped", data={})
        self.assertFalse(self.finish()["complete"])

    def test_scope_protection(self):
        self.assertTrue(self.cb.CALLBACK_NEEDS_ENABLED)
        self.assertEqual(self.cb.CALLBACK_TYPE, "aggregate")
        self.config.chmod(0o644)
        self.cb.v2_playbook_on_start(SimpleNamespace(_file_name=plugin.PLAYBOOK))
        self.rejected()
        self.config.unlink()
        self.config.symlink_to(self.folder / "absent")
        with self.assertRaises(OSError):
            evidence.read_private(self.folder, "expected.json")
        self.folder.chmod(0o755)
        with self.assertRaises(ValueError):
            evidence.read_private(self.folder, "expected.json")

    def test_reproducible_and_isolated(self):
        self.start(2)
        self.send(1)
        self.send(0)
        self.finish()
        initial = json.loads(self.out.read_bytes())
        self.start(2)
        self.send(0)
        self.send(1)
        self.cb.v2_playbook_on_play_start(SimpleNamespace(name="Later play"))
        self.send(1, "unreachable", {})
        self.finish()
        later = json.loads(self.out.read_bytes())
        self.assertNotEqual(initial.pop("run"), later.pop("run"))
        self.assertEqual(later, initial)

    def test_late_finish_cannot_replace_newer_run(self):
        old = self.cb
        self.send()
        self.start()
        self.send()
        self.finish()
        saved = self.out.read_bytes()
        old.v2_playbook_on_stats(None)
        old._display.warning.assert_called_once()
        self.assertEqual(self.out.read_bytes(), saved)

    def test_clock_uncertainty(self):
        self.send(data=dict(OK, end="2026-12-27 06:50:00"))
        record = self.finish()
        self.assertEqual(record["status"], "clock_uncertain")
        self.assertTrue(record["records"]["h0000"]["before_start"])
        self.start()
        self.send()
        self.clock.return_value = END
        self.rejected()
        self.assertEqual(json.loads(self.out.read_bytes()), record)

    def test_unrelated_play_ignored(self):
        self.cb.v2_playbook_on_start(SimpleNamespace(_file_name="other.yml"))
        self.send()
        self.cb.v2_playbook_on_stats(None)
        self.assertFalse(self.out.exists())
