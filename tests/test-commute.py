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
            with self.assertRaises(ValueError):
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
        with patch.object(runtime,'configuration',return_value=(self.cfg,self.data,'dummy')), \
                patch.object(runtime,'LEDGER',self.path),patch.dict(os.environ,{},clear=True), \
                patch.object(runtime.here,'exchange') as send:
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
            with self.assertRaises(ValueError):
                runtime.main('probe','1',self.monday.isoformat())
            send.assert_not_called()

    def test_interrupted_one_shot(self):
        (self.root/'.managed').write_text('Abbey commute v1')
        (self.root/'ledger-created').touch()
        token = self.root/'once.json'
        token.write_text('{}')
        token.chmod(0o600)
        factory = tempfile.TemporaryDirectory
        inactive = subprocess.CompletedProcess([],3,stdout=b'inactive')
        with patch.multiple(control,BASE=self.root,PRIVATE=self.root,GATE=self.root/'gate'), \
                patch.object(control.os,'getuid',return_value=0), \
                patch.object(control,'safe'), patch.object(control,'run') as run, \
                patch.object(control.subprocess,'run',return_value=inactive), \
                patch.object(control.tempfile,'TemporaryDirectory',side_effect=lambda **kw:factory(dir=self.root)), \
                patch.object(control,'confirm',side_effect=KeyboardInterrupt):
            before = set(self.root.iterdir())
            with self.assertRaises(KeyboardInterrupt):
                control.command('probe','1',self.monday.isoformat())
            self.assertEqual(set(self.root.iterdir()),before-{token})
            self.assertFalse(any(c.args[0]=='systemd-run' for c in run.call_args_list))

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
        def validate(*args):
            if args[-1]=='validate':
                runtime.configuration(self.root/'incoming',os.getuid())
        from contextlib import ExitStack
        with ExitStack() as ctx:
            ctx.enter_context(patch.multiple(control,BASE=self.root,ROOT=self.root,
                PRIVATE=self.root,GATE=self.root/'gate'))
            ctx.enter_context(patch.object(control,'safe'))
            ctx.enter_context(patch.object(control,'run',side_effect=validate))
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
        self.assertEqual(before,self.path.read_bytes())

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
