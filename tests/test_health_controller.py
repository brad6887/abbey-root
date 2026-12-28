"""Opt-in controller smoke test. Local action fixtures only, no managed inventory."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

from scripts.health_evidence import prepare
from scripts.health_consumer import consume

ROOT = Path(__file__).resolve().parents[1]
ACTION = """
from ansible.plugins.action import ActionBase
from datetime import datetime, timezone
from pathlib import Path
import time

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars=None):
        if Path('pause').exists():
            Path('entered').touch()
            time.sleep(30)
        lines = ['synthetic.service loaded failed failed PRIVATE_LABEL'] * (
            task_vars['inventory_hostname'] == 'fixture2')
        return dict(changed=False, cmd=['systemctl','--failed','--no-legend','--plain'],
                    end=str(datetime.now(timezone.utc).replace(tzinfo=None)), rc=0,
                    stdout='\\n'.join(lines), stdout_lines=lines, stderr='')
"""
PLAY = """- name: Check Abbey Root lab health
  hosts: all
  connection: local
  gather_facts: false
  become: false
  tasks:
    - name: Read failed systemd units
      command: /nonexistent-abbey-health-fixture
      register: failed_systemd_units
      changed_when: false
      failed_when: false
    - name: Normal operator output
      ansible.builtin.debug:
        msg: "Synthetic operator summary {{ failed_systemd_units.rc }}"
"""


@unittest.skipUnless(os.environ.get("ABBEY_SYNTHETIC_CONTROLLER") == "1",
                     "opt in to disposable local Ansible fixture")
class Controller(unittest.TestCase):
    def test_controller(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for name in ("scripts/health_callbacks/abbey_units.py",
                         "scripts/health_evidence.py", "scripts/health_units.py", "scripts/health_snapshot.py"):
                (base/name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT/name, base/name)
            actions = base/"actions"
            actions.mkdir()
            (actions/"command.py").write_text(ACTION)
            play = base/"ansible/playbooks/lab-check.yml"
            play.parent.mkdir(parents=True)
            play.write_text(PLAY)
            inventory = base/"fixtures.ini"
            inventory.write_text("fixture1 ansible_connection=local\nfixture2 ansible_connection=local\n")
            cfg = base/"ansible.cfg"
            cfg.write_text("[defaults]\nstdout_callback=default\nretry_files_enabled=False\n")
            state = base/".local/state/abbey-health"
            state.mkdir(parents=True, mode=0o700)
            mapping = state/"expected.json"
            mapping.write_text(json.dumps({f"fixture{i}": dict(id=f"h000{i}", zone="UTC")
                                           for i in (1, 2)}))
            mapping.chmod(0o600)
            marker, data = state/"run.json", state/"units.json"
            env = dict(HOME=tmp, PATH="/usr/bin:/bin", LANG="C.UTF-8",
                       PYTHONPATH=tmp, PYTHONDONTWRITEBYTECODE="1",
                       ANSIBLE_CONFIG=str(cfg), ANSIBLE_ACTION_PLUGINS=str(actions),
                       ANSIBLE_CALLBACK_PLUGINS=str(base/"scripts/health_callbacks"))
            cmd = [shutil.which("ansible-playbook"), "-i", str(inventory),
                   "--limit", "fixture1,fixture2", str(play)]

            def run():
                result = subprocess.run(cmd, cwd=base, env=env, capture_output=True,
                                        text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("PLAY RECAP", result.stdout)
                self.assertEqual(result.stdout.count("Synthetic operator summary 0"), 2)

            run()
            self.assertFalse(marker.exists() or data.exists())
            env["ANSIBLE_CALLBACKS_ENABLED"] = "abbey_units"
            token = prepare(state)
            env["ABBEY_HEALTH_RUN"] = token.run
            run()
            self.assertEqual(consume(state, token)["status"], "verified")
            saved = data.read_bytes()
            report = json.loads(saved)
            self.assertEqual(report["run"], json.loads(marker.read_bytes())["run"])
            self.assertEqual(report["status"], "completed")
            self.assertEqual(report["expected"], ["h0001", "h0002"])
            self.assertEqual([r["value"] for r in report["records"].values()], [0, 1])
            for row in report["records"].values():
                self.assertTrue(report["started"] <= row["at"] <= row["received"]
                                <= report["generated"])
            for path in (marker, data):
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                self.assertNotRegex(path.read_text(), "fixture|PRIVATE_LABEL|systemctl|synthetic.service")
            (base/"pause").touch()
            token = prepare(state)
            env["ABBEY_HEALTH_RUN"] = token.run
            proc = subprocess.Popen(cmd, cwd=base, env=env, start_new_session=True,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                for _ in range(200):
                    if (base/"entered").exists() or proc.poll() is not None:
                        break
                    time.sleep(.05)
                self.assertTrue((base/"entered").exists())
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=10)
            self.assertNotEqual(json.loads(marker.read_bytes())["run"], report["run"])
            self.assertEqual(data.read_bytes(), saved)
            self.assertEqual(consume(state, token)["status"], "interrupted")
            (base/"pause").unlink()
            token = prepare(state)
            env["ABBEY_HEALTH_RUN"] = token.run
            run()
            self.assertEqual(consume(state, token)["status"], "verified")
            restored = json.loads(data.read_bytes())
            self.assertEqual(restored["run"], json.loads(marker.read_bytes())["run"])
            self.assertNotEqual(restored["run"], report["run"])
            self.assertTrue(restored["complete"])
