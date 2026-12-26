# commute-contract: 6B
"""Appliance entry point. Application imports are pinned together with this file."""
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
import time
from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from threading import Thread

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import budget
import here
import policy
import service
from acquisition import Limited, Restricted
from policy import require

ROOT = Path('/etc/glass-commute/current')
LEDGER = Path('/var/lib/glass-commute/account.sqlite')
CAPS = dict(daily=75, monthly=1000, daily_units=75, monthly_units=1000, warn_percent=75)


def configuration(root, owner=0):
    root = root.resolve(strict=True)
    files = []
    for name in ('profiles.json', 'routing.json'):
        path = root/name
        require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 65536
                and path.stat().st_uid == owner and path.stat().st_gid == os.getgid()
                and path.stat().st_mode & 0o777 == 0o640)
        files.append(path.read_bytes())
    cfg = policy.validate(json.loads(files[0]))
    data = here.check(cfg, json.loads(files[1]))
    require(all(cfg['budget'][k] <= limit for k, limit in CAPS.items()))
    require(set(data['routes']) == {'1', '2'})
    return cfg, data, hashlib.sha256(b'\0'.join(files)).hexdigest()


def audit(path, cfg):
    require(path.is_file() and not path.is_symlink() and path.stat().st_uid == os.getuid()
            and not path.stat().st_mode & 0o077)
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        require(db.execute('PRAGMA quick_check').fetchall() == [('ok',)])
        (row,) = db.execute('SELECT * FROM counters').fetchall()
        ident, zone, stamp, d, m, du, mu = row
        require(ident == 1 and zone == cfg['budget']['zone'] and 0 <= stamp <= time.time())
        require(0 <= d <= m <= mu and d <= du <= mu and bool(d) == bool(du)
                and bool(m) == bool(mu) == bool(stamp))
        for profile, until in db.execute('SELECT profile, until FROM cooldown'):
            require(profile in (0, 1, 2) and 0 < until <= 10**11)


class Paused(here.Here):
    """Expose validated aliases via Service.read without a transport."""
    live = True
    purpose = None

    def __init__(self, data):
        self.routes = data['routes']

    def acquire(self, *args, **kwargs):
        raise PermissionError()


def serve(api, port=18081):
    with service.LocalServer(api, port) as server:
        if api.provider.purpose == 'routine':
            for ident in api.profiles:
                Thread(target=service.poll, args=(api, ident), daemon=True).start()
        server.serve_forever()


def commission(cfg, adapter, ledger, ident, day, clock=time.time):
    """Only eligibility and departure use the travel day. Charge the wall clock."""
    profile, = [p for p in cfg['profiles'] if p['id'] == ident]
    require(policy.eligible(profile, cfg['holidays'], day))
    now = int(clock())
    times = policy.basis(profile, day, 0)
    require(now < times[0] <= now + 7 * 86400)
    _, interval = policy.schedule(profile, cfg['holidays'], times[0]-1,
                                  cfg['refresh_minutes']*60)
    expires = now + interval
    deadline = time.monotonic() + interval
    # The transient operator cannot carry fixes between independent invocations.
    # Never charge for partial resolution that would exceed the three-call grant.
    if adapter.cost(profile):
        return dict(status='staged-resolution-required')
    fixes = adapter.prepare(profile, None, clock) if adapter.directory else None
    routes = []
    retried = comparison = False
    for attempt in range(3):
        stamp = int(clock())
        require(now <= stamp < min(now+30, times[0]))
        start = time.monotonic()
        if stamp >= expires or start >= deadline:
            return dict(status='expired')
        quota = budget.reserve(ledger, cfg['budget'], stamp, adapter.units,
                               None if attempt else ident, max(900, interval), limits=adapter.products)
        if quota not in ('ok', 'warning'):
            return dict(status=quota)
        try:
            batch = adapter.acquire(profile, times[0], comparison, fixes=fixes, clock=clock)
        except Restricted:
            return dict(status='restricted')
        except Limited as exc:
            delay = exc.args[0]
            budget.pause(ledger, max(stamp+900, int(clock())+delay+1 if delay >= 0 else -delay))
            return dict(status='cooldown')
        except TimeoutError:
            if retried:
                raise
            retried = True
            continue
        expires = min(expires, stamp + batch.lifetime)
        deadline = min(deadline, start + batch.lifetime)
        if not stamp <= clock() < expires or time.monotonic() >= deadline:
            return dict(status='expired')
        if not comparison and not batch:
            return dict(status='no-route')
        routes.extend(batch)
        if not comparison and profile['alternatives']:
            comparison = True
            continue
        result = policy.decide(profile, times, routes)
        if not result:
            return dict(status='no-safe-route')
        advice = {k: result[k] for k in ('route', 'total', 'stop', 'savings')}
        row = dict(status=quota, attempts=attempt+1, advice=advice, simulated=not adapter.live,
                   acquiredAt=now, expiresAt=expires)
        output = here.credited(row)
        if not stamp <= clock() < expires or time.monotonic() >= deadline:
            return dict(status='expired')
        return output
    raise ValueError()


def main(action, *args):
    os.umask(0o077)
    cfg, data, digest = configuration(ROOT.parent / "incoming" if action == "validate" else ROOT)
    if action in ("check", "validate"):
        print(digest, here.fingerprint(cfg, data))
        return
    if action == 'initialize-reconciled':
        budget.initialize(LEDGER, cfg['budget']['zone'])
        return
    if action == 'serve' and os.environ.get('COMMUTE_ACQUIRE') != 'approved':
        return serve(service.Service(cfg, LEDGER, Paused(data)))
    if action == 'serve':
        require(Path('/etc/systemd/system/glass-commute.service.d/90-acquisition.conf').is_file())
    audit(LEDGER, cfg)
    if action == 'audit':
        return
    require(action in ('probe', 'serve'))
    credentials = Path(os.environ['CREDENTIALS_DIRECTORY'])
    approval = json.loads(here.private(credentials/'approval'))
    require(type(approval) is dict and 'application' in approval)
    consent = approval.pop('application')
    require(approval == dict(configuration=digest, release=BASE.name, units=data['units'],
                             purpose=[action, *args]) and type(approval['units']) is int)
    purpose = 'routine' if action == 'serve' else 'probe'
    here.authorize(cfg, data, consent, purpose)
    key = credentials/'here-api-key'
    require(key.is_file() and not key.is_symlink() and key.stat().st_uid == os.getuid()
            and not key.stat().st_mode & 0o077 and 16 <= key.stat().st_size <= 258)
    # Reuse the application's fixed HOME-relative reader, with no secret in env.
    with tempfile.TemporaryDirectory() as home:
        config = Path(home)/'.config'
        config.mkdir()
        (config/'glass-onion').symlink_to(credentials)
        os.environ['HOME'] = home
        if action == 'serve':
            return serve(service.routine(cfg, data, LEDGER, consent))
        adapter = here.Here(cfg, data, here.exchange, authorization=consent, purpose='probe')
        ident, travel = args
        print(json.dumps(commission(cfg, adapter, LEDGER, int(ident), date.fromisoformat(travel))))


if __name__ == '__main__':
    try:
        main(*sys.argv[1:])
    except Exception:
        sys.exit('Commute unavailable. Check release, private files, authority and ledger.')
