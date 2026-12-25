"""Unprivileged coverage using synthetic monitor data and an inactive home."""
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
ROLE = ROOT/'ansible/roles/portal_kiosk'
sys.path.insert(0, str(ROLE/'files'))
import control
import browser
import profile

ORIGINAL = b'# keep\n[daemon]\n# AutomaticLogin=example\nWaylandEnable=true\n\n[security]\nDisallowTCP=true\n'
SCREEN = b"""<monitors version="2"><configuration><logicalmonitor>
<primary>yes</primary><scale>1</scale>
<transform><rotation>right</rotation><flipped>no</flipped></transform>
<monitor><monitorspec><connector>HDMI-1</connector><vendor>GSM</vendor>
<product>LG FHD</product><serial>fixture</serial></monitorspec>
<mode><width>1920</width><height>1080</height><rate>60.000</rate></mode>
</monitor></logicalmonitor></configuration></monitors>"""


class Kiosk(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.tools = self.home/'tools'
        self.tools.mkdir()
        shutil.copy(ROLE/'files/user.js', self.tools)
        shutil.copy(ROLE/'files/profile.py', self.tools)
        (self.tools/'glass-kiosk.service').touch()

    def test_monitor(self):
        self.assertEqual(control.monitor(SCREEN), SCREEN)
        for value in (b'right', b'HDMI-1', b'LG FHD', b'1920', b'60.000', b'fixture'):
            with self.assertRaises(ValueError):
                control.monitor(SCREEN.replace(value, b''))
        with self.assertRaises(ValueError):
            control.monitor(SCREEN.replace(b'</monitors>', b'<configuration/></monitors>'))

    def test_greeter(self):
        target = self.home/'monitors.xml'
        with redirect_stdout(StringIO()) as log:
            control.greeter(SCREEN, False, self.home)
            self.assertFalse(target.exists())
            with patch('control.os.fchown', wraps=os.fchown) as chown:
                control.greeter(SCREEN, True, self.home)
                self.assertEqual(chown.call_args.args[1:], (self.home.stat().st_uid,
                                                          self.home.stat().st_gid))
            self.assertEqual(target.read_bytes(), SCREEN)
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)
            before = target.stat().st_ctime_ns
            control.greeter(SCREEN, True, self.home)
            self.assertEqual(target.stat().st_ctime_ns, before)
            self.assertEqual(log.getvalue().splitlines().count('changed'), 1)
            self.assertNotIn('fixture', log.getvalue())
            target.chmod(0o644)
            with self.assertRaises(ValueError):
                control.greeter(SCREEN, True, self.home)
            target.chmod(0o600)
            target.write_bytes(b'other')
            for apply in (False, True):
                with self.assertRaises(ValueError):
                    control.greeter(SCREEN, apply, self.home)
            self.assertEqual(target.read_bytes(), b'other')
            target.unlink()
            target.symlink_to(self.tools/'user.js')
            with self.assertRaises(OSError):
                control.greeter(SCREEN, True, self.home)

    def test_gdm_lifecycle(self):
        path = self.home/'custom.conf'
        path.write_bytes(ORIGINAL)
        out = StringIO()

        def run(action, apply=True):
            with redirect_stdout(out):
                control.transaction(action, apply, path, self.home)

        run('provision', False)
        self.assertEqual(set(self.home.iterdir()), {path, self.tools})
        run('provision')
        backup = self.home/'custom.conf.original'
        self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
        self.assertEqual(path.read_bytes(), ORIGINAL)
        run('enable', False)
        self.assertFalse((self.home/'enabled').exists())
        run('enable')
        self.assertEqual(path.read_bytes(), ORIGINAL.replace(
            b'[daemon]\n', b'[daemon]\nAutomaticLoginEnable=True\nAutomaticLogin=glass-kiosk\n'))
        inode = path.stat().st_ino
        run('enable')
        self.assertEqual(path.stat().st_ino, inode)
        run('disable')
        self.assertEqual(path.read_bytes(), ORIGINAL)
        self.assertFalse((self.home/'enabled').exists())
        run('enable')
        run('recover')
        self.assertEqual(path.read_bytes(), ORIGINAL)
        self.assertEqual(backup.read_bytes(), ORIGINAL)
        path.write_bytes(ORIGINAL+b'# external edit\n')
        with self.assertRaisesRegex(ValueError, 'drift'):
            run('recover')
        self.assertTrue(path.read_bytes().endswith(b'external edit\n'))

    def test_gdm_conflict(self):
        for value in (b'TimedLoginEnable=true', b'AutomaticLogin=someone', b'AutomaticLoginEnable=true'):
            with self.assertRaises(ValueError):
                control.enabled_config(b'[daemon]\n'+value+b'\n')

    def test_account(self):
        account = SimpleNamespace(pw_dir=str(control.HOME), pw_gecos=control.OWNER,
                                  pw_uid=1234, pw_gid=1234, pw_shell='/bin/bash')
        control.inspect_account(account, [1234])
        for groups in ([1234, 27], [0], []):
            with self.assertRaises(ValueError):
                control.inspect_account(account, groups)
        account.pw_uid = 0
        with self.assertRaises(ValueError):
            control.inspect_account(account, [1234])
        tasks = yaml.safe_load((ROLE/'tasks/provision.yml').read_text())
        user = next(t['ansible.builtin.user'] for t in tasks if 'ansible.builtin.user' in t)
        self.assertTrue(user['password_lock'])
        self.assertEqual(user['groups'], '')
        self.assertFalse(user['generate_ssh_key'])

    def access(self, code, out, err='', state='L', ssh=True):
        with patch('control.os.uname', return_value=SimpleNamespace(nodename='glass-onion')), \
             patch('control.subprocess.check_output', side_effect=[
                 'glass-kiosk '+state, 'denyusers glass-kiosk' if ssh else '']), \
             patch('control.subprocess.run', return_value=SimpleNamespace(
                 returncode=code, stdout=out, stderr=err)) as run:
            control.check_access()
            self.assertEqual(run.call_args.kwargs['env']['LC_ALL'], 'C')

    def test_access_denied(self):
        denial = 'User glass-kiosk is not allowed to run sudo on glass-onion.'
        for code in (0, 1):
            self.access(code, denial+'\n')
            self.access(code, '', denial)

    def test_access_fails_closed(self):
        denial = 'User glass-kiosk is not allowed to run sudo on glass-onion.'
        grant = 'User glass-kiosk may run the following commands on glass-onion:\n (ALL) ALL'
        for args in [
            (0, grant), (0, grant.replace('ALL)', 'ALL) NOPASSWD:')),
            (1, 'sudo: a password is required'), (1, 'sudo: unknown user glass-kiosk'),
            (0, denial.replace('glass-kiosk', 'other')), (1, denial.replace('onion', 'other')),
            (2, denial), (-9, denial), (0, ''), (1, ''), (1, denial[:-1]),
            (0, denial, grant), (1, denial+'\n'+grant), (1, denial, denial),
            (1, denial, 'sudo: syntax error'), (1, denial, '', 'P'), (1, denial, '', 'L', False)
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.access(*args)
        with patch('control.subprocess.check_output', return_value='glass-kiosk L'), \
             patch('control.subprocess.run', side_effect=FileNotFoundError), \
             self.assertRaises(FileNotFoundError):
            control.check_access()

    def test_profile_isolation(self):
        settings = {}
        def read(args, **kwargs):
            return settings.get(tuple(args[2:]), '@as []')
        def write(args, **kwargs):
            settings[tuple(args[2:4])] = args[4]
        with patch('profile.subprocess.check_output', read), patch('profile.subprocess.run', write):
            firefox = self.home/'snap/firefox/common/abbey-kiosk'
            firefox.mkdir(parents=True)
            storage = firefox/'prefs.js'
            storage.write_bytes(b'persistent')
            self.assertTrue(profile.configure(self.home, self.tools, SCREEN, True))
            self.assertFalse(profile.configure(self.home, self.tools, SCREEN, True))
            self.assertFalse(profile.configure(self.home, self.tools, SCREEN, False))
            self.assertEqual(storage.read_bytes(), b'persistent')
            self.assertIn('user_pref("browser.startup.couldRestoreSession.count", 2);',
                          (firefox/'user.js').read_text().splitlines())
            self.assertEqual(settings[profile.KEY, 'binding'], "'<Control><Alt><Shift>k'")
            self.assertEqual(settings['org.gnome.desktop.session','idle-delay'], 'uint32 0')
            self.assertEqual(settings['org.gnome.desktop.screensaver','lock-enabled'], 'false')
            self.assertEqual((self.home/'.config/monitors.xml').read_bytes(), SCREEN)
            settings[profile.MEDIA,'custom-keybindings'] = "['/other/']"
            with self.assertRaises(ValueError):
                profile.configure(self.home, self.tools, SCREEN, True)

    @unittest.skipUnless(os.getenv('KIOSK_SCHEMA_DIR'), 'optional GNOME schema fixture')
    def test_real_schema(self):
        env = dict(HOME=str(self.home), PATH='/usr/bin:/bin', GSETTINGS_BACKEND='keyfile',
                   GSETTINGS_SCHEMA_DIR=os.environ['KIOSK_SCHEMA_DIR'])
        code = ('import profile, pathlib; h=pathlib.Path.home(); t=pathlib.Path.cwd(); '
                'assert profile.configure(h,t,b"fixture",True); '
                'assert not profile.configure(h,t,b"fixture",False)')
        subprocess.run(['dbus-run-session','--',sys.executable,'-B','-c',code],
                       cwd=self.tools, env=env, check=True)

    def test_exit_stops_before_logout(self):
        with patch('browser.subprocess.run') as run:
            browser.escape()
            self.assertEqual(run.call_args_list[0].args[0], ['systemctl','--user','stop',browser.UNIT])
            self.assertIn('--logout', run.call_args_list[1].args[0])
            self.assertEqual(run.call_count, 2)

    def test_local_readiness(self):
        with patch('browser.http.client.HTTPConnection') as http:
            response = http.return_value.getresponse.return_value
            response.status = 503
            self.assertFalse(browser.ready())
            response.status = 200
            response.read.return_value = b'wrong site'
            self.assertFalse(browser.ready())
            response.read.return_value = b'<title>Glass Onion</title>'
            self.assertTrue(browser.ready())
            http.assert_called_with('127.0.0.1', 8080, timeout=3)
            http.return_value.request.side_effect = ConnectionRefusedError()
            self.assertFalse(browser.ready())

    def test_launch_contract(self):
        with patch('browser.subprocess.Popen') as start:
            start.return_value.poll.return_value = 1
            browser.supervise(threading.Event(), lambda: True, profile=self.home)
            start.assert_called_once_with(['/snap/bin/firefox','--no-remote','--profile',
                                          str(self.home),'--kiosk','http://127.0.0.1:8080/'])

    def test_wait_is_interruptible(self):
        stop = threading.Event()
        with patch('browser.subprocess.Popen') as start:
            browser.supervise(stop, lambda: stop.set(), profile=self.home)
            start.assert_not_called()

    def test_stop_and_duplicate_guard(self):
        marker = self.home/'pid'
        exe = self.home/'fake'
        exe.write_text('#!/bin/sh\necho $$ > '+str(marker)+'\nexec sleep 20\n')
        exe.chmod(0o700)
        stop = threading.Event()
        thread = threading.Thread(target=browser.supervise, args=(stop, lambda: True, exe, self.home))
        thread.start()
        try:
            for _ in range(100):
                if marker.exists() and marker.read_text().strip():
                    break
                time.sleep(.02)
            pid = int(marker.read_text())
            with self.assertRaises(BlockingIOError):
                browser.supervise(stop, lambda: True, exe, self.home)
        finally:
            stop.set()
            thread.join(12)
        self.assertFalse(thread.is_alive())
        with self.assertRaises(ProcessLookupError):
            os.kill(pid, 0)


if __name__ == '__main__':
    unittest.main()
