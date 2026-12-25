"""Run a real release on disposable, unprivileged loopback listeners. No public API."""
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

BASE = Path(__file__).resolve().parents[1]
FILES = BASE/'ansible/roles/portal/files'
sys.path.insert(0, str(FILES))
import activate
import relay
import release

APP = BASE.parent/'glass-onion/app'
BROWSER = """
const { chromium, firefox } = require('playwright')
;(async () => {
  for (const engine of [chromium, firefox]) {
    const browser = await engine.launch()
    try {
      const page = await browser.newPage({viewport:{width:540,height:960}})
      await page.route('**/*', r => r.request().url().startsWith(process.env.PORTAL + '/')
        ? r.continue() : r.abort())
      await page.goto(process.env.PORTAL)
      await page.locator('.note').filter({hasText:'Offline'}).waitFor()
      await page.locator('.brand').click()
      await page.locator('.alert-link').click()
      await page.locator('.bulletin').filter({hasText:process.env.EXPECT}).waitFor()
      console.log(engine.name(), process.env.EXPECT, 'with forecast offline')
    } finally { await browser.close() }
  }
})().catch(err => {console.error(err);process.exitCode = 1})
"""


def browsers(port, expect):
    libs = APP/'.playwright'
    subprocess.run(['node', '-e', BROWSER], cwd=APP, check=True, env=dict(
        os.environ, PORTAL=f'http://127.0.0.1:{port}', EXPECT=expect,
        PLAYWRIGHT_BROWSERS_PATH=str(libs),
        LD_LIBRARY_PATH=str(libs/'libs/usr/lib/x86_64-linux-gnu')))


def exercise(tmp, nginx, mime, archive, checksum):
    (tmp/'releases').mkdir()
    relay.LOCATION = tmp/'current/location.json'
    requests = []

    def mock(coords):
        requests.append(coords)
        return (200, {'content-type':'application/geo+json', 'age':'9'},
                b'{"updated":"2026-01-01T00:00:00Z","type":"FeatureCollection","features":[]}')

    addr = '127.0.0.1'
    server = relay.ThreadingHTTPServer((addr, 0), relay.Handler)
    server.gate = relay.Gate(tmp/'gate', mock)
    with relay.ThreadingHTTPServer((addr, 0), relay.Handler) as reserve:
        port = reserve.server_port
    config = (FILES/'nginx.conf').read_text().replace('/etc/nginx/mime.types', str(mime))
    config = config.replace('/run/glass-onion', str(tmp)).replace('/srv/glass-onion', str(tmp))
    config = config.replace(':8080;', f':{port};').replace(':18080;', f':{server.server_port};')
    (tmp/'nginx.conf').write_text(config)
    args = [nginx, '-p', str(tmp), '-e', 'stderr', '-c', str(tmp/'nginx.conf')]
    subprocess.run(args+['-t'], check=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def get(path, code, method='GET'):
        conn = http.client.HTTPConnection(addr, port, timeout=4)
        conn.request(method, path)
        result = conn.getresponse()
        result.read()
        conn.close()
        assert result.status == code, (result.status, code)
        return result.headers

    proc = subprocess.Popen(args+['-g', 'daemon off;'])
    try:
        for _ in range(50):
            try:
                get('/api/unknown', 404)
                break
            except ConnectionRefusedError:
                time.sleep(.05)
        rid = archive.stem
        activate.run(tmp, 'deploy', rid, archive, rid.rsplit('-', 1)[1], checksum,
                     check=lambda files: activate.probe(files, port))
        for path in ['/', '/weather', '/location.json', '/release.json']:
            assert 'no-store' in get(path, 200)['Cache-Control']
        for path in (tmp/'current/assets').iterdir():
            assert 'immutable' in get('/assets/'+path.name, 200)['Cache-Control']
        get('/assets/missing.js', 404)
        point = release.point(relay.LOCATION.read_bytes())
        route = relay.ROUTE+point
        get(route, 405, 'POST')
        get(route, 405, 'HEAD')
        get(route+'&area=TX', 400)
        get('/api/nws/active?point=0,0', 400)
        get('/api/nws/active/', 404)
        assert not requests
        assert int(get(route, 200)['Age']) >= 9
        browsers(port, 'No active alerts')
        assert requests == [point]
        server.shutdown()
        server.server_close()
        get(route, 502)
        get('/', 200)
        browsers(port, 'Unavailable')
    finally:
        proc.terminate()
        proc.wait(timeout=5)
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == '__main__':
    binary, mime_file, artifact, sha = sys.argv[1:]
    with tempfile.TemporaryDirectory() as directory:
        exercise(Path(directory), Path(binary).resolve(), Path(mime_file).resolve(),
                 Path(artifact), sha)
