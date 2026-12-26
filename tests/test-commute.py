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

BODY = release.build(APP)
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

    def test_weekend(self):
        saved = json.dumps(self.cfg)
        result = self.probe()
        self.assertEqual(result,dict(status='ok',attempts=2,route='alternative',
                                     total=1140,stop=300,savings=360))
        self.assertEqual(json.dumps(self.cfg),saved)
        self.assertEqual(self.probe()['status'],'cooldown')
        self.assertEqual(self.exchange.call_count,2)
        stamp = dict(self.exchange.call_args.args[0])['departureTime']
        self.assertEqual(stamp,'2026-12-28T13:20:00+00:00')
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('select stamp,daily,monthly_units from counters').fetchone(),
                             (self.clock,2,2))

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
                point[0] += 10
                point[1] += 10
        with patch.object(runtime,'configuration',return_value=(self.cfg,self.data,'dummy')), \
                patch.object(runtime,'LEDGER',self.path),patch.dict(os.environ,{},clear=True), \
                patch.object(runtime.here,'exchange') as send:
            with self.assertRaises(KeyError):
                runtime.main('probe','1',self.monday.isoformat())
            with patch.object(runtime,'serve') as serve:
                runtime.main('serve')
                serve.assert_called_once_with(self.cfg)
            send.assert_not_called()

    def test_wrong_authority(self):
        for route in self.data['routes'].values():
            for point in route['points'].values():
                point[0] += 10
                point[1] += 10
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
