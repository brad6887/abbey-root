#!/usr/bin/python3 -IB
"""Create once on each endpoint. Emit public values only."""
import os
from pathlib import Path
import stat
import sys
from cryptography.hazmat.primitives import serialization as fmt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

store = Path('/etc/credstore')


def check(path, directory=False):
    info = path.lstat()
    if (info.st_uid or info.st_gid or
            (directory and (not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o022)) or
            (not directory and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                                stat.S_IMODE(info.st_mode) != 0o600 or not 0 < info.st_size <= 4096))):
        raise ValueError('Unsafe calendar credential')


def provision(name, create):
    path = store/('clyde-calendar-'+name)
    try:
        check(path)
    except FileNotFoundError:
        if action != 'prepare':
            raise
        data = create()
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as output:
            output.write(data)
        print('created')
    return path.read_bytes()


if __name__ == '__main__':
    role, action, *args = sys.argv[1:]
    if os.getuid() or role not in ('broker','worker') or action not in ('prepare','verify'):
        sys.exit(1)
    if action == 'prepare':
        store.mkdir(mode=0o700, exist_ok=True)
    check(store, directory=True)
    if role == 'worker':
        seed = provision('sign', lambda: Ed25519PrivateKey.generate().private_bytes(
            fmt.Encoding.Raw, fmt.PrivateFormat.Raw, fmt.NoEncryption()))
        public = Ed25519PrivateKey.from_private_bytes(seed).public_key()
        pin = public.public_bytes(fmt.Encoding.Raw, fmt.PublicFormat.Raw).hex()
        if args and args != [pin]:
            sys.exit('Wrong worker pin')
        print(pin)
    else:
        pin, = args
        if len(pin) != 64 or len(bytes.fromhex(pin)) != 32:
            sys.exit('Invalid public key')
        if provision('verify', lambda: bytes.fromhex(pin)) != bytes.fromhex(pin):
            sys.exit('Refusing a different worker pin')
        key = provision('key', lambda: Ed25519PrivateKey.generate().private_bytes(
            fmt.Encoding.PEM, fmt.PrivateFormat.OpenSSH, fmt.NoEncryption()))
        identity = fmt.load_ssh_private_key(key, password=None)
        if not isinstance(identity, Ed25519PrivateKey):
            sys.exit('Wrong calendar SSH identity type')
        print(identity.public_key().public_bytes(fmt.Encoding.OpenSSH, fmt.PublicFormat.OpenSSH).decode())
