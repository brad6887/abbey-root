"""Appliance-only commissioning. No provider data in the accounting journal."""
from contextlib import closing
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
import re
import sqlite3
import time
from zoneinfo import ZoneInfo

import budget
import here
import locations
import policy
from acquisition import Limited, Restricted, retention
from policy import require, number, fields

# Date evidence is day-level. Provider billing differs from attempted traffic.
HISTORY = {'geocode':(7,7), 'search':(3,3), 'time_aware':(27,16)}
DAY = date(2026,12,26)


def connect(path):
    require(path.is_file() and not path.is_symlink())
    return sqlite3.connect(path.resolve().as_uri()+'?mode=rw',uri=True)


def periods(stamp, now, zone, counters):
    old = datetime.fromtimestamp(stamp,zone).date()
    today = datetime.fromtimestamp(now,zone).date()
    return project(old,today,counters)


def project(old,today,counters):
    day = old == today
    month = (old.year,old.month) == (today.year,today.month)
    return tuple(v if keep else 0 for v,keep in zip(counters,(day,month,day,month)))


def reconcile(path, cfg, now):
    """One explicit import into an empty ledger, including an existing unused one."""
    cap = cfg['budget']
    zone = ZoneInfo(cap['zone'])
    today = datetime.fromtimestamp(now,zone).date()
    require(today >= DAY)
    with closing(connect(path)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        require(budget.inspect_counts(db,cap,now) == (0,0,0,0,0))
        require(not db.execute('SELECT * FROM cooldown').fetchone())
        db.execute('CREATE TABLE phase1(product TEXT PRIMARY KEY, day TEXT, attempts INTEGER, recorded INTEGER) STRICT')
        db.execute('CREATE TABLE sessions(token TEXT PRIMARY KEY, claimed INTEGER) STRICT')
        db.execute('CREATE TABLE IF NOT EXISTS products(product TEXT PRIMARY KEY,daily INTEGER,monthly INTEGER,daily_units INTEGER,monthly_units INTEGER) STRICT')
        require(not db.execute('SELECT * FROM products').fetchone())
        for name,(attempts,recorded) in HISTORY.items():
            db.execute('INSERT INTO phase1 VALUES(?,?,?,?)',(name,DAY.isoformat(),attempts,recorded))
            db.execute('INSERT INTO products VALUES(?,?,?,?,?)',(name,*project(DAY,today,[attempts]*4)))
        totals = project(DAY,today,[sum(v[0] for v in HISTORY.values())]*4)
        db.execute('UPDATE counters SET stamp=?,daily=?,monthly=?,daily_units=?,monthly_units=?',
                   (now if totals[1] else 0,*totals))


def evidence(db):
    require(sorted(db.execute('SELECT * FROM phase1')) ==
            sorted((k,DAY.isoformat(),*v) for k,v in HISTORY.items()))
    db.execute('SELECT token,claimed FROM sessions LIMIT 0')


def balance(path, cfg, now):
    cap = cfg['budget']
    with closing(connect(path)) as db:
        evidence(db)
        stamp,*values = budget.inspect_counts(db,cap,now)
        used = periods(stamp,now,ZoneInfo(cap['zone']),values)
        by_product = {}
        for name,*counts in db.execute('SELECT * FROM products'):
            require(name in budget.PRODUCTS)
            by_product[name]=dict(zip(budget.KEYS,periods(stamp,now,ZoneInfo(cap['zone']),counts)))
        require(all(sum(v[k] for v in by_product.values())==n for k,n in zip(budget.KEYS,used)))
        return dict(products=by_product,used=dict(zip(budget.KEYS,used)),
                    remaining={k:max(0,cap[k]-n) for k,n in zip(budget.KEYS,used)})


def claim(path, token, now):
    require(type(token) is str and re.fullmatch('[0-9a-f]{32}',token))
    with closing(connect(path)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        evidence(db)
        db.execute('INSERT INTO sessions VALUES(?,?)',(token,now))


def diagnostic(product, status, headers, sent, received):
    """Never echo arbitrary provider strings or parameters."""
    result = dict(product=product,http=status if type(status) is int and 100<=status<=599 else None)
    if status == 200:
        result.update(retention(headers, sent, received, routing=product=='time_aware'))
    else:
        result.update(reuseSeconds=0,retention='http-error')
    return result


def staged(cfg, data, path, digest, release, grant, commission, confirm, emit,
           clock=time.time, transport=None, checkpoint=lambda label: None, review=None):
    """One foreground session. No authority is derived from another purpose."""
    checkpoint('grant-schema')
    fields(grant,'configuration release issued expires token profiles geocodes searches resolution routing')
    require('locations' in data and not data['immediate'])
    checkpoint('grant-binding')
    require(grant['configuration']==digest and grant['release']==release)
    checkpoint('profile-selection')
    ids = grant['profiles']
    require(type(ids) is list and 1<=len(ids)<=2 and all(type(i) is int and i in (1,2) for i in ids)
            and len(set(ids))==len(ids))
    start = int(clock())
    checkpoint('grant-lifetime')
    issued = number(grant['issued'],1,start)
    end = number(grant['expires'],start+1,issued+180)
    deadline = time.monotonic()+min(180,end-clock())

    def valid():
        require(start <= clock() < end and time.monotonic() < deadline)

    selected = [next(p for p in cfg['profiles'] if p['id']==i) for i in ids]
    keys = list(dict.fromkeys(k for p in selected for k in
                [p['origin'],*data['routes'][str(p['id'])]['via'],data['routes'][str(p['id'])]['arrival']]))
    directory = data['locations']
    checkpoint('resolution-counts')
    remaining = dict(geocode=number(grant['geocodes'],0,6),search=number(grant['searches'],0,2))
    require(remaining['geocode']==sum('address' in directory[k] for k in keys))
    require(remaining['search']==sum('business' in directory[k] for k in keys))
    if all('position' in v for v in directory.values()):
        require(len(ids)==1 and all('corridors' in r for r in data['routes'].values()))
        require(not any(remaining.values()) and grant['routing'] is not None)
    checkpoint('resolution-consent')
    here.authorize(cfg,data,grant['resolution'],'resolve')
    routing = grant['routing']
    if routing is not None:
        checkpoint('routing-counts')
        fields(routing,'date approval attempts')
        attempts = routing['attempts']
        require(type(attempts) is dict and attempts and set(attempts)<=set(map(str,ids)))
        require(sum(number(v,1,3) for v in attempts.values())<=3)
        checkpoint('departure-date')
        day = date.fromisoformat(routing['date'])
        checkpoint('routing-consent')
        here.authorize(cfg,data,routing['approval'],'probe')
        for profile in selected:
            if str(profile['id']) not in attempts:
                continue
            require(attempts[str(profile['id'])] >= 1+int(profile['alternatives']))
            require(policy.eligible(profile,cfg['holidays'],day))
            require(start < policy.basis(profile,day,0)[0] <= start+7*86400)
    checkpoint("ledger-balance")
    balance(path,cfg,start)
    checkpoint('session-claim')
    claim(path,grant['token'],start)
    limits = data['products']

    def charge(product):
        valid()
        require(remaining[product]>0)
        remaining[product]-=1
        quota=budget.reserve(path,cfg['budget'],int(clock()),limits[product]['units'],
                             product=product,limits=limits)
        if quota not in ('ok','warning'):
            raise locations.Blocked(quota)

    def exchange(product,params):
        valid()
        sent=clock()
        try:
            result=(transport or here.request)(product,params)
        except Exception:
            emit(dict(product=product,http=None,status='transport-failure'))
            raise
        status,headers,_=result
        # Successful routing is evaluated once by the adapter with its actual clocks.
        if product != 'time_aware' or status != 200:
            emit(diagnostic(product,status,headers,sent,clock()))
        valid()
        return result

    def report(match):
        emit(dict(**match,credit=here.credited(dict(advice=True,simulated=False))['credit'],
                  notices=here.NOTICES))

    resolver=locations.Resolver(exchange,report)
    try:
        checkpoint('resolution-confirmation')
        confirm('RESOLVE')
        valid()
        checkpoint('location-resolution')
        for key in keys:
            entry=directory[key]
            fix=resolver.resolve(key,entry,charge,clock)
            if 'address' in entry:
                emit(dict(location=sorted(directory).index(key)+1,match='exact, score >= 0.95',
                          business='confirmed' if 'business' in entry else 'not requested',
                          acquiredAt=fix.acquired,expiresAt=fix.expires,
                          credit=here.credited(dict(advice=True,simulated=False))['credit'],notices=here.NOTICES))
            del fix
        if routing is None:
            return 'resolved'
        for profile in selected:
            ident=profile['id']
            if str(ident) not in attempts:
                continue
            checkpoint('routing-confirmation')
            confirm('ROUTE-'+str(ident))
            valid()
            checkpoint('route-comparison')
            adapter=here.Here(cfg,data,here.exchange,authorization=routing['approval'],purpose='probe')
            adapter.report_retention=lambda decision: emit(dict(product='time_aware',http=200,**decision))
            def report_path(row):
                valid()
                emit(dict(corridor=row,credit=here.credited(dict(advice=True,simulated=False))['credit'],
                          notices=here.NOTICES))
            adapter.report_path=report_path
            if review and ident==2:
                def inspect(numbers, expiry):
                    valid()
                    remaining=min(expiry-clock(),end-clock(),deadline-time.monotonic())
                    if remaining>1:
                        review(numbers,min(8,remaining-1))
                adapter.inspect_numbers=inspect
            adapter.cached_only=True
            adapter.resolver=resolver
            adapter.transport=lambda params:exchange('time_aware',params)
            output=commission(cfg,adapter,path,ident,day,clock,attempts[str(ident)])
            valid()
            if 'result' not in output:
                return output['status']
            if clock() >= output['result']['expiresAt']:
                return 'expired'
            emit(dict(profile=ident,**output))
            del output
        return 'complete'
    except locations.Blocked as exc:
        return exc.args[0]
    except Limited as exc:
        delay=exc.args[0]
        now=int(clock())
        budget.pause(path,max(now+900,now+delay+1 if delay>=0 else -delay))
        return 'cooldown'
    except Restricted:
        return 'restricted'
    except locations.Review:
        return 'review-or-expired'
    except (ConnectionError,TimeoutError):
        return 'unavailable'
    finally:
        with resolver.lock:
            for key in list(resolver.cache):
                resolver.evict(key)
        emit(balance(path,cfg,int(clock())))


def landmark(cap, limits, path, digest, release, grant, confirm, clock=time.time):
    """Fixed public retention diagnostic. No profile, route or provider body input."""
    fields(grant, 'configuration release issued expires token purpose attempts approved')
    require(grant['configuration'] == digest and grant['release'] == release)
    require(grant['purpose'] == 'landmark-v1' and number(grant['attempts'], 1, 1) == 1)
    require(grant['approved'] == ['public-landmarks', 'dedicated-app-and-key', 'entitlement',
                                  'metering', 'http-expiry', 'headers-only', 'one-shot'])
    now = int(clock())
    issued = number(grant['issued'], 1, now)
    end = number(grant['expires'], now+1, issued+30)
    deadline = time.monotonic() + end-clock()

    def valid():
        require(now <= clock() < end and time.monotonic() < deadline)

    claim(path, grant['token'], now)
    confirm('SEND-ONE')
    valid()
    quota = budget.reserve(path, cap, int(clock()), limits['units'],
                           product='time_aware', limits={'time_aware': limits})
    if quota not in ('ok', 'warning'):
        return dict(status=quota)
    valid()
    sent = clock()
    # Stockyards to Water Gardens. Never construct parameters from a grant.
    params = [('transportMode', 'car'), ('origin', '32.79028,-97.34611'),
              ('destination', '32.74778,-97.32667'), ('departureTime', datetime.fromtimestamp(sent, timezone.utc).isoformat()),
              ('avoid[features]', 'tollRoad'), ('alternatives', '0'), ('return', 'summary')]
    try:
        status, headers, _ = here.request('time_aware', params, headers_only=True)
    except Exception:
        return dict(status='transport-failure')
    received = clock()
    if status in (429, 503):
        until = int(received)+900
        for key, value in headers:
            if key.lower() == 'retry-after':
                try:
                    retry = (int(received)+int(value)+1 if value.isdecimal()
                             else int(parsedate_to_datetime(value).timestamp())+1)
                    until = max(until, retry)
                except (ValueError, OverflowError, TypeError):
                    pass
        budget.pause(path, min(until, 10**11))
    result = diagnostic('time_aware', status, headers, sent, received)
    result.update(etagPresent=any(k.lower() == 'etag' for k, _ in headers),
                  status='headers' if status == 200 else 'http-error')
    return result
