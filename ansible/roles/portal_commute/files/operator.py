"""Root operator controls. No application or provider code runs as root."""
import datetime
import fcntl
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path('/etc/glass-commute')
PRIVATE = ROOT/'private'
BASE = Path('/opt/glass-commute')
UNIT = 'glass-commute.service'
GATE = Path('/etc/systemd/system/glass-commute.service.d/90-acquisition.conf')
USER = 'glass-commute'
RUNTIME = ['/usr/bin/python3', '-IB', str(BASE/'current/runtime.py')]


def require(ok):
    if not ok:
        raise ValueError()


def confirm(word):
    require(sys.stdin.isatty() and input('Confirm '+word+': ') == word)


def run(*args):
    subprocess.run(args, check=True)


def safe(path):
    require(not path.is_symlink() and path.is_file() and path.stat().st_uid == 0
            and 0 < path.stat().st_size <= 65536 and not path.stat().st_mode & 0o077)


def write(target, source, public_group=False):
    safe(source)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        path = Path(tmp)/'new'
        shutil.copyfile(source, path)
        if public_group:
            shutil.chown(path, group=USER)
        path.chmod(0o640 if public_group else 0o600)
        path.replace(target)


# Fixed internal labels only. Each operator/runtime invocation is a single process.
STEP = 'startup'


def checkpoint(label):
    global STEP
    STEP = label


def command(action, *args):
    if action not in ('probe','stage','landmark'):
        return dispatch(action, *args)
    # Consume before preflight so failures cannot leave a reusable probe.
    approval = PRIVATE/('stage.json' if action=='stage' else 'once.json')
    checkpoint('grant-source')
    safe(approval)
    with tempfile.TemporaryDirectory(dir='/run') as tmp:
        once = Path(tmp)/'approval'
        try:
            write(once, approval)
        finally:
            approval.unlink()
        return dispatch(action, *args, once=once)


def fingerprint(local, action):
    # Only the unprivileged runtime parses private JSON. Never echo its output.
    result = subprocess.run([*local, action], check=True, capture_output=True)
    fields = result.stdout.split()
    require(len(fields) == 2 and all(re.fullmatch(rb'[a-f0-9]{64}', v) for v in fields))
    return fields[1]


def dispatch(action, *args, once=None):
    checkpoint('operator-identity')
    require(os.getuid() == 0 and (BASE/'.managed').read_text().strip() == 'Abbey commute v1')
    checkpoint('disarm-check')
    inactive = subprocess.run(['systemctl', 'is-active', UNIT], capture_output=True)
    disarmed = inactive.stdout.strip() == b'inactive' and not GATE.exists() and not GATE.is_symlink()
    require(disarmed or action == 'install')
    checkpoint('release-integrity')
    run('/usr/bin/python3', '-IB', str(BASE/'release.py'), 'inspect')
    local = ['/usr/sbin/runuser', '-u', USER, '--', *RUNTIME]
    if action == 'install':
        incoming = ROOT/'incoming'
        incoming.mkdir(mode=0o750)
        try:
            shutil.chown(incoming, group=USER)
            incoming.chmod(0o750)
            for name in ('profiles.json', 'routing.json'):
                write(incoming/name, PRIVATE/name, True)
            desired = fingerprint(local, 'validate')
            current = ROOT/'current'
            if current.exists() or current.is_symlink():
                require(current.is_symlink() and current.resolve(strict=True).parent == ROOT)
                if fingerprint(local, 'check') == desired:
                    print('unchanged')
                    return
            require(disarmed)
            version = ROOT/datetime.datetime.now(datetime.timezone.utc).strftime('cfg-%Y%m%d%H%M%S%f')
            incoming.rename(version)
            with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
                pointer = Path(tmp)/'config'
                pointer.symlink_to(version)
                pointer.replace(ROOT/'current')
            print('installed')
        finally:
            if incoming.exists():
                shutil.rmtree(incoming)
        return
    if action == 'digests':
        require(sys.stdout.isatty())
        return run(*local, 'check')
    checkpoint('configuration')
    fingerprint(local, 'check')
    checkpoint('ledger-marker')
    marker = PRIVATE/'ledger-created'
    require((BASE/'current/commissioning.py').is_file())
    if action == 'initialize':
        confirm('RECONCILED')
        marker.touch(mode=0o600, exist_ok=False)
        run(*local, 'initialize-reconciled')
        run(*local, 'reconcile')
        return
    require(marker.is_file())
    if action == 'reconcile':
        confirm('IMPORT-PHASE1')
        run(*local,'reconcile')
        return
    checkpoint('ledger-audit')
    run(*local, 'audit')
    if action == 'audit':
        return
    key = PRIVATE/'here-api-key'
    checkpoint('key-source')
    safe(key)
    if action == 'arm':
        safe(PRIVATE/'routine.json')
        confirm('ENABLE-ROUTINE')
        shutil.copyfile(BASE/'acquisition.conf', GATE)
        run('systemctl', 'daemon-reload')
        return
    require((action == 'stage' and args == ('--review',) and sys.stdout.isatty()) or
            (action in ('stage','landmark') and not args) or (action == 'probe' and len(args) == 2 and args[0] in ('1','2')
            and re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}', args[1])))
    require(once is not None)
    checkpoint('stage-confirmation')
    confirm({'stage':'STAGE', 'probe':'PROBE', 'landmark':'LANDMARK'}[action])
    checkpoint('transient-unit')
    run('systemd-run', '--quiet', '--collect', '--wait', '--pipe',
        '--unit=glass-commute-commission', '--uid='+USER, '--gid='+USER,
        '-p', ('RuntimeMaxSec=180' if action=='stage' else 'RuntimeMaxSec=30'), '-p', 'TimeoutStopSec=2', '-p', 'LimitCORE=0',
        '-p', 'PrivateTmp=yes', '-p', 'ProtectHome=yes', '-p', 'PrivateDevices=yes',
        '-p', 'ProtectSystem=strict', '-p', 'ReadWritePaths=/var/lib/glass-commute',
        '-p', 'NoNewPrivileges=yes', '-p', 'UMask=0077', '-p', 'SocketBindDeny=any',
        '-p', 'LoadCredential=approval:'+str(once),
        '-p', 'LoadCredential=here-api-key:'+str(key), *RUNTIME, action, *args)


if __name__ == '__main__':
    try:
        os.umask(0o077)
        with (PRIVATE/'lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            command(*sys.argv[1:])
    except Exception:
        sys.exit('Commute control failed: '+STEP)
