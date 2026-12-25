"""Isolated Linux ACL and failure-path regressions for the display guard."""
import errno
import os
from pathlib import Path
import pwd
import stat
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

FILES = Path(__file__).resolve().parents[1]/'ansible/roles/portal_display/files'
sys.path.insert(0, str(FILES))
import check_i2c as guard


class Access(unittest.TestCase):
    def test_named_acl(self):
        # Create only a synthetic regular file owned by the test runner.
        # Drop to nobody in a separate interpreter, never grant real devices.
        user = pwd.getpwnam('nobody')
        self.assertNotEqual(user.pw_uid, os.getuid())
        source = (FILES/'check_i2c.py').read_text().split("if __name__ ==")[0]
        source += """
path = Path(sys.argv[1])
assert os.getuid() == pwd.getpwnam('nobody').pw_uid
for mode in (os.R_OK, os.W_OK):
    result = permitted(path, mode)
    assert result == os.access(path, mode)
    print(int(result))
"""
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            path = Path(tmp)/'fixture'
            path.touch(mode=0o600)
            Path(tmp).chmod(0o711)
            self.assertNotEqual(user.pw_gid, path.stat().st_gid)
            for entry, ident, bits in [(2,user.pw_uid,0),(2,user.pw_uid,4),
                                       (2,user.pw_uid,2),(2,user.pw_uid,6),(8,user.pw_gid,6)]:
                with self.subTest(tag=entry,bits=bits):
                    # Linux POSIX ACL xattr v2, owner, named user, group,
                    # named group, mask, other. Keep the same mode throughout.
                    entries = [(1,6,-1),(4,0,-1),(entry,bits,ident),(16,6,-1),(32,0,-1)]
                    acl = struct.pack('<I',2)+b''.join(struct.pack('<HHi',*e) for e in sorted(entries))
                    os.setxattr(path,'system.posix_acl_access',acl)
                    self.assertEqual(stat.S_IMODE(path.stat().st_mode),0o660)
                    result = subprocess.check_output(['sudo','-n','-u','nobody','--',
                        '/usr/bin/python3','-IB','-',str(path)],text=True,input=source,cwd='/')
                    self.assertEqual(result.split(),[str(int(bool(bits & n))) for n in (4,2)])

    def test_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                guard.permitted(Path(tmp)/'missing',os.R_OK)
            with self.assertRaises(ValueError):
                guard.inventory(Path(tmp),Path(tmp))
        with patch.object(guard,'_access',return_value=-1), self.assertRaises(OSError):
            guard.permitted('/fixture',os.W_OK)
        with patch.object(guard,'identity',side_effect=PermissionError), self.assertRaises(PermissionError):
            guard.probe()

    def test_ambiguous(self):
        with tempfile.TemporaryDirectory() as tmp:
            dev = Path(tmp)/'dev'
            sysfs = Path(tmp)/'sys'
            dev.mkdir()
            sysfs.mkdir()
            for name in ('i2c-13','i2c-15'):
                (sysfs/name).mkdir()
                (sysfs/name/'dev').write_text('89:13')
            with self.assertRaises(ValueError):
                guard.inventory(dev,sysfs)
            for name in ('i2c-13','i2c-15'):
                (dev/name).touch()
            with self.assertRaises(ValueError):
                guard.inventory(dev,sysfs)
            node = SimpleNamespace(st_mode=stat.S_IFCHR,st_rdev=os.makedev(89,13),
                                   st_ino=1,st_ctime_ns=1)
            with patch.object(Path,'lstat',return_value=node), self.assertRaises(ValueError):
                guard.inventory(dev,sysfs)

    def test_groups(self):
        account = SimpleNamespace(pw_uid=4123,pw_gid=4124,pw_name='glass-kiosk')
        with patch('pwd.getpwnam',return_value=account), patch('os.getresuid',return_value=(4123,)*3), \
             patch('os.getresgid',return_value=(4124,)*3), patch('os.getgrouplist',return_value=[4124,4125]), \
             patch('os.getgroups',side_effect=[[4125],[]]):
            guard.identity()
            with self.assertRaises(ValueError):
                guard.identity()

    def test_false_denial_and_churn(self):
        nodes = {Path('i2c-23'):1}
        with patch.object(guard,'identity'), patch.object(guard,'inventory',return_value=nodes) as scan, \
             patch.object(guard,'permitted') as probe, patch('subprocess.run') as external:
            external.return_value.returncode = 0  # old negated test falsely succeeded
            for read, write in [(True,False),(False,True),(True,True),(False,False)]:
                probe.side_effect = [read,write]
                self.assertEqual(bool(guard.probe()),read or write)
            external.assert_not_called()
            scan.side_effect = [nodes,{}]
            probe.side_effect = [False,False]
            with self.assertRaises(ValueError):
                guard.probe()


if __name__ == '__main__':
    unittest.main()
