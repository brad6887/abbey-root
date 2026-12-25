"""Two readers, one fake upstream, no production API or monitor access."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import formatdate
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

ROLES = Path(__file__).resolve().parents[1]/'ansible/roles'
sys.path[:0] = [str(ROLES/x/'files') for x in ('portal', 'portal_display')]
import relay
import warnings_feed as display

BASE = 1800000000
POINT = '10,-20'
OBSERVED = [18,78,138,199,259,319,380,440,501,561]


def iso(offset):
    return datetime.fromtimestamp(BASE+offset,timezone.utc).isoformat()


def event(key, at, end, kind='Alert', refs=(), name='Tornado Warning'):
    return dict(type='Feature', properties=dict(
        id=key, event=name, status='Actual', scope='Public', sent=iso(at),
        effective=iso(at), expires=iso(end), areaDesc='fixture', senderName='fixture',
        severity='Extreme', urgency='Immediate', certainty='Observed',
        description='fixture', messageType=kind,
        references=[{'identifier':r} for r in refs]))


class Sharing(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'gate'
        self.reset()

    def reset(self, policy='max-age=10'):
        self.path.unlink(missing_ok=True)
        self.headers = {'content-type':'application/geo+json','cache-control':policy}
        self.calls, self.events = [], []
        self.code, self.now, self.lag = 200, 0, 0
        self.restart()

    def restart(self):
        self.gate = relay.Gate(self.path,self.request,lambda: BASE+self.now)
        self.gate.notice = Mock()

    def request(self, coords):
        self.assertEqual(coords,POINT)
        if self.calls:
            self.assertGreaterEqual(self.now-self.calls[-1],60)
        self.calls.append(self.now)
        return self.code,self.headers,json.dumps(dict(type='FeatureCollection',
            updated=iso(self.now-self.lag), features=self.events)).encode()

    def read(self, at, consumer='browser', status=200, source=None):
        self.now = at
        info = {}
        code, body, age, retry = self.gate.get(POINT,consumer,info)
        self.assertEqual(code,status,(at,consumer,info))
        if source:
            self.assertEqual(info['source'],source)
        if status != 200:
            self.assertEqual(body,b'')
            return retry
        data = json.loads(body)
        if consumer == 'display':
            self.assertNotIn('features', data)
            self.assertEqual(data['acquired'],info['acquired'])
            self.assertEqual(BASE+at-data['origin'],age)
        else:
            self.assertEqual(data['type'],'FeatureCollection')
        return data

    def test_exact_trace(self):
        # Exercise the former raw-response path, then the decision channel.
        for policy in ('max-age=10','no-cache','no-store','private'):
            self.reset(policy)
            missed = []
            for i,at in enumerate(OBSERVED):
                self.read(i*60)
                missed.append(self.read(at,status=429))
            self.assertEqual(missed,[42,42,42,41,41,41,40,40,39,39])
            self.assertEqual(len(self.calls),10)
            self.reset(policy)
            for i,at in enumerate(OBSERVED):
                self.read(i*60)
                decision = self.read(at,'display',source='decision')
                self.assertEqual(decision['acquired'],BASE+i*60)
                self.assertEqual(display.decision(decision,BASE+at,display.EVENTS,0)[1],0)
            self.assertEqual(len(self.calls),10)

    def test_long_runs(self):
        # Actual browser Retry-After and exponential error backoff.
        for policy in ('max-age=10','max-age=30','max-age=120','no-cache','no-store'):
            for offset,step in ((0,60),(18,60),(18,61),(0,61)):
                self.reset(policy)
                due = {'browser':0, 'display':offset}
                hits = {c:[] for c in due}
                total = dict.fromkeys(due,0)
                failures = 0
                while min(due.values()) < 3600:
                    c = min(due,key=due.get)
                    self.now = due[c]
                    total[c] += 1
                    status,body,age,retry = self.gate.get(POINT,c)
                    if status == 200:
                        hits[c].append(self.now)
                        if c == 'display':
                            display.decision(json.loads(body), BASE+self.now, display.EVENTS,0)
                    if c == 'browser':
                        failures = 0 if status == 200 else failures+1
                        due[c] += max(retry,[60,60,120,240,300][min(failures,4)])
                    else:
                        due[c] += step
                self.assertEqual(len(self.calls),30 if '120' in policy else 60)
                for c,t in hits.items():
                    self.assertEqual(len(t),total[c],(policy,c,offset,step))
                    self.assertLessEqual(max(b-a for a,b in zip(t,t[1:])),120 if c=='browser' else step)

    def test_simultaneous(self):
        for i in range(60):
            self.now = i*60
            with ThreadPoolExecutor(2) as pool:
                replies = list(pool.map(lambda c:self.gate.get(POINT,c),['browser','display']))
            self.assertEqual([x[0] for x in replies],[200,200])
        self.assertEqual(len(self.calls),60)

    def test_restarts(self):
        self.reset('no-store')
        self.read(0,'display')
        self.read(18,status=429,source='local-gate')
        self.read(60,'display',source='decision')
        self.read(78)
        self.read(120,'display')
        self.restart()
        self.read(121,'display',429,'local-gate')
        self.read(138)
        self.read(180,'display')
        self.assertEqual(self.calls,[0,78,138])
        self.assertEqual(self.read(181,'display')['acquired'],BASE+138)

    def test_recovery_metrics(self):
        # The page honors Retry-After and backs off after errors. The timer
        # keeps sampling the local decision at its own cadence.
        for failure in ('relay restart', 'upstream limit', 'outage'):
            self.reset('max-age=10')
            browser, timer = [], []
            due, failures = 0, 0
            for t in range(360):
                if t == 10 and failure == 'relay restart':
                    self.restart()
                if failure != 'relay restart':
                    self.code = (429 if failure == 'upstream limit' else 503) if t == 60 else 200
                    if self.code == 429:
                        self.headers['retry-after'] = '140'
                    else:
                        self.headers.pop('retry-after',None)
                if t == due:
                    self.now = t
                    code,_,_,retry = self.gate.get(POINT)
                    if code == 200:
                        browser.append(t)
                    failures = 0 if code == 200 else failures+1
                    due = t+max(retry,[60,60,120,240,300][min(failures,4)])
                if t % 60 == 18:
                    self.now = t
                    code,body,_,_ = self.gate.get(POINT,'display')
                    if code == 200:
                        display.decision(json.loads(body),BASE+t,display.EVENTS,0)
                        timer.append(t)
            expected = {
                'relay restart': ([0,60,120,180,240,300],[0,60,120,180,240,300],[78,138,198,258,318]),
                'upstream limit': ([0,60,200,260,320],[0,200,260,320],[18,258,318]),
                'outage': ([0,60,120,180,240,300],[0,120,180,240,300],[18,138,198,258,318]),
            }
            self.assertEqual((self.calls,browser,timer),expected[failure])

    def test_limits_outage_restart(self):
        self.code = 429
        self.headers['retry-after'] = '140'
        self.assertEqual(self.read(0,status=429,source='upstream-limit'),140)
        self.assertEqual(self.read(18,'display',429,'cached-error'),122)
        self.restart()
        self.read(120,status=429,source='local-gate')
        self.headers.pop('retry-after')
        self.code = 503
        self.read(140,status=503,source='upstream-error')
        self.read(158,'display',503,'cached-error')
        self.code = 200
        self.read(200)
        self.read(218,'display')
        self.assertEqual(self.calls,[0,140,200])

    def test_notice_wake_update_cancel_expiry(self):
        for policy in ('no-store','no-cache','max-age=10','max-age=30'):
            self.reset(policy)
            state = {'control':'sleep requested'}
            def observe(t, want):
                value = self.read(t,'display')
                wake = display.warning(state,POINT,BASE+t,[],lambda _:value)
                self.assertEqual(wake,want)
                state.update(control='awake' if wake else 'sleep requested',critical=wake)
            self.read(0)
            observe(18,False)
            self.events = [event('a',1,300)]
            self.read(60)
            self.assertTrue(self.gate.notice.write_bytes.called)
            observe(61,True)  # fixture dispatch one second after acquisition
            self.assertEqual(61-1,60)
            self.assertEqual(state['acquired'],BASE+60)
            observe(78,True)
            self.events += [event('b',62,400,'Update',['a']), event('c',75,204)]
            self.read(120)
            observe(121,True)
            self.assertEqual(state['until'],BASE+400)
            self.events.append(event('d',130,500,'Cancel',['b']))
            self.read(180)
            observe(181,True)
            self.assertEqual(state['until'],BASE+204)
            observe(205,False)
            self.read(240)
            observe(241,False)
            self.assertEqual(len(self.calls),5)

    def test_no_browser_or_stale_wake(self):
        self.events = [event('a',0,300)]
        d = self.read(0,'display')
        self.assertEqual(display.decision(d,BASE,display.EVENTS,0)[1],BASE+300)
        with self.assertRaises(ValueError):
            display.decision(d,BASE+11,display.EVENTS,0)
        self.read(60,'display')
        self.code = 503
        self.read(120,'display',503)
        self.assertIsNone(self.gate.decision)
        self.assertEqual(self.calls,[0,60,120])

    def test_restart_and_freshness_boundaries(self):
        for policy in ('max-age=10','private','no-cache','no-store'):
            self.reset(policy)
            # Kiosk restarts just before the controller-only gate opens.
            self.read(0,'display')
            self.read(59,status=429)
            self.read(60,'display')
            self.read(119)
            self.read(120,'display')
            self.read(179)
            self.assertEqual(self.calls,[0,119,179])
        self.reset('no-store, max-age=2')
        self.events = [event('a',0,300)]
        self.read(0)
        old = self.read(3,'display')
        fresh_controller = {}
        self.assertFalse(display.warning(fresh_controller,POINT,BASE+3,[],lambda _:old))
        self.assertEqual(fresh_controller['provider'],'unverified')
        self.assertIsNone(self.gate.cached)
        self.assertEqual(self.gate.get('11,-20','display')[0],429)
        self.assertIsNone(self.gate.decision)

    def test_transitions_and_delivery(self):
        # A warning issued just after a refresh reaches a sleeping consumer
        # on the next acquisition plus a modeled one-second path dispatch.
        self.reset('no-store')
        self.read(0)
        state = {'control':'sleep requested'}
        def deliver(t):
            record = self.read(t,'display')
            return display.warning(state,POINT,BASE+t,[],lambda _:record)
        issued = 0.01
        self.events = [event('a',issued,210)]
        self.read(60)
        self.assertTrue(deliver(61))
        self.assertLessEqual(61-issued,61)
        state.update(control='awake',critical=True)
        self.code = 503
        self.read(120,status=503)
        def outage(_):
            raise OSError()
        self.assertTrue(display.warning(state,POINT,BASE+121,[],outage))
        self.assertFalse(display.warning({},POINT,BASE+121,[],outage))
        self.assertEqual(state['provider'],'unverified')
        self.code = 200
        self.events.append(event('b',130,210,'Cancel',['a']))
        self.read(180)
        self.assertFalse(deliver(181))
        self.assertEqual(state['provider'],'verified')
        self.assertEqual(self.calls,[0,60,120,180])
        self.assertEqual(self.gate.notice.write_bytes.call_count,2)

    def test_mixed_classifications(self):
        actual = event('a',0,300)
        other = event('b',0,450,name='Flash Flood Warning')
        cases = [('status',v) for v in ('Test','Exercise','System','Draft')]
        cases += [('scope','Private'),('scope','Restricted'),
                  ('messageType','Ack'),('messageType','Error')]
        for field,value in cases:
            excluded = event('x',0,800)
            excluded['properties'][field] = value
            for items in ([actual], [excluded], [actual,excluded], [excluded,actual],
                          [actual,excluded,other], [other,actual,excluded]):
                with self.subTest(field=field,value=value,count=len(items)):
                    self.reset()
                    self.events = items
                    self.assertEqual(self.read(0)['features'],items)
                    data = self.read(1,'display')
                    expected = {'Tornado Warning':BASE+300} if actual in items else {}
                    if other in items:
                        expected['Flash Flood Warning'] = BASE+450
                    self.assertEqual(data['deadlines'],expected)
                    self.assertEqual(self.gate.notice.write_bytes.call_count,int(bool(expected)))
                    self.assertEqual(display.warning({},POINT,BASE+1,[],lambda _:data),bool(expected))

    def test_only_actual_references_change_warnings(self):
        for kind in ('Cancel','Update'):
            for reverse in (False,True):
                self.reset()
                a = event('a',0,300)
                b = event('b',1,500,kind,['a'])
                b['properties']['status'] = 'Test'
                self.events = [b,a] if reverse else [a,b]
                self.read(2)
                self.assertEqual(self.read(3,'display')['deadlines'],{'Tornado Warning':BASE+300})
                b['properties']['status'] = 'Actual'
                self.read(62)
                expected = {} if kind == 'Cancel' else {'Tornado Warning':BASE+500}
                self.assertEqual(self.read(63,'display')['deadlines'],expected)
                self.assertEqual(self.gate.notice.write_bytes.call_count,2)

    def test_invalid_classification_preserves_prior_delivery(self):
        for field in ('status','scope','messageType'):
            for bad in ('Unknown','',None,[],42,'missing'):
                with self.subTest(field=field,bad=bad):
                    self.reset()
                    self.events = [event('a',0,300)]
                    self.read(0)
                    state = {'control':'awake'}
                    data = self.read(1,'display')
                    self.assertTrue(display.warning(state,POINT,BASE+1,[],lambda _:data))
                    x = event('x',2,500,'Cancel',['a'])
                    props = x['properties']
                    props['status'] = 'Test'
                    if bad == 'missing':
                        del props[field]
                    else:
                        props[field] = bad
                    self.events = [x]
                    self.read(60,status=502,source='invalid-response')
                    self.read(61,'display',502,'cached-error')
                    self.assertIsNone(self.gate.decision)
                    self.assertEqual(self.gate.notice.write_bytes.call_count,1)
                    self.assertTrue(display.warning(state,POINT,BASE+61,[],lambda _:None))
                    self.assertEqual((state['provider'],state['until']),('unverified',BASE+300))
                    self.assertFalse(display.warning({},POINT,BASE+61,[],lambda _:None))

    def test_bad_response_cannot_clear_or_extend(self):
        self.read(0)
        self.events = [event('a',0,300)]
        self.events[0]['properties']['status'] = 'Unknown'
        self.read(60,status=502,source='invalid-response')
        self.assertIsNone(self.gate.decision)
        self.events = []
        self.headers['age'] = '15'
        self.read(120,status=502)
        self.headers = {}
        self.code = 503
        self.read(180,status=503,source='connection-failed')
        self.assertEqual(self.read(201,'display',503,'cached-error'),39)

    def test_display_first_and_browser_reconnect(self):
        for policy in ('max-age=10','max-age=30','no-cache','no-store'):
            for offset in (0,18,59):
                self.reset(policy)
                browser_due = offset
                failures = 0
                successes = []
                for t in range(0,3600,60):
                    self.read(t,'display')
                    if browser_due < t+60:
                        self.now = browser_due
                        status,_,_,retry = self.gate.get(POINT,'browser')
                        if status == 200:
                            successes.append(browser_due)
                            failures = 0
                        else:
                            failures += 1
                        browser_due += max(retry,[60,60,120,240,300][min(failures,4)])
                self.assertGreaterEqual(len(successes),59)
                self.assertLessEqual(successes[0]-offset,60)
                self.assertEqual(max(b-a for a,b in zip(successes,successes[1:])),60)
                self.assertEqual(len(self.calls),60)

    def test_expiry_and_relay_deadline(self):
        self.headers['retry-after'] = formatdate(BASE+95,usegmt=True)
        self.code = 429
        self.assertEqual(self.read(0,status=429),95)
        self.assertEqual(self.read(23,'display',429,'cached-error'),72)
        self.restart()
        self.assertEqual(self.read(94,status=429),1)
        self.reset('max-age=120')
        self.headers['age'] = '20'
        self.lag = 25
        self.read(0)
        self.assertEqual(self.read(99,'display')['origin'],BASE-20)
        self.read(99,source='shared')
        self.read(100,source='acquired')
        self.assertEqual(self.calls,[0,100])

    def test_december_collection_trace(self):
        change = int(datetime.fromisoformat('2026-12-25T16:56:09-06:00').timestamp())
        for age in (36,96,157,217):
            self.lag = age
            at = change+age-BASE
            self.headers['date'] = formatdate(change+age,usegmt=True)
            self.assertEqual(self.read(at)['updated'],iso(change-BASE))
            data = self.read(at+18,'display',source='decision')
            self.assertEqual(data['updated'],change)
            self.assertEqual(data['acquired'],change+age)
            self.assertEqual(display.decision(data,change+age+18,display.EVENTS,change),
                             (change,0))
            self.assertEqual(self.gate.metrics['change_lag_s'],age)
        self.assertEqual(len(self.calls),4)

    def test_unchanged_for_hours(self):
        for hours in (1,24):
            for active in (False,True):
                self.reset('max-age=30')
                end = hours*3600
                if active:
                    self.events = [event('fixed',0,end)]
                with ThreadPoolExecutor(2) as pool:
                    for t in range(0,end,60):
                        self.now = self.lag = t
                        self.headers['date'] = formatdate(BASE+t,usegmt=True)
                        browser,screen = pool.map(lambda c:self.gate.get(POINT,c),
                                                  ['browser','display'])
                        self.assertEqual((browser[0],screen[0]),(200,200))
                        record = json.loads(screen[1])
                        self.assertEqual(record['acquired'],BASE+t)
                        self.assertEqual(display.decision(record,BASE+t,display.EVENTS,BASE),
                                         (BASE,BASE+end if active else 0))
                self.assertEqual(self.calls,list(range(0,end,60)))
                self.assertEqual(display.decision(record,BASE+end,display.EVENTS,BASE),(BASE,0))
                with self.assertRaises(ValueError):
                    display.decision(record,BASE+end+5,display.EVENTS,BASE)

    def test_rejection_diagnostics_and_hold(self):
        for reason,headers,change in [
            ('http-freshness',{'age':'121'},0),
            ('http-freshness',{'date':formatdate(BASE-200,usegmt=True)},0),
            ('http-freshness',{'age':'10','cache-control':'max-age=10'},0),
            ('collection-future',{},61),('collection-regression',{},-1)]:
            self.reset()
            self.events = [event('original',0,300)]
            self.read(0)
            state = {'control':'awake'}
            record = self.read(1,'display')
            self.assertTrue(display.warning(state,POINT,BASE+1,[],lambda _:record))
            self.events = []
            self.headers.update(headers)
            self.lag = 60-change
            self.read(60,status=502,source='invalid-response')
            self.assertIsNone(self.gate.decision)
            detail = {}
            self.now = 78
            self.assertEqual(self.gate.get(POINT,'display',detail)[0],502)
            self.assertEqual((detail['source'],detail['reason']),('cached-error',reason))
            self.assertTrue(display.warning(state,POINT,BASE+78,[],lambda _:None))
            self.assertEqual((state['provider'],state['until']),('unverified',BASE+300))
            self.headers = {'content-type':'application/geo+json'}
            self.lag = 30
            self.read(120)
            data = self.read(121,'display')
            self.assertFalse(display.warning(state,POINT,BASE+121,[],lambda _:data))
            self.assertEqual(state['provider'],'verified')
            self.assertNotIn('reason',self.gate.metrics)

    def test_bounded_failure_labels(self):
        for payload,reason in [
            (b'not-json','malformed-response'),
            (b'{}','collection-structure'),
            (b'{"type":"FeatureCollection","features":[],"updated":"bad"}','collection-timestamp'),
            (json.dumps(dict(type='FeatureCollection',updated=iso(0),features=[
                dict(type='Feature',properties={'status':'private-text'})])).encode(),'cap-classification')]:
            self.reset('private, no-store, max-age=30, extension=private-text')
            self.gate.request = lambda _: (200,self.headers,payload)
            info = {}
            self.assertEqual(self.gate.get(POINT,'browser',info)[0],502)
            self.assertEqual(info['reason'],reason)
            self.assertEqual((info['ttl_s'],info['reuse_s'],info['policy']),(30,0,'no-store,private'))
            self.assertNotIn('private-text',str(info))

    def test_headers_and_collection(self):
        self.headers.update({'age':'5','cache-control':'max-age=100, s-maxage=10'})
        self.read(0)
        self.read(4,source='shared')
        self.read(5,status=429,source='expired')
        self.assertEqual(self.read(18,'display')['origin'],BASE-5)
        self.reset('')
        self.headers.update(date=formatdate(BASE-3,usegmt=True),expires=formatdate(BASE+5,usegmt=True))
        self.read(0)
        self.read(4,source='shared')
        self.read(5,status=429)
        for header in ('age','date'):
            self.reset()
            self.headers[header] = 'invalid'
            self.read(0,status=502,source='invalid-response')
        for policy in ('','max-age=bad','max-age=20, max-age=10'):
            self.reset(policy)
            self.read(0)
            self.read(1,status=429)
        self.reset()
        self.read(0)
        self.lag = 61
        self.read(60,status=502)
        self.lag = 181
        self.read(120,status=502)
        self.lag = -1
        self.read(180,status=502)


if __name__ == '__main__':
    unittest.main()
