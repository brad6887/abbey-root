import json
import subprocess
import sys
import unittest

from scripts.health_snapshot import normalize
from scripts.health_units import convert, export, MAX_BYTES

OK = dict(cmd=["systemctl", "--failed", "--no-legend", "--plain"], rc=0,
          failed=False, failed_when_result=False, end="2026-12-27 07:00:00.123456",
          stdout_lines=[], stdout="", stderr="", stderr_lines=[])
LINES = ["alpha.service loaded failed failed Private description",
         "beta.timer loaded failed failed Private schedule"]


def batch(*results):
    return {"expected": {f"private{i}": {"id": f"h{i:04}", "zone": "America/Chicago"}
                         for i in range(len(results))},
            "results": [dict(host=f"private{i}", failed_systemd_units=result)
                        for i, result in enumerate(results)]}


class Units(unittest.TestCase):
    def test_complete_is_not_healthy(self):
        data = batch(OK, dict(OK, stdout_lines=LINES, stdout="\n".join(LINES)))
        result = export(data)
        self.assertTrue(result["complete"])
        self.assertEqual([v["value"] for v in result["records"].values()], [0, 2])
        self.assertEqual(result["source"], "lab-check/failed_systemd_units")

    def test_incomplete(self):
        data = batch(OK, OK, OK, OK)
        data["results"].pop()
        result = export(data)
        self.assertFalse(result["complete"])
        self.assertEqual(result["records"]["h0003"], {"status": "absent"})
        del data["results"][0]["failed_systemd_units"]
        self.assertEqual(export(data)["records"]["h0000"], {"status": "missing_result"})

    def test_no_false_zero(self):
        for result, status in [(dict(OK, rc=1), "command_failed"),
                               (dict(OK, failed=True), "command_failed"),
                               ({"unreachable": True}, "unreachable"),
                               ({"skipped": True}, "skipped"), (None, "missing_result")]:
            report = export(batch(result))
            self.assertFalse(report["complete"])
            expected = {"status": status}
            if status == "command_failed":
                expected["at"] = 1798376400123
            self.assertEqual(report["records"]["h0000"], expected)

    def test_invalid(self):
        for patch in (dict(rc=False), dict(stdout_lines=None), dict(cmd=["other"]),
                      dict(stderr="permission denied"), dict(stdout="warning"),
                      dict(end=None), dict(end="2026-11-01 01:30:00"),
                      dict(end="2026-03-08 02:30:00"), dict(skipped="false"),
                      dict(stdout="error", stdout_lines=["error"]),
                      dict(stdout="\n".join(LINES*2), stdout_lines=LINES*2)):
            with self.assertRaises(ValueError):
                export(batch(dict(OK, **patch)))
        for raw in (b'{"expected":{},"expected":{}}', b'x'*(MAX_BYTES+1)):
            with self.assertRaises(ValueError):
                convert(raw)

    def test_membership(self):
        original = batch(OK, OK)
        for host in ("private0", "extra"):
            data = batch(OK, OK)
            data["results"][1]["host"] = host
            with self.assertRaises(ValueError):
                export(data)
        changed = batch(OK, OK)
        changed["expected"]["private1"]["id"] = "h0080"
        self.assertNotEqual(export(original)["records"].keys(), export(changed)["records"].keys())
        changed["expected"]["private1"]["id"] = "h0000"
        with self.assertRaises(ValueError):
            export(changed)

    def test_time_and_synthetic_projection(self):
        record = export(batch(OK))["records"]["h0000"]
        self.assertEqual(record["at"], 1798376400123)
        # Explicit fixture-only alias. No other checks are inferred.
        item = dict(system="screen", check="units", at=record["at"], value=record["value"])
        for delay in (1, 86400000):
            report = normalize(record["at"]+delay, [item])
            self.assertEqual(report["systems"], {"screen": {"units": {"at": 1798376400123, "value": 0}}})
        with self.assertRaises(ValueError):
            normalize(record["at"]-1, [item])

    def test_cli(self):
        data = batch(dict(OK, stdout_lines=LINES, stdout="\n".join(LINES)),
                     {"unreachable": True, "msg": "secret 192.0.2.1"})
        for valid in (True, False):
            raw = json.dumps(data).encode() if valid else b"private invalid"
            proc = subprocess.run([sys.executable, "-B", "-m", "scripts.health_units"],
                                  input=raw, capture_output=True, timeout=5)
            self.assertEqual(proc.returncode == 0, valid)
            self.assertEqual(proc.stdout.strip(), convert(raw).encode() if valid else b"")
            self.assertNotRegex((proc.stdout+proc.stderr).lower(), b"private|secret|192[.]0|alpha|traceback")
        before = convert(json.dumps(data).encode())
        data["results"].reverse()
        self.assertEqual(before, convert(json.dumps(data).encode()))
