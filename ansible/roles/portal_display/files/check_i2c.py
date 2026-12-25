"""Read-only enable preflight. Run as glass-kiosk, never open device nodes."""
import ctypes
import errno
import os
from pathlib import Path
import pwd
import re
import stat
import sys


def identity():
    account = pwd.getpwnam('glass-kiosk')
    uid, gid = account.pw_uid, account.pw_gid
    if (not uid or not gid or os.getresuid() != (uid,)*3 or os.getresgid() != (gid,)*3
            or set(os.getgroups()) | {gid} != set(os.getgrouplist(account.pw_name, gid))):
        raise ValueError('unexpected kiosk credentials')


def inventory(dev=Path('/dev'), adapters=Path('/sys/class/i2c-dev')):
    names = {name for name in os.listdir(dev) if name.startswith('i2c-')}
    if not names or names != set(os.listdir(adapters)):
        raise ValueError('missing or inconsistent I2C inventory')
    result = {}
    devices = set()
    for name in sorted(names):
        if not re.fullmatch('i2c-[0-9]+', name):
            raise ValueError('unexpected I2C name')
        path = dev/name
        info = path.lstat()
        pair = (os.major(info.st_rdev), os.minor(info.st_rdev))
        if (not stat.S_ISCHR(info.st_mode) or pair in devices
                or (adapters/name/'dev').read_text().strip() != '%d:%d' % pair):
            raise ValueError('ambiguous I2C device')
        devices.add(pair)
        result[path] = (pair, info.st_ino, info.st_ctime_ns)
    return result


# os.access alone collapses operational errors into False. Preserve errno.
_access = ctypes.CDLL(None, use_errno=True).access
_access.argtypes = (ctypes.c_char_p, ctypes.c_int)
_access.restype = ctypes.c_int


def permitted(path, mode):
    ctypes.set_errno(0)
    result = _access(os.fsencode(path), mode)
    error = ctypes.get_errno()
    if result == 0:
        return True
    if result == -1 and error == errno.EACCES:
        return False
    raise OSError(error, 'inconclusive access check')


def probe():
    identity()
    before = inventory()
    grants = []
    for path in before:
        read = permitted(path, os.R_OK)
        write = permitted(path, os.W_OK)
        if read or write:
            grants.append(f'{path.name}: read={read} write={write}')
    if before != inventory():
        raise ValueError('I2C devices or permissions changed during probe')
    return grants


if __name__ == '__main__':
    try:
        grants = probe()
    except (OSError, KeyError, ValueError) as exc:
        print('I2C validation inconclusive:', exc, file=sys.stderr)
        sys.exit(2)
    if grants:
        print('Kiosk I2C access detected:', *grants, sep='\n', file=sys.stderr)
        sys.exit(1)
    print('Kiosk I2C read and write denied')
