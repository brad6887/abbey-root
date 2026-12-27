"""Offline release, privacy and proxy contract checks. No secrets or network."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import time
import unittest
from unittest.mock import patch

ROLES = Path(__file__).resolve().parents[1] / 'ansible/roles'
FILES = ROLES / 'portal_calendar/files'
spec = importlib.util.spec_from_file_location('reader_operator', FILES / 'operator.py')
op = importlib.util.module_from_spec(spec)
spec.loader.exec_module(op)


class Calendar(unittest.TestCase):
    def test_operator_import_isolation(self):
        # Without site preloading, operator.py can shadow stdlib operator.
        tasks = (FILES.parent / 'tasks/main.yml').read_text()
        self.assertIn('- /usr/bin/python3\n      - -IB\n      - "{{ calendar_base }}/operator.py"', tasks)
        self.assertIn('/usr/bin/python3 -IB /opt/glass-calendar/operator.py health', tasks)
        result = subprocess.run(['/usr/bin/python3', '-IB', '-S', FILES / 'operator.py'],
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertEqual(result.stderr.strip(),
                         'Calendar check failed. Inspect service state and protected file modes.')

    def test_health(self):
        with patch.object(op.http.client, 'HTTPConnection') as client:
            response = client.return_value.getresponse.return_value
            response.status = 200
            response.getheader.return_value = 'no-store'
            for kind in ('ready', 'stale', 'quota', 'expired', 'access'):
                payload = dict(health=kind, events=['secret'])
                if kind in ('ready', 'stale'):
                    payload['acquired'] = int(time.time()*1000) - 5000
                response.read.return_value = json.dumps(payload)
                with contextlib.redirect_stdout(io.StringIO()) as capture:
                    op.health()
                self.assertEqual(capture.getvalue().split()[0], kind)
                self.assertNotIn('secret', capture.getvalue())
            for data in ({'health': 'secret'}, {'health': 'ready'}, {'health': 'ready', 'acquired': 0}):
                response.read.return_value = json.dumps(data)
                with self.assertRaises(ValueError):
                    op.health()

    def test_proxy(self):
        conf = (ROLES / 'portal/files/nginx.conf').read_text()
        self.assertEqual(conf.count('{'), conf.count('}'))
        self.assertEqual(conf.count('listen '), 1)
        self.assertIn('listen 127.0.0.1:8080;', conf)
        self.assertIn('add_header Cache-Control no-store always;', conf)
        block = conf.split('location = /api/calendar {')[1].split('location = /api/commutes')[0]
        for rule in ('$request_method != GET', '$request_uri != "/api/calendar"',
                     '$http_sec_fetch_site != same-origin', '$http_x_calendar_view != snapshot',
                     'proxy_buffering off;', 'proxy_pass_request_headers off;',
                     'proxy_pass_request_body off;', 'http://unix:/run/glass-calendar.sock:/snapshot;'):
            self.assertIn(rule, block)
        self.assertIn('SocketMode=0600', (FILES / 'glass-calendar-proxy.socket').read_text())

    def test_boundaries(self):
        unit = (FILES / 'glass-calendar.service').read_text()
        self.assertIn('User=glass-calendar', unit)
        self.assertEqual(unit.count('LoadCredential='), 2)
        self.assertIn('RuntimeDirectoryMode=0700', unit)
        self.assertNotIn('LoadCredential=', (FILES / 'glass-calendar-proxy.service').read_text())
        with patch.object(op, 'require'), patch.object(op.subprocess, 'run') as run:
            for invalid in ('../elsewhere', 'x', 'gen-12345678-01/extra'):
                with self.assertRaises(ValueError):
                    op.check(invalid)
            run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
