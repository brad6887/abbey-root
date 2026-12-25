"""One loopback process, one upstream gate. Never log request targets."""
import http.client
import json
import math
import re
import subprocess
import sys
import threading
import time
from email.utils import parsedate_to_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from alert_state import InvalidFeed, reduce_alerts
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
    except (ValueError, TypeError, OverflowError, OSError):
        return fallback


def lifetime(headers, start, now, metrics=None):
    """Compute Age origin, permitted reuse, acquisition gate and live delivery cap."""
    age = headers.get('age', '0')
    sent = date(headers.get('date'), None)
    valid = bool(re.fullmatch(r'[0-9]{1,12}', age))
    origin = min(start-int(age) if valid else start, sent if sent is not None else start)
    if 'date' in headers and (sent is None or sent > now + 1):
        valid = False
    policy = headers.get('cache-control', '').lower()
    limits = {}
    restrictions = set()
    reusable = '*' not in headers.get('vary', '')
    for part in policy.split(','):
        key, _, value = part.strip().partition('=')
        key = key.strip()
        if key in ('private', 'no-store', 'no-cache'):
            restrictions.add(key)
            reusable = False
        if key in ('s-maxage', 'max-age'):
            if key in limits or not re.fullmatch(r'[0-9]{1,12}|"[0-9]{1,12}"', value.strip()):
                reusable = False
            else:
                limits[key] = int(value.strip().strip('"'))
    ttl = limits.get('s-maxage', limits.get('max-age'))
    expires = origin+ttl if ttl is not None else None
    if ttl is None and 'expires' in headers:
        absolute = date(headers['expires'], None)
        if absolute is not None:
            expires = origin + (absolute - (sent if sent is not None else start))
        else:
            reusable = False
    retry = headers.get('retry-after', '')
    after = now+int(retry) if re.fullmatch(r'[0-9]{1,12}', retry) else date(retry, 0)
    deadline = max(start+60, after, expires or 0)
    # A malformed or absent lifetime never grants heuristic reuse.
    if expires is not None and expires <= now:
        reusable = False
        # Zero lifetime permits immediate processing, never a cache hit.
        if ttl != 0 or age != '0':
            valid = False
    delivery = expires if reusable and expires is not None else now+8
    if expires is not None and expires > now:
        delivery = min(delivery, expires)
    if metrics is not None:
        metrics.update(http_age_s=math.ceil(now-origin), ttl_s=ttl if ttl is not None else 'unset',
                       policy=','.join(sorted(restrictions)) or 'none',
                       reuse_s=max(0, int(expires-now)) if valid and reusable and expires else 0)
    return origin, expires if reusable else None, deadline, valid, delivery


