"""No live hardware, session, network or clock mutations."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock
import yaml

ROOT = Path(__file__).resolve().parents[1]/'ansible/roles'
ROLE = ROOT/'portal_display'
sys.path[:0] = [str(ROLE/'files'), str(ROOT/'portal/files')]
import display
import subprocess
import warnings_feed
from alert_state import reduce_alerts
import hardware
import schedule
from warnings_feed import warning

C = yaml.safe_load((ROLE/'defaults/main.yml').read_text())['display_policy']
POINT = (32.9674, -97.3035)
NOW = 1800000000


def iso(seconds):
    return datetime.fromtimestamp(NOW+seconds, timezone.utc).isoformat()


def message(name='Tornado Warning', key='a', kind='Alert', expiry=600):
    return dict(type='Feature', properties=dict(id=key, event=name, sent=iso(-5),
        status='Actual', scope='Public', messageType=kind, effective=iso(-10),
        expires=iso(expiry), areaDesc='fixture', description='fixture', senderName='fixture',
        severity='Extreme', urgency='Immediate', certainty='Observed',
        references=[] if kind == 'Alert' else [dict(identifier='a')]))


def check(state, *messages, offset=0, point='point', **kwargs):
    feed = dict(type='FeatureCollection', updated=iso(offset), features=list(messages))
    feed.update(kwargs)
    def fetch(_):
        now = NOW+offset
        updated, deadlines = reduce_alerts(feed, now, 0)
        return dict(version=1, acquired=now, origin=now, updated=updated,
                    deadlines=deadlines, valid_to=now+65, wake_by=now+8)
    return warning(state, point, NOW+offset, [], fetch)


class Display(unittest.TestCase):
    def test_seasons(self):
        # Independent Astral 3.2 sun(), 2026, local date 21, elevation zero.
        for month, rise, dusk in [(1,450,1070),(3,451,1181),(6,381,1240),
                                  (9,437,1166),(12,448,1046)]:
            date = datetime(2026,month,21,tzinfo=schedule.ZONE)
            r, s = schedule.solar(date, *POINT)
            self.assertLessEqual(max(abs(r-rise),abs(s-dusk)), 5)
            def at(m):
                return schedule.plan(date+timedelta(minutes=m), C, POINT)['scheduled']
            for minute, level in [(0,None),(299,None),(300,20),(r,40),(r+30,52),
                                  (r+60,65),(720,65),(s-30,60),(s,45),(1260,15),
                                  (1319,15),(1320,None),(1439,None)]:
                self.assertEqual(at(minute),level)
            if s+60 < 1260:
                self.assertEqual(at(s+60),25)
            else:
                self.assertLess(at(1259),20)

    def test_dst_and_rollover(self):
        for day in [(3,8),(11,1)]:
            date = datetime(2026,*day,tzinfo=schedule.ZONE)
            for fold in (0,1):
                before = date.replace(hour=1,fold=fold)
                self.assertIsNone(schedule.plan(before,C,POINT)['scheduled'])
            self.assertEqual(schedule.plan(date.replace(hour=5),C,POINT)['scheduled'],20)
        now = datetime(2026,12,31,23,tzinfo=schedule.ZONE)
        self.assertEqual(schedule.plan(now,C,None)['next'],'2027-01-01 05:00')
        self.assertEqual(schedule.plan(now.replace(hour=7),C,None)['scheduled'],40)
        schedule.validate(C)
        for change in [dict(wake='23:00'),dict(maximum=50),dict(additional_warnings=['Flood Watch'])]:
            with self.assertRaises(ValueError):
                schedule.validate(dict(C,**change))

    def test_location_reload(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(display,'LOCATION',Path(tmp)/'loc'):
            self.assertIsNone(display.location())
            display.LOCATION.write_text('broken')
            self.assertIsNone(display.location())
            for x in (32,33,32):
                display.LOCATION.write_text(json.dumps(dict(name='fixture',zip='00000',
                    timezone='America/Chicago',latitude=x,longitude=-97,timeoutMs=10000)))
                self.assertEqual(display.location(),f'{x},-97')

    def test_manual(self):
        for args, expected in [(['brightness','30','15'],30),(['keep-awake','15'],65),
                               (['wake','15'],65),(['sleep','15'],None)]:
            state = {}
            display.command(args,C,state,0)
            self.assertEqual(display.decide(C,state,45,False,899),expected)
            self.assertEqual(display.decide(C,state,45,True,899),65)
            self.assertEqual(display.decide(C,state,45,False,900),45)
        for args in [['brightness','101','15'],['wake','999'],['shell']]:
            with self.assertRaises(ValueError):
                display.command(args,C,{},0)

    def test_supersession(self):
        state = {}
        for event in ('Tornado Warning','Tornado Emergency','Flash Flood Warning',
                      'Severe Thunderstorm Warning'):
            self.assertTrue(check(state,message(event)))
        self.assertFalse(check(state,message(),message('Heat Advisory','b','Update')))
        cancel = message(key='c',kind='Cancel')
        self.assertTrue(check(state,message(),cancel,message(key='b')))
        self.assertFalse(check(state,message(),cancel))
        self.assertFalse(check(state,message(expiry=-1)))
        self.assertFalse(check(state,message('Tornado Watch')))

    def test_invalid(self):
        for field, value in [('scope','Private'),('status','Test'),('expires','bad'),
                             ('severity',''),('sent',iso(30)),('references',None)]:
            m = message()
            m['properties'][field] = value
            self.assertFalse(check({},m))
        # Change age is independent of response age. Reject rollback and
        # future metadata even if the HTTP response itself is fresh.
        self.assertTrue(check({},message(),updated=iso(-181)))
        self.assertFalse(check({'point':'point','updated':NOW-1},message(),updated=iso(-181)))
        self.assertFalse(check({},message(),updated=iso(1)))
        self.assertFalse(check({},message(),pagination={'next':'page'}))
        self.assertFalse(check({},message(),{}))

    def test_outage(self):
        state = {'control':'awake'}
        self.assertTrue(check(state,message()))
        self.assertTrue(warning(state,'point',NOW+30,[],Mock(side_effect=OSError)))
        self.assertEqual(state['provider'],'unverified')
        self.assertTrue(check(state,{},offset=45))
        self.assertFalse(check(state,{},offset=600))
        self.assertFalse(check(state,{},point='different'))

    def test_monitor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            port = root/'card8-HDMI-A-1'
            port.mkdir()
            with self.assertRaises(ValueError):
                hardware.discover(root)
            (port/'status').write_text('connected')
            data = bytearray(128)
            data[:12] = bytes.fromhex('00ffffffffffff001e6d')+(23767).to_bytes(2,'little')
            data[57:65] = b'\xfc\0LG FHD'
            data[65:72] = b' '*7
            data[-1] = -sum(data)%256
            (port/'edid').write_bytes(data)
            for bus in ('12','21'):
                (port/'ddc').unlink(missing_ok=True)
                (root/('i2c-'+bus)).mkdir()
                (port/'ddc').symlink_to(root/('i2c-'+bus))
                self.assertEqual(hardware.discover(root),bus)
            other = root/'card2-DP-3'
            other.mkdir()
            (other/'status').write_text('connected')
            with self.assertRaises(ValueError):
                hardware.discover(root)

    def test_session(self):
        with patch('hardware.pwd.getpwnam',return_value=Mock(pw_uid=2300,pw_gid=2300)):
            for user, kind in [(2301,'user'),(2300,'greeter'),(2300,'user')]:
                props = f'Active=yes\nSeat=seat0\nType=wayland\nRemote=no\nUser={user}\nClass={kind}'
                with patch('hardware.run',side_effect=['new',props]):
                    if user == 2300 and kind == 'user':
                        self.assertEqual(hardware.session()[0],'new')
                    else:
                        with self.assertRaises(ValueError):
                            hardware.session()
        with patch('hardware.session',return_value=('new',1,1)), self.assertRaises(ValueError):
            hardware.power(('old',1,1),3)

    def test_power_and_ddc(self):
        state = {}
        with patch('hardware.session',return_value='k'), patch('hardware.power') as power, \
             patch('hardware.time.sleep'), patch('hardware.discover',return_value='8'), \
             patch('hardware.brightness') as ddc:
            power.return_value = 0
            hardware.reconcile(state,None,0)
            power.assert_called_with('k',3)
            ddc.assert_not_called()
            power.return_value = 3
            ddc.side_effect = [15,None,20,20]
            hardware.reconcile(state,20,60)
            power.assert_called_with('k',0)
            power.return_value = 0
            hardware.reconcile(state,20,120)
            self.assertEqual(ddc.call_count,4)
            ddc.side_effect = OSError
            hardware.reconcile(state,40,180)
            hardware.reconcile(state,40,181)
            self.assertEqual(ddc.call_count,5)
            self.assertEqual(state['control'],'DDC backoff')

    @patch('hardware.power', return_value=0)
    @patch('hardware.discover', return_value='17')
    @patch('hardware.ddc')
    def test_vcp_contract(self, ddc, discover, power):
        base = ['/usr/bin/ddcutil', '--bus', '17', '--terse']
        ddc.return_value = 'VCP 10 C 65 100'
        self.assertEqual(hardware.brightness('k', '17'), 65)
        ddc.assert_called_once_with(base+['getvcp', '10'])
        for n in (1, 10, 40, 100):
            hardware.brightness('k', '17', n)
            ddc.assert_called_with(base+['setvcp', '10', str(n)])
        for bad in ('', 'VCP 10 ERR', 'VCP 11 C 1 100', 'VCP 10 C 101 100',
                    'VCP 10 C 1 255', 'VCP 10 C 5 100\nVCP 10 C 6 100'):
            ddc.return_value = bad
            with self.subTest(response=bad), self.assertRaises(ValueError):
                hardware.brightness('k', '17')
        ddc.reset_mock()
        for n in (0, -1, 101, True, 1.5, '40', '--help'):
            with self.assertRaises(ValueError):
                hardware.brightness('k', '17', n)
        with self.assertRaises(ValueError):
            hardware.brightness('k', '18', 40)
        power.return_value = 3
        with self.assertRaises(ValueError):
            hardware.brightness('k', '17', 40)
        ddc.assert_not_called()

    def test_ddc_timeout_and_failure(self):
        for error in (subprocess.TimeoutExpired('fixture', 6),
                      subprocess.CalledProcessError(2, 'fixture'), FileNotFoundError()):
            state = {}
            with patch('hardware.session', return_value='k'), patch('hardware.power', return_value=0), \
                 patch('hardware.discover', return_value='17'), patch('hardware.os.chown'), \
                 patch('hardware.pwd.getpwnam', return_value=Mock(pw_uid=1234, pw_gid=1234)), \
                 patch('hardware.grp.getgrnam', return_value=Mock(gr_gid=4321)), \
                 patch('hardware.subprocess.run', side_effect=error) as run:
                hardware.reconcile(state, 40, 100)
                self.assertEqual(state['control'],'DDC communication failed')
                hardware.reconcile(state, 40, 101)
                self.assertEqual(state['control'], 'DDC backoff')
                self.assertEqual(run.call_count, 1)
                options = run.call_args.kwargs
                self.assertEqual(options['timeout'], 6)
                self.assertTrue(options['check'])
                self.assertEqual((options['user'], options['group'], options['extra_groups']),
                                 (1234, 4321, []))
                self.assertNotIn('shell', options)

    def test_isolated_bus_and_reconnect(self):
        state = {}
        identity = ('fixture', 4321, 4321)
        with patch('hardware.session',return_value=identity), patch('hardware.run') as run, \
             patch('hardware.Path.is_socket',return_value=False) as visible:
            hardware.reconcile(state,65,0)
            self.assertEqual(state['control'],'kiosk bus inaccessible')
            run.assert_not_called()
            visible.return_value = True
            run.side_effect = subprocess.CalledProcessError(1,'busctl')
            hardware.reconcile(state,65,60)
            self.assertEqual(state['control'],'Mutter unavailable')
            run.side_effect = None
            run.return_value = 'i 0'
            with patch('hardware.discover',side_effect=ValueError):
                hardware.reconcile(state,65,120)
            self.assertEqual(state['control'],'monitor discovery failed')
            self.assertIn('--address=unix:path=/run/user/4321/bus',run.call_args.args[0])

    def test_degraded_tick_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp, patch('display.STATE',Path(tmp)/'state'), \
             patch('display.ROOT',Path(tmp)), patch('display.location',return_value=None), \
             patch('hardware.session',side_effect=ValueError), patch('builtins.print') as log:
            state = {}
            for _ in range(2):
                display.evaluate(['tick'],C,state)
            self.assertFalse(state['hardware_ok'])
            self.assertEqual(state['control'],'no active kiosk')
            self.assertEqual(log.call_count,1)
            with patch('hardware.session',return_value='k'), patch('hardware.power',return_value=0), \
                 patch('hardware.discover',return_value='7'), patch('hardware.brightness',return_value=65), \
                 patch('display.plan',return_value={'scheduled':65}):
                display.evaluate(['tick'],C,state)
            self.assertTrue(state['hardware_ok'])
            self.assertEqual(state['provider'],'unverified')
            self.assertEqual(log.call_count,2)

    def test_relay_transport(self):
        row = 'header\n0: 0100007F:46A0 0100007F:1234 01 - - - - - 99'
        feed = dict(version=1, acquired=NOW, origin=NOW, updated=NOW,
                    deadlines={'Tornado Warning':NOW+600}, valid_to=NOW+65, wake_by=NOW+8)
        with patch('warnings_feed.http.client.HTTPConnection') as client, \
             patch('warnings_feed.subprocess.check_output', return_value=b'22') as pid, \
             patch('warnings_feed.Path.iterdir', return_value=[Path('fd')]), \
             patch('warnings_feed.Path.readlink', return_value=Path('socket:[99]')), \
             patch('warnings_feed.Path.read_text', return_value=row) as tcp, \
             patch('warnings_feed.time.time', return_value=NOW):
            conn = client.return_value
            conn.sock.getsockname.return_value = ('127.0.0.1', 0x1234)
            response = conn.getresponse.return_value
            response.status = 200
            headers = {'Age':'120', 'X-Portal-Relay':'1'}
            response.getheader.side_effect = headers.get
            response.read.return_value = json.dumps(feed).encode()
            state = {'control':'awake'}
            self.assertTrue(warning(state, 'point', NOW, []))
            client.assert_called_once_with('127.0.0.1', 18080, timeout=10)
            self.assertIn('glass-onion-nws.service', pid.call_args.args[0])
            conn.request.assert_called_once_with('GET', '/api/nws/active?point=point', headers={'X-Portal-Consumer':'display'})

            def rejected():
                self.assertFalse(warning({}, 'point', NOW, []))
                self.assertTrue(warning(state, 'point', NOW, []))
                self.assertEqual(state['provider'], 'unverified')
                self.assertEqual(state['until'], NOW+600)

            for name, bad in [('Age','121'),('Age','-1'),('Age',None),('Age','bad'),
                              ('X-Portal-Relay','0'),('X-Portal-Relay',None)]:
                with self.subTest(header=name, value=bad), patch.dict(headers, {name:bad}):
                    rejected()
            response.status = 429
            with patch.dict(headers, {'Retry-After':'17'}):
                rejected()
                self.assertEqual(state['provider_error'],'HTTP 429 rate limited retry after 17s')
            response.status = 502
            with patch.dict(headers, {'X-Portal-Reason':'collection-regression'}):
                rejected()
                self.assertEqual(state['relay']['reason'],'collection-regression')
            with patch.dict(headers, {'X-Portal-Reason':'arbitrary payload'}):
                rejected()
                self.assertNotIn('reason',state['relay'])
            response.status = 503
            rejected()
            self.assertEqual(state['provider_error'],'HTTP 503')
            response.status = 200
            for raw in (b'{', b'{}', b'x'*2000001, b'{"features":[]}'):
                response.read.return_value = raw
                rejected()
            response.read.return_value = json.dumps(feed).encode()
            self.assertEqual(state['provider_error'],'invalid or stale alert collection')
            self.assertTrue(warning(state, 'point', NOW, []))
            self.assertNotIn('provider_error',state)
            conn.request.reset_mock()
            for bad in ('header', row.replace('99','98'), row.replace('1234','1235'),
                        row.replace('46A0','46A1'), row.replace(' 01 ',' 06 ')):
                tcp.return_value = bad
                rejected()
            pid.return_value = b'0'
            rejected()
            self.assertEqual(state['provider_error'],'relay identity unverified')
            conn.connect.side_effect = ConnectionRefusedError('private detail')
            rejected()
            self.assertEqual(state['provider_error'],'relay connection failed')
            conn.request.assert_not_called()
            self.assertEqual(conn.close.call_count, client.call_count)

    def test_disabled_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp, patch('display.os.geteuid',return_value=0), \
             patch('display.BASE', Path(tmp)), patch('display.ROOT',Path(tmp)/'run'), \
             patch('display.STATE',Path(tmp)/'run/state'), patch('display.location',return_value=None), \
             patch('display.reconcile') as act:
            (Path(tmp)/'policy.json').write_text(json.dumps(C))
            with self.assertRaises(SystemExit):
                display.main(['tick'])
            act.assert_not_called()
            act.side_effect = lambda s,t,*args:s.update(hardware=t,control='awake')
            display.main(['recover'])
            self.assertEqual(act.call_args.args[1],65)
            self.assertFalse((Path(tmp)/'enabled').exists())


if __name__ == '__main__':
    unittest.main()
