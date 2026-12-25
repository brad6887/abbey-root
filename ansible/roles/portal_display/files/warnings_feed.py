"""Consume only the existing point relay. Never fetch an upstream URL."""
from datetime import datetime
import http.client
import json
from pathlib import Path
import subprocess
import time

EVENTS = {'Tornado Warning', 'Tornado Emergency', 'Severe Thunderstorm Warning',
          'Flash Flood Warning', 'Flash Flood Emergency'}


def stamp(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError()
    return dt.timestamp()


def snapshot(feed, now, allowed, previous):
    updated = stamp(feed['updated'])
    if (feed['type'] != 'FeatureCollection' or not isinstance(feed['features'], list)
            or (feed.get('pagination') or {}).get('next')
            or not 0 <= now-updated <= 180 or updated < previous):
        raise ValueError()
    messages = {}
    for feature in feed['features']:
        p = feature['properties']
        kind = p['messageType']
        if (feature['type'] != 'Feature' or p['status'] != 'Actual' or p['scope'] != 'Public'
                or kind not in ('Alert', 'Update', 'Cancel')):
            raise ValueError()
        key = p['id']
        sent = stamp(p['sent'])
        refs = p['references']
        if (not isinstance(key, str) or not key.strip() or sent > now
                or not isinstance(refs, list) or (kind != 'Alert' and not refs)):
            raise ValueError()
        ids = [ref['identifier'] for ref in refs]
        if any(not isinstance(x, str) or not x.strip() for x in ids):
            raise ValueError()
        end = None
        if kind != 'Cancel':
            if any(not isinstance(p[k], str) or not p[k].strip()
                   for k in ('event', 'areaDesc', 'description', 'senderName')):
                raise ValueError()
            if (p['severity'] not in ('Extreme','Severe','Moderate','Minor','Unknown')
                    or p['urgency'] not in ('Immediate','Expected','Future','Past','Unknown')
                    or p['certainty'] not in ('Observed','Likely','Possible','Unlikely','Unknown')):
                raise ValueError()
            start, expiry = stamp(p['effective']), stamp(p['expires'])
            if expiry <= start:
                raise ValueError()
            if p.get('ends') is not None:
                expiry = min(expiry, stamp(p['ends']))
            if p['event'] in allowed and start <= now < expiry:
                end = expiry
        item = (sent, ids if kind != 'Alert' else [], end)
        if key in messages and messages[key] != item:
            raise ValueError()
        messages[key] = item
    removed = {ref for key, (sent, refs, _) in messages.items() for ref in refs
               if ref != key and ref in messages and messages[ref][0] <= sent}
    return updated, max((end for key, (_, _, end) in messages.items()
                         if end and key not in removed), default=0)


class RelayFailure(ValueError):
    """Only fixed labels and bounded protocol numbers may reach status."""


def relay(point):
    # Loopback alone doesn't authenticate an unprivileged high port.
    conn = http.client.HTTPConnection('127.0.0.1', 18080, timeout=10)
    stage = 'relay connection failed'
    try:
        conn.connect()
        stage = 'relay identity unverified'
        pid = int(subprocess.check_output(['systemctl', 'show', 'glass-onion-nws.service',
                                          '-p', 'MainPID', '--value'], timeout=2))
        if pid <= 1:
            raise ValueError()
        sockets = set()
        for fd in Path(f'/proc/{pid}/fd').iterdir():
            try:
                sockets.add(fd.readlink().name)
            except FileNotFoundError:
                continue
        peer = '0100007F:%04X' % conn.sock.getsockname()[1]
        rows = [line.split() for line in Path('/proc/net/tcp').read_text().splitlines()[1:]]
        if not any(r[1] == '0100007F:46A0' and r[2] == peer and r[3] == '01'
                   and 'socket:['+r[9]+']' in sockets for r in rows):
            raise ValueError()
        stage = 'relay connection failed'
        conn.request('GET', '/api/nws/active?point='+point)
        response = conn.getresponse()
        stage = 'invalid relay marker'
        if response.getheader('X-Portal-Relay') != '1':
            raise ValueError()
        if response.status != 200:
            stage = f'HTTP {response.status}'
            if response.status == 429:
                stage += ' rate limited'
            retry = response.getheader('Retry-After') or ''
            if retry.isascii() and retry.isdigit() and len(retry) <= 6:
                stage += f' retry after {int(retry)}s'
            raise ValueError()
        stage = 'invalid or expired relay age'
        if not 0 <= int(response.getheader('Age')) <= 120:
            raise ValueError()
        stage = 'invalid relay response'
        body = response.read(2000001)
        if len(body) > 2000000:
            raise ValueError()
        return json.loads(body)
    except (OSError, ValueError, TypeError, subprocess.SubprocessError,
            http.client.HTTPException, RecursionError) as exc:
        raise RelayFailure(stage) from exc
    finally:
        conn.close()


def warning(state, point, now, additional, fetch=relay):
    if point and point != state.get('point'):
        state.update(point=point, updated=0, until=0)
    reason = 'invalid location'
    try:
        if not point:
            raise ValueError()
        reason = 'relay connection failed'
        feed = fetch(point)
        reason = 'invalid or stale alert collection'
        if fetch is relay:
            now = time.time()
        updated, until = snapshot(feed, now, EVENTS.union(additional), state['updated'])
        state.pop('provider_error', None)
        state.update(updated=updated, until=until, verified=now, provider='verified')
    except (OSError, ValueError, KeyError, AttributeError, TypeError, OverflowError,
            subprocess.SubprocessError, http.client.HTTPException, RecursionError) as error:
        state['provider_error'] = str(error) if isinstance(error, RelayFailure) else reason
        state['provider'] = 'unverified'
        # A missed delivery while logged out may not become a new stale wake.
        if state.get('control') not in ('awake', 'monitor or DDC unavailable', 'DDC backoff',
                                        'monitor discovery failed', 'DDC communication failed'):
            return False
    return state.get('verified', now) <= now < state.get('until', 0)