class Gate:
    def __init__(self, path, request=fetch, clock=time.time):
        self.path, self.request, self.clock = path, request, clock
        self.lock = threading.Lock()
        self.until = float(path.read_text()) if path.exists() else 0
        self.cached = None
        self.point = None
        self.updated = 0
        self.decision = None
        self.browser_due = None
        self.notice = None
        self.last_notice_error = None
        self.notice_pending = False
        self.last_log = {}
        self.metrics = {}

    def reserve(self, deadline):
        tmp = self.path.with_suffix('.new')
        tmp.write_text(str(deadline))
        tmp.replace(self.path)
        self.until = deadline

    def load(self, coords, start):
        self.cached = None
        self.metrics = {}
        self.reserve(start+60)
        code, h, body = self.request(coords)
        now = self.clock()
        origin, expires, deadline, valid, delivery = lifetime(h, start, now, self.metrics)
        self.reserve(deadline)
        if code != 200:
            reason = 'upstream-limit' if code == 429 else 'upstream-error'
            if code == 503 and not h:
                reason = 'connection-failed'
            return (code if 400 <= code <= 599 else 502, b'', now), reason
        if not valid or now < start or now-origin >= 120:
            raise InvalidFeed('http-freshness')
        if 'json' not in h.get('content-type', '').lower() or len(body) > LIMIT:
            raise InvalidFeed('malformed-response')
        try:
            feed = json.loads(body.decode())
        except (ValueError, RecursionError):
            raise InvalidFeed('malformed-response') from None
        updated, deadlines = reduce_alerts(feed, now, self.updated, self.metrics)
        # Only HTTP origin, local receipt and permitted reuse bound this
        # decision. Absolute CAP deadlines and the new-wake cutoff still apply.
        valid_to = min(origin+120, max(now+65, expires or 0))
        self.updated = updated
        self.decision = dict(version=1, acquired=now, origin=origin, updated=updated,
                             valid_to=valid_to, deadlines=deadlines,
                             wake_by=min(valid_to, delivery))
        reply = (200, body, origin)
        if expires is not None and expires > now:
            self.cached = coords, reply, min(expires, valid_to), now
        return reply, 'acquired'

    def get(self, coords, consumer='browser', detail=None):
        with self.lock:
            now = self.clock()
            if coords != self.point:
                self.notice_pending = self.point is not None or self.until > 0
                self.metrics = {}
                self.point, self.updated = coords, 0
                self.cached = self.decision = self.browser_due = None
            display = consumer == 'display'
            decision = self.decision
            available = decision and decision['acquired'] <= now < decision['valid_to']
            # For coincident ticks give the already expected page request a
            # small grace window. No reservations, blocked threads or sleeps.
            due = self.browser_due
            page_expected = due is not None and now <= due+4
            if display and available and (now < self.until or page_expected):
                reply, reason = (200, b'', decision['origin']), 'decision'
            elif display and now >= self.until and page_expected:
                # A non-reusable browser response is due. Never label expired
                # information current while waiting for that acquisition.
                reply, reason = (429, b'', now), 'local-gate'
            elif now >= self.until:
                self.decision = None
                self.browser_due = None
                try:
                    reply, reason = self.load(coords, now)
                except (KeyError, ValueError, TypeError, AttributeError, OverflowError,
                        OSError, RecursionError) as exc:
                    self.metrics['reason'] = (str(exc) if isinstance(exc, InvalidFeed) else
                                              'local-io' if isinstance(exc, OSError) else
                                              'invalid-cap' if 'change_lag_s' in self.metrics else
                                              'malformed-response')
                    reply, reason = (502, b'', now), 'invalid-response'
                if reply[0] != 200:
                    self.notice_pending = True
                    self.cached = coords, reply, self.until, now
                elif self.notice is not None:
                    previous = decision['deadlines'] if decision else {}
                    if self.notice_pending or previous != self.decision['deadlines'] or (
                            not display and self.decision['deadlines']):
                        try:
                            self.notice.write_bytes(b'')
                            self.notice_pending = False
                        except OSError:
                            self.notice_pending = True
                            if self.last_notice_error is None or now-self.last_notice_error >= 900:
                                print('notice unavailable', flush=True)
                                self.last_notice_error = now
            elif self.cached and self.cached[3] <= now < self.cached[2]:
                reply = self.cached[1]
                reason = 'shared' if reply[0] == 200 else 'cached-error'
            else:
                reason = 'expired' if self.cached else 'local-gate'
                reply = 429, b'', now
            code, body, origin = reply
            current = self.clock()
            age = max(0, math.ceil(current-origin))
            retry = max(1, math.ceil(self.until-current))
            if not display:
                self.browser_due = min(self.until+61, max(now+60, current+retry))
            if display and code == 200:
                if not self.decision or not self.decision['acquired'] <= current < self.decision['valid_to']:
                    code, body, reason = 429, b'', 'expired'
                else:
                    body = json.dumps(self.decision, allow_nan=False).encode()
            if detail is not None:
                detail.update(source=reason)
                if reason not in ('local-gate', 'expired'):
                    detail.update(self.metrics)
                if code == 200:
                    detail['acquired'] = self.decision['acquired']
            return code, body, age, retry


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
        consumer = 'display' if self.headers.get('X-Portal-Consumer') == 'display' else 'browser'
        detail = {}
        gate = self.server.gate
        code, body, age, retry = gate.get(coords, consumer, detail)
        source = detail['source']
        with gate.lock:
            previous, logged = gate.last_log.get(consumer, (None, 0))
            now = time.monotonic()
            signature = (source, code, detail.get('reason'))
            if previous != signature or now-logged >= 900:
                fields = ' '.join(f'{k}={v}' for k,v in detail.items() if k != 'source')
                print(f'{consumer} {source} HTTP {code} age={age} retry={retry} {fields}', flush=True)
                gate.last_log[consumer] = signature, now
        self.send_response(code)
        self.send_header('X-Portal-Source', source)
        if 'reason' in detail:
            self.send_header('X-Portal-Reason', detail['reason'])
        if code == 200:
            self.send_header('X-Portal-Acquired', str(detail['acquired']))
        self.send_header('Age', str(age))
        self.send_header('Retry-After', str(retry))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Type', 'application/json' if consumer == 'display'
                         else 'application/geo+json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    if sys.argv[1:] == ['download']:
        download(sys.stdin.read())
    else:
        server = ThreadingHTTPServer(('127.0.0.1', 18080), Handler)
        server.gate = Gate(Path('/var/lib/glass-onion-nws/next'))
        server.gate.notice = server.gate.path.with_name('notice')
        server.serve_forever()
