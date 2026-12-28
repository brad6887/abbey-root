"""Offline only. Use the sibling application as the release build input."""
from datetime import date, datetime
import hashlib
import importlib.util
import subprocess
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT.parent/'glass-onion'
FILES = ROOT/'ansible/roles/portal_commute/files'
sys.path.insert(0, str(FILES))
import release

spec = importlib.util.spec_from_file_location('commute_operator', FILES/'operator.py')
control = importlib.util.module_from_spec(spec)
spec.loader.exec_module(control)

def fixture():
    # Only for offline tests of uncommitted sources. Never a production build.
    files = {name:(APP/'commute'/name).read_text() for name in release.NAMES}
    return release.assemble('0'*40,files)


BODY = fixture()
REV = json.loads(BODY)[0]
SHA = hashlib.sha256(BODY).hexdigest()
CODE = tempfile.TemporaryDirectory()
release_root = Path(CODE.name)
(release_root/'releases').mkdir()
(release_root/'candidate').write_bytes(BODY)
release.switch(release_root,'deploy',REV,SHA)
sys.path.insert(0,str(release_root/'current'))
import runtime
sys.path.append(str(APP/'commute'))
import here_preview


class Deployment(unittest.TestCase):
    def test_first_boot(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            root = Path(tmp)/'etc'
            root.mkdir()
            (root/'private').mkdir()
            state = Path(tmp)/'state'
            state.mkdir()
            with patch.object(runtime,'ROOT',root/'current'), patch.object(runtime,'LEDGER',state/'ledger'), patch.object(runtime,'serve') as serve:
                runtime.main('serve')
                serve.assert_called_once_with(None)
                self.assertFalse(list(state.iterdir()))
                with patch.dict(os.environ, COMMUTE_ACQUIRE='approved'), self.assertRaises(FileNotFoundError):
                    runtime.main('serve')
                (root/'current').symlink_to('missing')
                with self.assertRaises(ValueError):
                    runtime.main('serve')
                serve.assert_called_once()

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root/'account.sqlite'
        self.cfg, self.data = here_preview.profiles()
        self.exchange = Mock(side_effect=here_preview.simulate)
        self.adapter = runtime.here.Here(self.cfg, self.data, self.exchange)
        self.clock = datetime(2026,12,26,9,tzinfo=runtime.policy.LOCAL).timestamp()
        self.monday = date(2026,12,28)
        runtime.budget.initialize(self.path, 'UTC')

    def probe(self, day=None):
        return runtime.commission(self.cfg,self.adapter,self.path,1,day or self.monday,lambda:self.clock)

    def staged(self, change=None, *, ids=None, transport=None, confirm=None, seed=True, junction=False):
        stage=runtime.commissioning
        data=here_preview.addresses()
        if junction:
            data['locations']['Shared']=dict(atGradeConfirmed=True,address=dict(
                firstStreet='Oak Road',secondStreet='Elm Lane',city='Sampleville',state='ZZ'))
            data['routes']['1']['via'].insert(0,'Shared')
            data['routes']['2']['via']=['Shared']
        for loc in data['locations'].values():
            loc.update(source='independent',retention='authorized-private')
        if seed:
            stage.reconcile(self.path,self.cfg,int(self.clock))
        def consent(purpose):
            return dict(provider='HERE',configuration=runtime.here.fingerprint(self.cfg,data),
                        purpose=purpose,approved=['household','dedicated-app-and-key','entitlement',
                        'metering','visible-credit-and-supplier-link','http-expiry',
                        'address-resolution','product-limits','one-shot'])
        grant=dict(configuration='fixture',release=SHA,issued=int(self.clock),expires=int(self.clock)+150,
                   token='a'*32,profiles=ids or [1,2],geocodes=6 if not ids else 4,
                   searches=1,resolution=consent('resolve'),
                   routing=dict(date=self.monday.isoformat(),attempts={'1':3},approval=consent('probe')))
        if change:
            change(grant)
        self.events=[]
        self.calls=[]
        def simulate(product,params):
            self.calls.append(product)
            if transport:
                return transport(product,params)
            if product=='time_aware':
                return here_preview.simulate(params)
            return here_preview.geocode(product,params,self.clock)
        return stage.staged(self.cfg,data,self.path,'fixture',SHA,grant,runtime.commission,
                            confirm or (lambda _:None),self.events.append,lambda:self.clock,simulate)

    def test_stage_entry(self):
        import time
        from contextlib import ExitStack
        import io
        data=here_preview.addresses()
        for loc in data['locations'].values():
            loc.update(source='independent',retention='authorized-private')
        now=int(time.time())
        runtime.commissioning.reconcile(self.path,self.cfg,now)
        grant=dict(configuration='fixture',release=SHA,issued=now,expires=now+120,
                   token='9'*32,profiles=[1],geocodes=4,searches=1,routing=None,
                   resolution=dict(provider='HERE',configuration=runtime.here.fingerprint(self.cfg,data),
                   purpose='resolve',approved=['household','dedicated-app-and-key','entitlement','metering',
                   'visible-credit-and-supplier-link','http-expiry','address-resolution','product-limits','one-shot']))
        approval=self.root/'approval'
        approval.write_text(json.dumps(grant))
        approval.chmod(0o600)
        key=self.root/'fake'
        with ExitStack() as ctx:
            ctx.enter_context(patch.multiple(runtime,LEDGER=self.path,BASE=Path('/fixture')/SHA))
            ctx.enter_context(patch.object(runtime,'configuration',return_value=(self.cfg,data,'fixture')))
            ctx.enter_context(patch.dict(os.environ,dict(CREDENTIALS_DIRECTORY=str(self.root)),clear=True))
            ctx.enter_context(patch.object(runtime,'COMMISSION_DIRECTORY',self.root))
            ctx.enter_context(patch.object(runtime.here,'appliance_key',return_value=key))
            # This test uses regular files. Real ACL delivery is covered by commute-stage.py.
            ctx.enter_context(patch.object(runtime.here,'delivered',side_effect=runtime.here.private))
            exchange=ctx.enter_context(patch.object(runtime.here,'request',side_effect=here_preview.geocode))
            ctx.enter_context(patch('builtins.input',return_value='RESOLVE'))
            output=ctx.enter_context(patch('sys.stdout',new_callable=io.StringIO))
            with self.assertRaises(FileNotFoundError):
                runtime.main('stage')
            exchange.assert_not_called()
            key.write_text('fictional-commissioning-placeholder')
            key.chmod(0o600)
            runtime.main('stage')
            self.assertEqual(exchange.call_count,5)
            self.assertIn('resolved',output.getvalue())
            self.assertNotIn('placeholder',output.getvalue())
            self.assertNotIn('Sampleville',output.getvalue())

    def test_shared_junction(self):
        def respond(kind,params):
            if kind=='time_aware':
                return here_preview.simulate(params)
            if '&' in dict(params).get('q',''):
                from email.utils import formatdate
                item=dict(address=dict(countryCode='USA',stateCode='ZZ',city='Sampleville',
                                       streets=['Elm Ln','Oak Rd']),resultType='intersection',
                          position=dict(lat=0,lng=21),scoring=dict(queryScore=1))
                return 200,[('Date',formatdate(self.clock,usegmt=True)),here_preview.headers()[1]],json.dumps(dict(items=[item])).encode()
            return here_preview.geocode(kind,params,self.clock)
        self.assertEqual(self.staged(junction=True,transport=respond),'complete')
        self.assertEqual(self.calls.count('geocode'),6)
        self.assertEqual(self.calls.count('time_aware'),2)
        self.assertEqual(sum(e.get('match')=='exact intersection' for e in self.events),1)
        self.assertNotIn('Sampleville',json.dumps(self.events))

    def landmark(self, **changes):
        now=int(self.clock)
        if not hasattr(self, 'seeded'):
            runtime.commissioning.reconcile(self.path,self.cfg,now)
            self.seeded=True
        grant=dict(configuration='fixture',release=SHA,issued=now,expires=now+30,
                   token='a'*32,purpose='landmark-v1',attempts=1,approved=[
                   'public-landmarks','dedicated-app-and-key','entitlement','metering',
                   'http-expiry','headers-only','one-shot'])
        grant.update(changes)
        return runtime.commissioning.landmark(self.cfg['budget'],
            here_preview.addresses()['products']['time_aware'],self.path,'fixture',SHA,
            grant,lambda word:self.assertEqual(word,'SEND-ONE'),lambda:self.clock)

    def test_routing_only_reuse(self):
        from email.utils import formatdate
        stamp=int(self.clock)
        headers=[('Date',formatdate(stamp,usegmt=True))]
        for product,expected in [('time_aware',298),('geocode',0),('search',0)]:
            self.assertEqual(runtime.commissioning.diagnostic(product,200,headers,stamp,stamp+2)['reuseSeconds'],expected)

    def test_landmark_guard_and_replay(self):
        from email.utils import formatdate
        headers=[('Date',formatdate(self.clock,usegmt=True)),('Age','30'),
                 ('Cache-Control','public, max-age=90'),('ETag','forbidden-value')]
        with patch.object(runtime.here,'request',return_value=(200,headers,b'')) as send:
            for change in [dict(attempts=2),dict(attempts=True),dict(expires=int(self.clock)),
                           dict(release='wrong'),dict(configuration='wrong'),dict(purpose='probe'),
                           dict(approved=[]),dict(origin='override')]:
                with self.assertRaises(ValueError):
                    self.landmark(**change)
            send.assert_not_called()
            result=self.landmark()
            self.assertEqual(result['reuseSeconds'],60)
            self.assertTrue(result['etagPresent'])
            self.assertNotIn('forbidden-value',json.dumps(result))
            with self.assertRaises(sqlite3.IntegrityError):
                self.landmark()
            send.assert_called_once()

    def test_landmark_throttle(self):
        with patch.object(runtime.here,'request',return_value=(429,[('Retry-After','1800')],b'')) as send:
            self.assertEqual(self.landmark()['reuseSeconds'],0)
            self.clock+=1000
            self.assertEqual(self.landmark(token='b'*32)['status'],'cooldown')
            send.assert_called_once()

    def test_landmark_failure_no_retry(self):
        with patch.object(runtime.here,'request',side_effect=TimeoutError('private-value')) as send:
            self.assertEqual(self.landmark(),dict(status='transport-failure'))
            send.assert_called_once()
            totals=runtime.commissioning.balance(self.path,self.cfg,int(self.clock))
            self.assertEqual(totals['used']['daily'],38)
            self.assertEqual(totals['products']['time_aware']['daily'],28)

    def test_landmark_exhaustion(self):
        self.cfg['budget']['daily']=37
        with patch.object(runtime.here,'request') as send:
            self.assertEqual(self.landmark()['status'],'exhausted')
            send.assert_not_called()

    def test_phase9a_recovery(self):
        old={name:subprocess.check_output(['git','-C',APP,'show','95bf2ed:commute/'+name],text=True)
             for name in release.NAMES}
        for name in ('runtime.py','commissioning.py'):
            old[name]=subprocess.check_output(['git','-C',ROOT,'show',
                '35b6cff:ansible/roles/portal_commute/files/'+name],text=True)
        payload=json.dumps([REV,old]).encode()
        digest=hashlib.sha256(payload).hexdigest()
        with self.assertRaises(ValueError):
            release.verify(payload,REV,digest)
        self.assertEqual(release.verify(payload,REV,digest,retained=True),old)

    def test_phase8_recovery(self):
        old={name:subprocess.check_output(['git','-C',APP,'show','58591b5:commute/'+name],text=True)
             for name in release.NAMES}
        for name in ('runtime.py','commissioning.py'):
            old[name]=subprocess.check_output(['git','-C',ROOT,'show',
                'ca7b320:ansible/roles/portal_commute/files/'+name],text=True)
        payload=json.dumps([REV,old]).encode()
        digest=hashlib.sha256(payload).hexdigest()
        with self.assertRaises(ValueError):
            release.verify(payload,REV,digest)
        self.assertEqual(release.verify(payload,REV,digest,retained=True),old)

    def test_phase7_recovery(self):
        old={name:subprocess.check_output(['git','-C',APP,'show','db3ef87:commute/'+name],text=True)
             for name in release.NAMES}
        for name in ('runtime.py','commissioning.py'):
            old[name]=subprocess.check_output(['git','-C',ROOT,'show',
                '8a7c0b1:ansible/roles/portal_commute/files/'+name],text=True)
        payload=json.dumps([REV,old]).encode()
        digest=hashlib.sha256(payload).hexdigest()
        with self.assertRaises(ValueError):
            release.verify(payload,REV,digest)
        self.assertEqual(release.verify(payload,REV,digest,retained=True),old)

    def test_stage_both(self):
        self.assertEqual(self.staged(),'complete')
        self.assertEqual(self.calls.count('geocode'),6)
        self.assertEqual(self.calls.count('search'),1)
        self.assertEqual(self.calls.count('time_aware'),2)
        results=[e for e in self.events if 'result' in e]
        self.assertEqual([e['result']['advice']['stop'] for e in results],[300])
        self.assertTrue(all('HERE' in e['credit'] for e in results))
        self.assertEqual(self.events[-1]['remaining']['daily'],29)
        self.assertNotIn('Sampleville',json.dumps(self.events))
        self.assertNotIn(b'Sampleville',self.path.read_bytes())
        with self.assertRaises(sqlite3.IntegrityError):
            self.staged(seed=False)
        self.assertFalse(self.calls)

    def test_select_second(self):
        self.assertEqual(self.staged(lambda g:g['routing'].update(attempts={'2':2})),'complete')
        results=[e for e in self.events if 'result' in e]
        self.assertEqual(results[0]['profile'],2)
        self.assertEqual(results[0]['result']['advice']['stop'],0)
        self.assertIn('typical',results[0]['result']['advice'])
        self.assertTrue(any(e.get('selection')=='road access' for e in self.events))

    def test_staged_budget(self):
        runtime.commissioning.reconcile(self.path,self.cfg,int(self.clock))
        for _ in range(38):
            runtime.budget.reserve(self.path,self.cfg['budget'],int(self.clock),1)
        self.assertEqual(self.staged(seed=False),'exhausted')
        self.assertFalse(self.calls)

    def test_status_filter(self):
        diag=runtime.commissioning.diagnostic('geocode',200,[('Cache-Control','no-store, private-secret'),
            ('Date','sensitive'),('Age','15'),('X-Private','sensitive')],1,2)
        self.assertEqual(diag['reuseSeconds'],0)
        self.assertEqual(diag['age'],15)
        self.assertNotIn('sensitive',str(diag))
        self.assertNotIn('secret',str(diag))

    def test_existing_spend(self):
        runtime.budget.reserve(self.path,self.cfg['budget'],int(self.clock),1)
        prior=self.path.read_bytes()
        with self.assertRaises(ValueError):
            runtime.commissioning.reconcile(self.path,self.cfg,int(self.clock))
        self.assertEqual(prior,self.path.read_bytes())

    def test_resolution_only(self):
        self.assertEqual(self.staged(lambda g:g.update(routing=None)),'resolved')
        self.assertNotIn('time_aware',self.calls)

    def test_grants(self):
        runtime.commissioning.reconcile(self.path,self.cfg,int(self.clock))
        for change in (lambda g:g.update(expires=int(self.clock)),lambda g:g.pop('resolution'),
                       lambda g:g['routing'].update(attempts={'1':2,'2':2}),lambda g:g.update(searches=0),lambda g:g.update(geocodes=7),
                       lambda g:g['routing'].update(approval=g['resolution'])):
            with self.assertRaises(ValueError):
                self.staged(change,seed=False)
            self.assertFalse(self.calls)

    def test_abort(self):
        def abort(prompt):
            if prompt.startswith('ROUTE'):
                raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.staged(confirm=abort)
        self.assertNotIn('time_aware',self.calls)
        with self.assertRaises(sqlite3.IntegrityError):
            self.staged(seed=False)

    def test_restricted_location(self):
        def denied(k,p):
            status,h,b=here_preview.geocode(k,p,self.clock)
            h[-1]=('Cache-Control','no-store')
            return status,h,b
        self.assertEqual(self.staged(transport=denied),'restricted')
        self.assertEqual(self.calls,['geocode'])

    def test_expired_location(self):
        def short(k,p):
            status,h,b=here_preview.geocode(k,p,self.clock)
            h[-1]=('Cache-Control','max-age=3')
            return status,h,b
        def wait(prompt):
            if prompt.startswith('ROUTE'):
                self.clock+=5
        self.assertEqual(self.staged(transport=short,confirm=wait),'review-or-expired')
        self.assertNotIn('time_aware',self.calls)

    def test_offline(self):
        def fail(*_):
            raise TimeoutError('sensitive')
        self.assertEqual(self.staged(transport=fail),'unavailable')
        self.assertNotIn('sensitive',str(self.events))
        self.assertEqual(self.events[-1]['used']['daily_units'],38)

    def test_import(self):
        stage=runtime.commissioning
        now=int(self.clock)
        stage.reconcile(self.path,self.cfg,now)
        with self.assertRaises(ValueError):
            stage.reconcile(self.path,self.cfg,now)
        self.assertEqual(stage.balance(self.path,self.cfg,now)['used']['daily'],37)
        self.assertEqual(stage.balance(self.path,self.cfg,now+86400)['used']['daily'],0)
        self.assertEqual(stage.balance(self.path,self.cfg,now+86400)['used']['monthly_units'],37)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT sum(recorded) FROM phase1').fetchone()[0],26)

    def test_contract_pin(self):
        self.assertEqual(BODY, fixture())
        if subprocess.check_output(['git','-C',APP,'status','--porcelain']):
            with self.assertRaises(ValueError):
                release.build(APP)
        else:
            self.assertEqual(json.loads(release.build(APP))[1],json.loads(BODY)[1])
        for file in ('runtime.py','service.py'):
            rev,files=json.loads(BODY)
            files[file]='# legacy version'
            altered=json.dumps([rev,files]).encode()
            with self.assertRaises(ValueError):
                release.verify(altered,rev,hashlib.sha256(altered).hexdigest())

    def test_address_package(self):
        data = here_preview.addresses()
        api = runtime.service.Service(self.cfg,self.path,runtime.Paused(data))
        self.assertEqual(api.read(1)['alias'],'Alex')
        geo = Mock(side_effect=lambda k,p:here_preview.geocode(k,p,1798462800))
        self.adapter = runtime.here.Here(self.cfg,data,self.exchange,geocoder=geo)
        self.assertEqual(self.probe(),dict(status='staged-resolution-required'))
        geo.assert_not_called()
        self.exchange.assert_not_called()
        api = runtime.service.Service(self.cfg,self.path,self.adapter,lambda:1798462800)
        api.refresh(1)
        self.assertEqual(api.read(1)['advice']['stop'],300)
        self.assertEqual(geo.call_count,5)

    def test_previous_contract_rollback(self):
        old = {name:subprocess.check_output(['git','-C',APP,'show',
            '25b6dd0:commute/'+name],text=True) for name in release.PREVIOUS}
        old['runtime.py']=subprocess.check_output(['git','-C',ROOT,'show',
            '0e49bf5:ansible/roles/portal_commute/files/runtime.py'],text=True)
        payload=json.dumps([REV,old]).encode()
        digest=hashlib.sha256(payload).hexdigest()
        with self.assertRaises(ValueError):
            release.verify(payload,REV,digest)
        self.assertEqual(release.verify(payload,REV,digest,retained=True),old)

    def test_omitted_typical_option_stops_before_comparison(self):
        def legacy(params):
            return here_preview.simulate([(k,v.replace(',typicalDuration','') if k=='return' else v)
                                          for k,v in params])
        self.exchange.side_effect=legacy
        self.assertEqual(self.probe(),dict(status='missing-typical-duration'))
        self.assertEqual(self.exchange.call_count,1)

    def test_weekend(self):
        saved = json.dumps(self.cfg)
        result = self.probe()
        self.assertEqual(result['attempts'],2)
        self.assertEqual(result['status'],'ok')
        self.assertEqual(result['advice'],dict(route='alternative',total=1140,stop=300,savings=360))
        self.assertEqual(result['acquiredAt'],self.clock)
        self.assertGreater(result['expiresAt'],self.clock)
        self.assertEqual(json.dumps(self.cfg),saved)
        self.assertEqual(self.probe()['status'],'cooldown')
        self.assertEqual(self.exchange.call_count,2)
        stamp = dict(self.exchange.call_args.args[0])['departureTime']
        self.assertEqual(stamp,'2026-12-28T13:20:00+00:00')
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('select stamp,daily,monthly_units from counters').fetchone(),
                             (self.clock,2,2))

    def test_restricted_second_leg(self):
        def deny(params):
            status, headers, body = here_preview.simulate(params)
            if self.exchange.call_count == 2:
                headers[-1] = ('Cache-Control','no-store')
            return status, headers, body
        self.exchange.side_effect = deny
        self.assertEqual(self.probe(), {'status':'restricted'})
        self.assertEqual(self.exchange.call_count, 2)

    def test_expired_during_comparison(self):
        def delayed(params):
            status, headers, body = here_preview.simulate(params)
            if self.exchange.call_count == 1:
                headers[-1] = ('Cache-Control','max-age=4')
            else:
                self.clock += 5
            return status, headers, body
        self.exchange.side_effect = delayed
        self.assertEqual(self.probe(), {'status':'expired'})

    def test_budget(self):
        self.cfg['budget']['daily'] = 1
        self.assertEqual(self.probe()['status'],'exhausted')
        self.assertEqual(self.exchange.call_count,1)

    def test_schema(self):
        point = next(iter(self.data['routes']['1']['points'].values()))
        for field,value in [('source','provider'),('retention','unknown'),('access',[91,0])]:
            with patch.dict(point,{field:value}), self.assertRaises(ValueError):
                runtime.here.check(self.cfg,self.data)
        with patch.dict(self.data['routes']['1'],commuter='Private 123'), self.assertRaises(ValueError):
            runtime.here.check(self.cfg,self.data)
        with patch.dict(self.data['routes']['1'],corridor='unapproved'), self.assertRaises(ValueError):
            runtime.here.check(self.cfg,self.data)

    def invoke(self, routine=False, wrong=False, missing=False):
        for r in self.data['routes'].values():
            for point in r['points'].values():
                point.update(source='independent',retention='authorized-private')
        args = ['serve'] if routine else ['probe','1',self.monday.isoformat()]
        grant = dict(provider='HERE',configuration=runtime.here.fingerprint(self.cfg,self.data),
                     purpose='routine' if routine else 'probe',
                     approved=['household','dedicated-app-and-key','entitlement','metering',
                               'visible-credit-and-supplier-link','http-expiry',
                               'scheduled-use' if routine else 'one-shot'])
        if wrong:
            grant['purpose']='probe' if routine else 'routine'
        approval = dict(release=SHA,configuration='fixture',purpose=args,units=1,application=grant)
        if not routine:
            import time
            approval.update(token=('c' if wrong else 'b')*32,expires=int(time.time())+25)
        if not hasattr(self,'seeded'):
            runtime.commissioning.reconcile(self.path,self.cfg,int(self.clock))
            self.seeded=True
        files = {'approval':json.dumps(approval)}
        (self.root/"here-api-key").unlink(missing_ok=True)
        if not missing:
            files['here-api-key']='fictional-test-value'
        for name, text in files.items():
            (self.root/name).write_text(text)
            (self.root/name).chmod(0o600)
        from contextlib import ExitStack
        with ExitStack() as ctx:
            ctx.enter_context(patch.multiple(runtime, LEDGER=self.path, BASE=Path('/fixture')/SHA))
            ctx.enter_context(patch.object(runtime,'configuration',return_value=(self.cfg,self.data,'fixture')))
            ctx.enter_context(patch.dict(os.environ,dict(CREDENTIALS_DIRECTORY=str(self.root),
                COMMUTE_ACQUIRE='approved'),clear=True))
            ctx.enter_context(patch.object(runtime.here,'exchange',self.exchange))
            ctx.enter_context(patch.multiple(runtime, COMMISSION_DIRECTORY=self.root, ROUTINE_DIRECTORY=self.root))
            ctx.enter_context(patch.object(runtime.here,'appliance_key',return_value=self.root/'here-api-key'))
            ctx.enter_context(patch.object(runtime.here,'delivered',side_effect=runtime.here.private))
            serve=ctx.enter_context(patch.object(runtime,'serve'))
            output=ctx.enter_context(patch('builtins.print'))
            if routine:
                original = Path.is_file
                ctx.enter_context(patch.object(Path,'is_file',lambda p:p.name=='90-acquisition.conf' or original(p)))
            else:
                original = runtime.commission
                ctx.enter_context(patch.object(runtime,'commission',lambda *a:original(*a,clock=lambda:self.clock)))
            runtime.main(*args)
            if routine:
                return serve.call_args.args[0]
            return json.loads(output.call_args.args[0])

    def test_probe_credit(self):
        out=self.invoke()
        self.assertIn('HERE',out['credit'])
        self.assertIn('supplier',out['notices'])
        self.assertEqual(out['result']['advice']['stop'],300)
        self.assertNotIn('fictional-test-value',json.dumps(out))

    def test_routine(self):
        api=self.invoke(routine=True)
        api.clock=lambda:1798462800
        self.assertIsNone(api.read(1)['advice'])
        self.exchange.assert_not_called()
        api.refresh(1)
        row=api.read(1)
        self.assertEqual(row['provider'],'here')
        self.assertEqual(row['alias'],'Alex')
        api.clock=lambda:row['expiresAt']
        self.assertIsNone(api.read(1)['advice'])
        self.assertEqual(self.exchange.call_count,2)

    def test_separation(self):
        for routine in (True,False):
            with self.assertRaises(FileNotFoundError):
                # The delivered file is required even when HOME contains a fallback.
                self.invoke(routine,missing=True)
            with self.assertRaises(ValueError):
                self.invoke(routine,wrong=True)
        self.exchange.assert_not_called()

    def test_eligibility(self):
        for day in (date(2026,12,27),date(2027,1,4)):
            with self.assertRaises(ValueError):
                self.probe(day)
        self.cfg['holidays'].append(self.monday.isoformat())
        with self.assertRaises(ValueError):
            self.probe()
        self.exchange.assert_not_called()

    def test_timeout(self):
        def fail(params):
            if self.exchange.call_count==1:
                raise TimeoutError
            return here_preview.simulate(params)
        self.exchange.side_effect = fail
        self.assertEqual(self.probe()['attempts'],3)

    def test_throttle(self):
        self.exchange.side_effect = lambda _: (429,'2000',b'')
        self.assertEqual(self.probe()['status'],'cooldown')
        self.clock += 1000
        self.assertEqual(self.probe()['status'],'cooldown')
        self.assertEqual(self.exchange.call_count,1)

    def test_missing_authority(self):
        for route in self.data["routes"].values():
            for point in route["points"].values():
                point.update(source='independent',retention='authorized-private')
        with patch.object(runtime,'ROOT',self.path), patch.object(runtime,'configuration',return_value=(self.cfg,self.data,'dummy')), \
                patch.object(runtime,'LEDGER',self.path),patch.dict(os.environ,{},clear=True), \
                patch.object(runtime.here,'exchange') as send:
            runtime.commissioning.reconcile(self.path,self.cfg,int(self.clock))
            with self.assertRaises(KeyError):
                runtime.main('probe','1',self.monday.isoformat())
            with patch.object(runtime,'serve') as serve:
                runtime.main('serve')
                api = serve.call_args.args[0]
                self.assertIsNone(api.provider.purpose)
                self.assertEqual(api.read(1)['alias'],'Alex')
                self.assertIsNone(api.read(1)['advice'])
            send.assert_not_called()

    def test_wrong_authority(self):
        for route in self.data['routes'].values():
            for point in route['points'].values():
                point.update(source='independent',retention='authorized-private')
        approval = self.root/'approval'
        approval.write_text(json.dumps(dict(configuration='other', release=SHA, units=1,
            purpose=['probe','1',self.monday.isoformat()],
            approved=['household','credential','licensing','attribution','metering'])))
        approval.chmod(0o600)
        with patch.object(runtime,'configuration',return_value=(self.cfg,self.data,'expected')), \
                patch.object(runtime,'LEDGER',self.path), \
                patch.dict(os.environ,dict(CREDENTIALS_DIRECTORY=str(self.root)),clear=True), \
                patch.object(runtime.here,'exchange') as send:
            runtime.commissioning.reconcile(self.path,self.cfg,int(self.clock))
            with self.assertRaises(ValueError):
                runtime.main('probe','1',self.monday.isoformat())
            send.assert_not_called()

    def test_interrupted_one_shot(self):
        (self.root/'.managed').write_text('Abbey commute v1')
        (self.root/'ledger-created').touch()
        (self.root/'current').mkdir()
        (self.root/'current/commissioning.py').touch()
        token = self.root/'once.json'
        token.write_text('{}')
        token.chmod(0o600)
        factory = tempfile.TemporaryDirectory
        inactive = subprocess.CompletedProcess([],3,stdout=b'inactive')
        with patch.multiple(control,BASE=self.root,PRIVATE=self.root,GATE=self.root/'gate'), \
                patch.object(control.os,'getuid',return_value=0), \
                patch.object(control,'safe'), patch.object(control,'run') as run, patch.object(control,'fingerprint'), \
                patch.object(control.subprocess,'run',return_value=inactive), \
                patch.object(control.tempfile,'TemporaryDirectory',side_effect=lambda **kw:factory(dir=self.root)), \
                patch.object(control,'confirm',side_effect=KeyboardInterrupt):
            before = set(self.root.iterdir())
            with self.assertRaises(KeyboardInterrupt):
                control.command('probe','1',self.monday.isoformat())
            self.assertEqual(set(self.root.iterdir()),before-{token})
            self.assertFalse(any(c.args[0]=='systemd-run' for c in run.call_args_list))

    def test_stage_token_consumed_before_failed_preflight(self):
        path=self.root/'stage.json'
        path.write_text('{}')
        path.chmod(0o600)
        factory=tempfile.TemporaryDirectory
        with patch.object(control,'PRIVATE',self.root), patch.object(control,'safe'), patch.object(
                control.tempfile,'TemporaryDirectory',side_effect=lambda **kw:factory(dir=self.root)), patch.object(
                control,'dispatch',side_effect=KeyboardInterrupt):
            prior=set(self.root.iterdir())
            with self.assertRaises(KeyboardInterrupt):
                control.command('stage')
            self.assertEqual(set(self.root.iterdir()),prior-{path})

    def test_6b_recovery_only(self):
        old={name:subprocess.check_output(['git','-C',APP,'show','b43f300:commute/'+name],text=True)
             for name in release.NAMES}
        old['runtime.py']=subprocess.check_output(['git','-C',ROOT,'show',
            'f117802:ansible/roles/portal_commute/files/runtime.py'],text=True)
        payload=json.dumps([REV,old]).encode()
        digest=hashlib.sha256(payload).hexdigest()
        with self.assertRaises(ValueError):
            release.verify(payload,REV,digest)
        self.assertEqual(release.verify(payload,REV,digest,retained=True),old)

    def test_staged_retry_limit(self):
        def respond(kind,params):
            if kind=='time_aware':
                raise TimeoutError()
            return here_preview.geocode(kind,params,self.clock)
        self.assertEqual(self.staged(transport=respond),'unavailable')
        self.assertEqual(self.calls.count('time_aware'),2)
        self.assertEqual(self.events[-1]['used']['daily'],46)

    def test_mid_session_expiry(self):
        def late(prompt):
            self.clock+=151
        with self.assertRaises(ValueError):
            self.staged(confirm=late)
        self.assertEqual(self.calls,[])

    def test_bad_ledger(self):
        runtime.audit(self.path,self.cfg)
        self.path.write_bytes(b'invalid')
        with self.assertRaises(sqlite3.Error):
            self.probe()
        self.path.unlink()
        with self.assertRaises(sqlite3.Error):
            self.probe()
        self.assertFalse(self.path.exists())
        self.exchange.assert_not_called()

    def test_private_replacement(self):
        (self.root/'.managed').write_text('Abbey commute v1')
        inactive=subprocess.CompletedProcess([],3,stdout=b'inactive')
        before=self.path.read_bytes()
        profiles=self.root/'profiles.json'
        routing=self.root/'routing.json'
        profiles.write_text(json.dumps(self.cfg))
        routing.write_text(json.dumps(self.data))
        profiles.chmod(0o600)
        routing.chmod(0o600)
        def validate(local, action):
            root=self.root/('incoming' if action=='validate' else 'current')
            cfg,data,_=runtime.configuration(root,os.getuid())
            return runtime.here.fingerprint(cfg,data)
        from contextlib import ExitStack
        with ExitStack() as ctx:
            ctx.enter_context(patch.multiple(control,BASE=self.root,ROOT=self.root,
                PRIVATE=self.root,GATE=self.root/'gate'))
            ctx.enter_context(patch.object(control,'safe'))
            ctx.enter_context(patch.object(control,'run'))
            ctx.enter_context(patch.object(control,'fingerprint',side_effect=validate))
            ctx.enter_context(patch.object(control.shutil,'chown'))
            ctx.enter_context(patch.object(control.subprocess,'run',return_value=inactive))
            # Model only the operator identity check. All files belong to this fixture user.
            uid=os.getuid()
            def install():
                with patch.object(control,'os',wraps=os) as system:
                    system.getuid.return_value=0
                    control.command('install')
            install()
            current=self.root/'current'
            first=current.resolve()
            initial=routing.read_bytes()
            routing.write_text(json.dumps(self.data,sort_keys=True,indent=2))
            gate=self.root/'gate'
            gate.write_text('preserved')
            inactive.stdout=b'active'
            install()
            self.assertEqual(current.resolve(),first)
            self.assertEqual(len(list(self.root.glob('cfg-*'))),1)
            self.assertEqual(gate.read_text(),'preserved')
            routing.write_text(json.dumps(here_preview.addresses()))
            with self.assertRaises(ValueError):
                install()
            self.assertEqual(current.resolve(),first)
            inactive.stdout=b'inactive'
            gate.unlink()
            routing.write_text('{}')
            with self.assertRaises(ValueError):
                install()
            self.assertEqual(current.resolve(),first)
            self.data=here_preview.addresses()
            self.data['routes']['1']['commuter']='Pat'
            routing.write_text(json.dumps(self.data))
            install()
            self.assertNotEqual(current.resolve(),first)
            self.assertTrue(first.exists())
            self.assertEqual(runtime.configuration(current,uid)[1]['routes']['1']['commuter'],'Pat')
            routing.write_bytes(initial)
            install()
            self.assertEqual((current/'routing.json').read_bytes(),initial)
            self.assertTrue(first.exists())
        self.assertEqual(before,self.path.read_bytes())

    def test_canonical_output(self):
        for output in (b'',b'a'*64+b' invalid',b'a'*64+b' '+b'b'*64):
            with patch.object(control.subprocess,'run',return_value=Mock(stdout=output)):
                if output.endswith(b'b'):
                    self.assertEqual(control.fingerprint([], 'check'),b'b'*64)
                else:
                    with self.assertRaises(ValueError):
                        control.fingerprint([], 'check')

    def test_configuration(self):
        for name,obj in [('profiles',self.cfg),('routing',self.data)]:
            path=self.root/(name+'.json')
            path.write_text(json.dumps(obj))
            path.chmod(0o640)
        runtime.configuration(self.root,os.getuid())
        path.chmod(0o644)
        with self.assertRaises(ValueError):
            runtime.configuration(self.root,os.getuid())
        path.chmod(0o640)
        path.write_text('{}')
        with self.assertRaises(ValueError):
            runtime.configuration(self.root,os.getuid())

    def test_household_budget_generation(self):
        data = here_preview.addresses()
        self.cfg['budget'].update(daily=100, monthly=2000, daily_units=100, monthly_units=2000)
        data['products']['time_aware'].update({k:self.cfg['budget'][k] for k in runtime.budget.KEYS})
        for profile, departure in zip(self.cfg['profiles'], ('07:30', '07:45')):
            profile['departure'] = departure
            profile['adaptive']['grace_minutes'] = 15

        def validate():
            for name, obj in [('profiles', self.cfg), ('routing', data)]:
                path = self.root/(name+'.json')
                path.write_text(json.dumps(obj))
                path.chmod(0o640)
            return runtime.configuration(self.root, os.getuid())

        cfg, routing, _ = validate()
        self.assertEqual((cfg, routing), (self.cfg, data))
        for key in (*runtime.budget.KEYS, 'warn_percent'):
            self.cfg['budget'][key] += 1
            with self.assertRaises(ValueError):
                validate()
            self.cfg['budget'][key] -= 1
        data['products']['search']['daily'] += 1
        with self.assertRaises(ValueError):
            validate()

    def test_retained_household_bundle(self):
        revision = '480cf0c771617a22db855cd588dffce22cb18128'
        files = {n:subprocess.check_output(['git','-C',APP,'show',revision+':commute/'+n],
                                          text=True) for n in release.NAMES}
        for n in ('runtime.py', 'commissioning.py'):
            files[n] = subprocess.check_output(['git','-C',ROOT,'show',
                '480244c:ansible/roles/portal_commute/files/'+n], text=True)
        body = json.dumps([revision, files], sort_keys=True, separators=(',', ':')).encode()
        digest = hashlib.sha256(body).hexdigest()
        self.assertEqual(digest, 'b8edb5f742eefa2e2486b610f06b8f33a4813c839aab25bbbd1bac06b7f8657e')
        with self.assertRaises(ValueError):
            release.verify(body, revision, digest)
        self.assertEqual(release.verify(body, revision, digest, retained=True), files)
        saved = self.path.read_bytes()
        old = self.root/'releases'/digest
        old.mkdir(parents=True)
        (old/'bundle').write_bytes(body)
        for name, source in files.items():
            (old/name).write_text(source)
        (self.root/'current').symlink_to(old)
        (self.root/'candidate').write_bytes(BODY)
        with patch.object(Path, 'replace', side_effect=OSError):
            with self.assertRaises(OSError):
                release.switch(self.root, 'deploy', REV, SHA)
        self.assertEqual((self.root/'current').resolve(), old)
        self.assertEqual(release.switch(self.root, 'deploy', REV, SHA), 'switch')
        self.assertEqual(release.switch(self.root, 'deploy', REV, SHA), 'unchanged')
        self.assertEqual(release.switch(self.root, 'rollback', revision, digest), 'switch')
        self.assertEqual(self.path.read_bytes(), saved)
        files['service.py'] += '\n# unexpected drift'
        changed = json.dumps([revision, files]).encode()
        with self.assertRaises(ValueError):
            release.verify(changed, revision, hashlib.sha256(changed).hexdigest(), retained=True)

    def test_upgrade_interruption_and_rollback(self):
        self.probe()
        saved=self.path.read_bytes()
        (self.root/'releases').mkdir()
        def switch(mode='deploy',sha=SHA):
            return release.switch(self.root,mode,REV,sha)
        candidate=self.root/'candidate'
        candidate.write_bytes(BODY)
        self.assertEqual(switch(),'switch')
        self.assertEqual(switch(),'unchanged')
        candidate.write_bytes(BODY[:200])
        with self.assertRaises(ValueError):
            switch(sha='0'*64)
        self.assertEqual((self.root/'current').resolve().name,SHA)
        rev,files=json.loads(BODY)
        files['runtime.py']+='\n# isolated revision\n'
        updated=json.dumps([rev,files]).encode()
        candidate.write_bytes(updated)
        self.assertEqual(switch(sha=hashlib.sha256(updated).hexdigest()),'switch')
        self.assertEqual(switch('rollback'),'switch')
        self.assertEqual(self.path.read_bytes(),saved)
        (self.root/'current/service.py').write_bytes(b'drift')
        with self.assertRaises(ValueError):
            switch('rollback')


if __name__=='__main__':
    unittest.main()
