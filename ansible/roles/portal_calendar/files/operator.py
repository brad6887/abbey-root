"""Offline private generation check and local aggregate health only."""
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time


def require(path, mode):
    info = path.lstat()
    if info.st_uid or info.st_mode != mode or (stat.S_ISREG(mode) and info.st_nlink != 1):
        raise ValueError


def check(generation):
    root = Path('/etc/glass-calendar')
    require(root, stat.S_IFDIR | 0o700)
    if generation == 'current':
        generation = (root / 'current').readlink()
        if generation.parent != root:
            raise ValueError
        generation = generation.name
    if not re.fullmatch(r'gen-[0-9]{8}-[0-9]{2}', generation):
        raise ValueError
    source = root / generation
    require(source, stat.S_IFDIR | 0o700)
    release = Path('/opt/glass-calendar/current')
    with tempfile.TemporaryDirectory(dir='/run') as tmp:
        target = Path(tmp) / '.config/glass-onion/calendar'
        target.mkdir(parents=True, mode=0o700)
        for name in ('reader.json', 'calendar-id'):
            require(source / name, stat.S_IFREG | 0o600)
            shutil.copyfile(source / name, target / name)
        for path in [*target.iterdir(), target, target.parent, target.parent.parent, Path(tmp)]:
            shutil.chown(path, 'glass-calendar', 'glass-calendar')
        subprocess.run(['/usr/sbin/runuser', '-u', 'glass-calendar', '--', '/usr/bin/env',
                        'HOME=' + tmp, release / 'env/bin/python', '-IB', release / 'service.py', 'check'],
                       check=True, timeout=15, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def health():
    client = http.client.HTTPConnection('127.0.0.1', 8080, timeout=4)
    client.request('GET', '/api/calendar', headers={'Sec-Fetch-Site': 'same-origin',
                                                    'X-Calendar-View': 'snapshot'})
    response = client.getresponse()
    if response.status != 200 or response.getheader('Cache-Control') != 'no-store':
        raise ValueError
    data = json.loads(response.read(2000001))
    state = data['health']
    if state not in ('ready', 'stale', 'expired', 'access', 'quota', 'invalid',
                     'timeout', 'network', 'upstream', 'loading'):
        raise ValueError
    if 'acquired' in data:
        age = int(time.time() - data['acquired'] / 1000)
        if not 0 <= age < 3600:
            raise ValueError
        print(state, 'age_seconds', age)
    elif state != 'ready':
        print(state)
    else:
        raise ValueError


if __name__ == '__main__':
    os.umask(0o077)
    try:
        if sys.argv[1:] == ['health']:
            health()
        elif len(sys.argv) == 3 and sys.argv[1] == 'check':
            check(sys.argv[2])
        else:
            raise ValueError
    except Exception:
        sys.exit('Calendar check failed. Inspect service state and protected file modes.')
