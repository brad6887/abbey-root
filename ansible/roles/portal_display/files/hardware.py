"""Only seat0's active kiosk and the single approved HDMI sink."""
import grp
import os
import tempfile
from pathlib import Path
import pwd
import re
import subprocess
import time

KIOSK = 'glass-kiosk'
INTERFACE = 'org.gnome.Mutter.DisplayConfig'
DRM = Path('/sys/class/drm')


def run(args, **options):
    return subprocess.run(args, check=True, timeout=6, capture_output=True,
                          text=True, **options).stdout.strip()


def session():
    user = pwd.getpwnam(KIOSK)
    if user.pw_uid < 1000:
        raise ValueError()
    sid = run(['loginctl', 'show-seat', 'seat0', '-p', 'ActiveSession', '--value'])
    if not re.fullmatch('[a-zA-Z0-9]+', sid):
        raise ValueError()
    props = run(['loginctl', 'show-session', sid, '-p', 'User', '-p', 'Class',
                 '-p', 'Active', '-p', 'Type', '-p', 'Remote', '-p', 'Seat'])
    if set(props.splitlines()) != {f'User={user.pw_uid}', 'Class=user', 'Active=yes',
                                  'Type=wayland', 'Remote=no', 'Seat=seat0'}:
        raise ValueError()
    return sid, user.pw_uid, user.pw_gid


class MissingBus(OSError):
    pass


def power(identity, mode=None):
    if identity != session() or mode not in (None, 0, 3):
        raise ValueError()
    _, uid, gid = identity
    if not Path(f'/run/user/{uid}/bus').is_socket():
        raise MissingBus()
    args = ['/usr/bin/busctl', f'--address=unix:path=/run/user/{uid}/bus',
            'get-property' if mode is None else 'set-property', INTERFACE,
            '/org/gnome/Mutter/DisplayConfig', INTERFACE, 'PowerSaveMode']
    if mode is not None:
        args += ['i', str(mode)]
    result = run(args, user=uid, group=gid, extra_groups=[], cwd='/',
                 env={'PATH':'/usr/bin:/bin', 'LANG':'C'})
    if mode is None:
        if result not in ('i 0', 'i 1', 'i 2', 'i 3'):
            raise ValueError()
        return int(result[-1])


def discover(root=DRM):
    connected = [s.parent for s in root.glob('card*-*/status')
                 if s.read_text().strip() == 'connected']
    if len(connected) != 1 or not re.fullmatch('card[0-9]+-HDMI-A-1', connected[0].name):
        raise ValueError()
    port = connected[0]
    data = (port/'edid').read_bytes()[:128]
    if (len(data) != 128 or sum(data) % 256 or data[:8] != bytes.fromhex('00ffffffffffff00')
            or data[8:10] != bytes.fromhex('1e6d') or int.from_bytes(data[10:12], 'little') != 23767
            or not any(data[i:i+5] == b'\0\0\0\xfc\0' and
                       data[i+5:i+18].strip() == b'LG FHD' for i in range(54, 126, 18))):
        raise ValueError()
    device = (port/'ddc').resolve(strict=True).name
    if not re.fullmatch('i2c-[0-9]+', device):
        raise ValueError()
    return device[4:]


def ddc(args):
    user = pwd.getpwnam("abbey-ddc")
    if user.pw_uid == 0:
        raise ValueError()
    with tempfile.TemporaryDirectory() as home:
        os.chown(home, user.pw_uid, user.pw_gid)
        return run(args, user=user.pw_uid, group=grp.getgrnam("i2c").gr_gid,
                   extra_groups=[], cwd="/", env={"PATH":"/usr/bin:/bin", "LC_ALL":"C", "HOME":home})


def brightness(identity, bus, value=None):
    if power(identity) != 0 or discover() != bus:
        raise ValueError()
    args = ['/usr/bin/ddcutil', '--bus', bus, '--terse']
    if value is not None:
        if type(value) is not int or not 1 <= value <= 100:
            raise ValueError()
        ddc(args+['setvcp', '10', str(value)])
        return
    result = ddc(args+['getvcp', '10'])
    match = re.fullmatch(r'VCP\s+10\s+C\s+([0-9]{1,3})\s+100', result)
    if not match or int(match[1]) > 100:
        raise ValueError()
    return int(match[1])


def reconcile(state, target, now, force=False):
    state.update(hardware=None, control='no active kiosk')
    try:
        identity = session()
        state['control'] = 'Mutter unavailable'
        current = power(identity)
        if target is None:
            if current != 3:
                power(identity, 3)
            state.update(control='sleep requested', retry=0)
            return
        if current != 0:
            power(identity, 0)
            time.sleep(4)
            state['retry'] = 0
        state['control'] = 'monitor discovery failed'
        if not force and now < state.get('retry', 0) <= now+300:
            state['control'] = 'DDC backoff'
            return
        bus = discover()
        state['control'] = 'DDC communication failed'
        actual = brightness(identity, bus)
        if actual != target:
            brightness(identity, bus, target)
            actual = brightness(identity, bus)
            if actual != target:
                raise ValueError()
        state.update(hardware=actual, control='awake', retry=0, failures=0)
    except MissingBus:
        state['control'] = 'kiosk bus inaccessible'
    except (ValueError, KeyError, OSError, subprocess.SubprocessError):
        if state['control'] in ('monitor discovery failed', 'DDC communication failed'):
            failures = min(4, state.get('failures', 0)+1)
            state.update(failures=failures, retry=now+min(300, 60*2**(failures-1)))
