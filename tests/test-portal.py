"""Offline release and relay exercises. No root, installed services or live API."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'ansible/roles/portal/files'))
import activate
import relay
import release

POINT = '10,-20'
FEED = b'{"type":"FeatureCollection","updated":"1970-01-01T00:16:40Z","features":[]}'
HEADERS = {'content-type': 'application/geo+json'}


class Releases(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root/'releases').mkdir()
        self.current = self.root/'current'
        self.calls = []

    def artifact(self, n, corrupt=False):
        rev = str(n)*40
        rid = '1.0.0-'+rev
        files = {'index.html': b'<title>Glass Onion</title><link href="/assets/index-aaaaaaaa.css">'
                               b'<script src="/assets/index-aaaaaaaa.js"></script>',
                 'assets/index-aaaaaaaa.css': b'body{}', 'assets/index-aaaaaaaa.js': b'true',
                 'location.json': json.dumps(dict(name='Example', zip='00000', latitude=n,
                     longitude=-20, timezone='America/Chicago', timeoutMs=5000)).encode()}
        files['release.json'] = release.manifest(files, '1.0.0', rev)
        if corrupt:
            files['assets/index-aaaaaaaa.js'] = b'changed'
        path = self.root/(rid+'.zip')
        with zipfile.ZipFile(path, 'w') as out:
            for k, v in files.items():
                out.writestr(k, v)
        return rid, path, rev, release.digest(path.read_bytes())

    def check(self, files):
        self.assertEqual((self.current/'location.json').read_bytes(), files['location.json'])
        self.calls.append(self.current.resolve().name)

    def run_action(self, *args, check=None):
        with redirect_stdout(io.StringIO()):
            activate.run(self.root, *args, check=check or self.check)

    def test_calendar_pair(self):
        _, archive, rev, _ = self.artifact(1)
        with zipfile.ZipFile(archive) as z:
            files = {n: z.read(n) for n in z.namelist() if n != 'release.json'}
        entry = 'assets/index-aaaaaaaa.js'
        js, css = 'assets/Calendar-abcdefgh.js', 'assets/Calendar-12345678.css'
        files[entry] = b'["assets/Calendar-abcdefgh.js","assets/Calendar-12345678.css"];import(`./Calendar-abcdefgh.js`),__vite__mapDeps([0,1])'
        files.update({js: b'export default 1', css: b'body{}'})
        manifest = release.manifest(files, '1.0.0', rev)
        for omit in ([js], [css], [js, css]):
            with self.assertRaises(ValueError):
                release.manifest({k:v for k,v in files.items() if k not in omit}, '1.0.0', rev)
        for bad in ({entry:b'true'}, {entry:files[entry].replace(b'./Calendar', b'./Other')},
                    {'assets/other.js':b'x'}, {js:b'TEST ALERT'}, {css:b''}):
            with self.assertRaises(ValueError):
                release.manifest({**files, **bad}, '1.0.0', rev)
        with self.assertRaises(ValueError):
            release.validate({**files, js:b'changed', 'release.json':manifest}, '1.0.0-'+rev, rev)

    def test_bad_inputs(self):
        rid, path, rev, checksum = self.artifact(1)
        for args in [(rid, path, rev, '0'*64), (rid, path, '2'*40, checksum),
                     (rid, self.root/'absent', rev, checksum), self.artifact(2, True)]:
            with self.assertRaises(ValueError):
                self.run_action('deploy', *args)
        self.assertFalse(self.current.is_symlink())

    def test_failure_then_interruption(self):
        one, two = self.artifact(1), self.artifact(2)

        def fail(files):
            if self.current.resolve().name == two[0]:
                raise RuntimeError('bad local service')
            self.check(files)

        with self.assertRaises(RuntimeError):
            self.run_action('deploy', *two, check=fail)
        self.assertFalse(self.current.is_symlink())
        self.run_action('deploy', *one)
        with self.assertRaises(RuntimeError):
            self.run_action('deploy', *two, check=fail)
        self.assertEqual(self.calls, [one[0], one[0]])
        activate.switch(self.root, two[0])
        with self.assertRaisesRegex(ValueError, 'interrupted'):
            self.run_action('status')
        self.run_action('recover')
        self.assertEqual(self.current.resolve().name, one[0])

    def test_corrupt_active_can_roll_back(self):
        one, two = self.artifact(1), self.artifact(2)
        self.run_action('deploy', *one)
        self.run_action('deploy', *two)
        (self.current/'index.html').write_text('damage')
        with self.assertRaises(ValueError):
            self.run_action('status')
        self.run_action('rollback', one[0])
        self.assertEqual(self.current.resolve().name, one[0])

    def test_retention_and_rollback(self):
        releases = [self.artifact(n) for n in range(1, 5)]
        for item in releases:
            self.run_action('deploy', *item)
        before = self.current.lstat()
        self.run_action('deploy', *releases[-1])
        self.assertEqual(before.st_ino, self.current.lstat().st_ino)
        self.assertEqual({p.name for p in (self.root/'releases').iterdir()},
                         {r[0] for r in releases[1:]})
        with self.assertRaises(ValueError):
            self.run_action('rollback', releases[0][0])
        self.run_action('rollback', releases[1][0])
        self.assertEqual(release.point((self.current/'location.json').read_bytes()), '2,-20')
        victim = self.root/'releases'/releases[2][0]/'index.html'
        victim.write_text('damage')
        with self.assertRaises(ValueError):
            self.run_action('rollback', releases[2][0])
        self.assertEqual(self.current.resolve().name, releases[1][0])


class Relay(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/'next'
        self.now = 1000
        self.calls = []
        self.reply = (200, dict(HEADERS, age='15', **{'cache-control':'max-age=120'}), FEED)
        self.gate = relay.Gate(self.path, self.request, lambda: self.now)

    def request(self, point):
        self.calls.append(point)
        return self.reply

    def test_shared_gate(self):
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(self.gate.get, [POINT]*8))
        self.assertEqual(results, [(200, FEED, 15, 105)]*8)
        self.assertEqual(self.calls, [POINT])
        self.now += 25
        self.assertEqual(self.gate.get(POINT)[2:], (40, 80))
        self.assertEqual(self.gate.get('11,-20')[0], 429)
        restarted = relay.Gate(self.path, self.request, lambda: self.now)
        self.assertEqual(restarted.get(POINT)[0], 429)
        self.now += 80
        self.reply = (503, {}, b'')
        self.assertEqual(restarted.get(POINT)[0], 503)

    def test_browser_and_timer_phase_offset(self):
        # A 60s upstream gate can outlast the shared representation.
        self.reply = (200, {**HEADERS, 'cache-control':'max-age=30'}, FEED)
        self.assertEqual(self.gate.get(POINT), (200, FEED, 0, 60))
        self.now += 15
        self.assertEqual(self.gate.get(POINT), (200, FEED, 15, 45))
        self.now += 28
        self.assertEqual(self.gate.get(POINT), (429, b'', 0, 17))
        self.assertEqual(self.calls,[POINT])
        self.now += 17
        self.assertEqual(self.gate.get(POINT)[0],200)
        self.assertEqual(self.calls,[POINT,POINT])

    def test_failure_and_throttle(self):
        for code, headers, data, expected in [
            (200, HEADERS, b'{', 502), (200, HEADERS, b'{}', 502),
            (200, dict(HEADERS, age='bad'), FEED, 502), (200, {}, FEED, 502),
            (302, {'location':'https://example.invalid'}, b'', 502),
            (429, {'retry-after':'140'}, b'', 429), (503, {}, b'', 503)]:
            self.now += 200
            self.reply = (code, headers, data)
            result = self.gate.get(POINT)
            self.assertEqual(result[:2], (expected, b''))
            self.assertEqual(result[3], 140 if code == 429 else 60)

    def test_no_reuse(self):
        for directive in ('no-store', 'private', 'no-cache', 'max-age=1'):
            self.now += 120
            payload = json.loads(FEED)
            from datetime import datetime, timezone
            payload['updated'] = datetime.fromtimestamp(self.now, timezone.utc).isoformat()
            self.reply = (200, {**HEADERS, 'cache-control':directive}, json.dumps(payload).encode())
            self.assertEqual(self.gate.get(POINT)[0], 200)
            self.now += 2
            self.assertEqual(self.gate.get(POINT)[0], 429)

    def test_timeout(self):
        with patch('relay.subprocess.run', side_effect=subprocess.TimeoutExpired('dns', 8)):
            self.assertEqual(relay.fetch(POINT), (503, {}, b''))

    def test_fixed_upstream(self):
        with patch('relay.http.client.HTTPSConnection') as conn, redirect_stdout(io.StringIO()):
            conn.return_value.getresponse.return_value.status = 503
            relay.download(POINT)
            conn.assert_called_once_with('api.weather.gov', timeout=6)
            args = conn.return_value.request.call_args
            self.assertEqual(args.args, ('GET', '/alerts/active?point='+POINT))
            self.assertEqual(set(args.kwargs['headers']), {'User-Agent', 'Accept'})


if __name__ == '__main__':
    unittest.main()
