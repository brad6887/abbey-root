"""Consume only the existing point relay. Never fetch an upstream URL."""
import http.client
import json
import math
from pathlib import Path
import subprocess
import time

EVENTS = {'Tornado Warning', 'Tornado Emergency', 'Severe Thunderstorm Warning',
          'Flash Flood Warning', 'Flash Flood Emergency'}


def decision(data, now, allowed, previous, holding=False):
    """Only the authenticated relay supplies this reduced local state."""
    if (not isinstance(data, dict) or type(data.get('version')) is not int or data['version'] != 1
            or not isinstance(data.get('deadlines'), dict)):
        raise ValueError()
    acquired, origin, updated, limit = (data[k] for k in ('acquired','origin','updated','valid_to'))
    if (not all(type(v) in (int, float) and math.isfinite(v)
                for v in (acquired, origin, updated, limit))
            or not origin <= acquired <= now < limit <= origin+120
            or not previous <= updated <= acquired):
        raise ValueError()
    wake_by = data['wake_by']
    if not (type(wake_by) in (int,float) and acquired < wake_by <= limit):
        raise ValueError()
    until = 0
    for event, end in data['deadlines'].items():
        if (not isinstance(event, str) or not event.strip() or type(end) not in (int, float)
                or not math.isfinite(end) or end <= acquired):
            raise ValueError()
        if event in allowed and end > now:
            until = max(until, end)
    if until and not holding and now >= wake_by:
        raise ValueError('missed delivery window')
    return updated, until


class RelayFailure(ValueError):
    """Only fixed labels and bounded protocol numbers may reach status."""


def relay(point, info):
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
        conn.request('GET', '/api/nws/active?point='+point, headers={'X-Portal-Consumer':'display'})
        response = conn.getresponse()
        stage = 'invalid relay marker'
        if response.getheader('X-Portal-Relay') != '1':
            raise ValueError()
        source = response.getheader('X-Portal-Source')
        info['source'] = source if source in ('decision','acquired','local-gate','expired',
            'cached-error','invalid-response','connection-failed','upstream-error','upstream-limit') else 'unknown'
        info['http'] = response.status
        reason = response.getheader('X-Portal-Reason')
        if reason in ('collection-timestamp', 'collection-future', 'collection-regression',
                      'collection-structure', 'http-freshness', 'cap-classification',
                      'invalid-cap', 'malformed-response', 'local-io'):
            info['reason'] = reason
        if response.status != 200:
            stage = f'HTTP {response.status}'
            if response.status == 429:
                stage += ' rate limited'
            retry = response.getheader('Retry-After') or ''
            if retry.isascii() and retry.isdigit() and len(retry) <= 6:
                info['retry'] = int(retry)
                stage += f' retry after {int(retry)}s'
            raise ValueError()
        stage = 'invalid or expired relay age'
        age = int(response.getheader('Age'))
        if not 0 <= age <= 120:
            raise ValueError()
        info['age'] = age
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
        state.update(point=point, updated=0, until=0, acquired=0)
    info = {}
    state['relay'] = info
    reason = 'invalid location'
    try:
        if not point:
            raise ValueError()
        reason = 'relay connection failed'
        feed = fetch(point, info) if fetch is relay else fetch(point)
        reason = 'invalid or stale alert collection'
        if fetch is relay:
            now = time.time()
        holding = (state.get('critical', False) and state.get('until', 0) > now
                   and state.get('control') == 'awake')
        updated, until = decision(feed, now, EVENTS.union(additional), state['updated'], holding)
        if feed['acquired'] < state.get('acquired', 0):
            raise ValueError()
        state.pop('provider_error', None)
        state.update(updated=updated, until=until, verified=feed['origin'],
                     acquired=feed['acquired'], provider='verified')
    except (OSError, ValueError, KeyError, AttributeError, TypeError, OverflowError,
            subprocess.SubprocessError, http.client.HTTPException, RecursionError) as error:
        state['provider_error'] = str(error) if isinstance(error, RelayFailure) else reason
        state['provider'] = 'unverified'
        # A missed delivery while logged out may not become a new stale wake.
        if state.get('control') not in ('awake', 'monitor or DDC unavailable', 'DDC backoff',
                                        'monitor discovery failed', 'DDC communication failed'):
            return False
    return state.get('verified', now) <= now < state.get('until', 0)
