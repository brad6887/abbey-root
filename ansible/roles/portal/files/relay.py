"""One loopback process, one upstream gate. Never log request targets."""
import http.client
import json
import math
import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from release import point

LOCATION = Path('/srv/glass-onion/current/location.json')
ROUTE = '/api/nws/active?point='
LIMIT = 2_000_000


def download(coords):
    # Executed in a short-lived child to bound even the DNS lookup.
    conn = http.client.HTTPSConnection('api.weather.gov', timeout=6)
    conn.request('GET', '/alerts/active?point='+coords, headers={
        'User-Agent': 'GlassOnion/0.1 (household weather display)',
        'Accept': 'application/geo+json',
    })
    res = conn.getresponse()
    print(json.dumps([res.status, {k.lower(): res.headers.get_all(k) for k in res.headers}]),
          flush=True)
    if res.status == 200:
        sys.stdout.buffer.write(res.read(LIMIT+1))


def fetch(coords):
    try:
        result = subprocess.run([sys.executable, '-B', __file__, 'download'],
                                input=coords.encode(), capture_output=True, timeout=8)
        raw = result.stdout
        failed = result.returncode != 0
    except subprocess.TimeoutExpired as exc:
        raw, failed = exc.stdout or b'', True
    line, _, body = raw.partition(b'\n')
    if not line:
        return 503, {}, b''
    code, headers = json.loads(line)
    return (503 if failed else code), {k: ','.join(v) for k, v in headers.items()}, body


def date(value, fallback):
    try:
        return parsedate_to_datetime(value).timestamp()
    except (ValueError, TypeError, OverflowError):
        return fallback


class Gate:
    def __init__(self, path, request=fetch, clock=time.time):
        self.path, self.request, self.clock = path, request, clock
        self.lock = threading.Lock()
        self.until = float(path.read_text()) if path.exists() else 0
        self.cached = None

    def reserve(self, deadline):
        tmp = self.path.with_suffix('.new')
        tmp.write_text(str(deadline))
        tmp.replace(self.path)
        self.until = deadline

    def load(self, coords, start):
        self.cached = None
        self.reserve(start+60)
        code, h, body = self.request(coords)
        now = self.clock()
        retry = h.get('retry-after', '')
        deadline = now+int(retry) if retry.isdecimal() else date(retry, 0)
        policy = h.get('cache-control', '').lower()
        sent = date(h.get('date', ''), start)
        age = h.get('age', '0')
        origin = min(sent, start-int(age)) if age.isdecimal() else start
        limits = {key: int(v) for key, v in re.findall(
            r'(?:^|,)\s*(s-maxage|max-age)\s*=\s*"?(\d+)', policy)}
        ttl = limits.get('s-maxage', limits.get('max-age'))
        expires = origin+ttl if ttl is not None else date(h.get('expires', ''), self.until)
        # No reuse past freshness, even if the upstream gate lasts longer.
        self.reserve(max(self.until, deadline, expires))
        if code != 200:
            return code if 400 <= code <= 599 else 502, b'', now
        if not age.isdecimal() or 'json' not in h.get('content-type', '').lower() or len(body) > LIMIT:
            raise ValueError()
        data = json.loads(body.decode())
        if data['type'] != 'FeatureCollection' or not isinstance(data['features'], list):
            raise ValueError()
        updated = datetime.fromisoformat(data['updated'].replace('Z', '+00:00'))
        if updated.tzinfo is None:
            raise ValueError()
        reply = (200, body, origin)
        if not re.search('no-store|private|no-cache', policy):
            self.cached = coords, reply, expires
        return reply

    def get(self, coords):
        with self.lock:
            now = self.clock()
            if now >= self.until:
                try:
                    reply = self.load(coords, now)
                except (KeyError, ValueError, TypeError, AttributeError, OverflowError, OSError):
                    reply = 502, b'', now
                if reply[0] != 200:
                    self.cached = coords, reply, self.until
            elif self.cached and self.cached[0] == coords and self.cached[2] > now:
                reply = self.cached[1]
            else:
                reply = 429, b'', now
            code, body, origin = reply
            now = self.clock()
            return code, body, max(0, math.ceil(now-origin)), max(1, math.ceil(self.until-now))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        if getattr(self, "relay_ready", False):
            self.send_header("X-Portal-Relay", "1")
        super().end_headers()

    def do_GET(self):
        try:
            coords = point(LOCATION.read_bytes())
        except Exception:
            self.send_error(503)
            return
        self.relay_ready = True
        if self.path != ROUTE+coords:
            self.send_error(400)
            return
        code, body, age, retry = self.server.gate.get(coords)
        self.send_response(code)
        self.send_header('Age', str(age))
        self.send_header('Retry-After', str(retry))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Type', 'application/geo+json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    if sys.argv[1:] == ['download']:
        download(sys.stdin.read())
    else:
        server = ThreadingHTTPServer(('127.0.0.1', 18080), Handler)
        server.gate = Gate(Path('/var/lib/glass-onion-nws/next'))
        server.serve_forever()
