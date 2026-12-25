"""Local-only GDM transaction and monitor transfer. Never print monitor data."""
import configparser
import grp
import os
from pathlib import Path
import pwd
import re
import subprocess
import stat
import sys
import tempfile
import xml.etree.ElementTree as ET

USER = 'glass-kiosk'
HOME = Path('/home') / USER
TOOLS = Path('/opt/abbey-kiosk')
STATE = Path('/var/lib/abbey-kiosk')
GDM = Path('/etc/gdm3/custom.conf')
DENY = Path('/etc/ssh/sshd_config.d/40-abbey-kiosk.conf')
OWNER = 'Abbey managed Glass Onion kiosk'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def monitor(data):
    tree = ET.fromstring(data)
    base = './configuration/logicalmonitor'
    expected = {
        'primary': 'yes', 'scale': '1', 'transform/rotation': 'right',
        'transform/flipped': 'no', 'monitor/monitorspec/connector': 'HDMI-1',
        'monitor/monitorspec/vendor': 'GSM', 'monitor/monitorspec/product': 'LG FHD',
        'monitor/mode/width': '1920', 'monitor/mode/height': '1080',
    }
    require(tree.tag == 'monitors' and tree.get('version') == '2'
            and len(tree.findall('configuration')) == 1 and len(tree.findall(base)) == 1
            and len(tree.findall(base+'/monitor')) == 1, 'Expected one monitor')
    logical = tree.find(base)
    require(all(logical.findtext(k) == v for k, v in expected.items())
            and float(logical.findtext('monitor/mode/rate')) == 60
            and logical.findtext('monitor/monitorspec/serial'), 'Monitor mismatch')
    return data


def greeter(display, apply, directory=Path('/var/lib/gdm3/seat0/config')):
    # Pin the greeter directory. Never follow a greeter-controlled symlink
    # or replace an existing file, even if another writer races provisioning.
    flags = os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open('/', flags)
    try:
        for part in directory.parts[1:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        owner = os.fstat(fd)
        name = 'monitors.xml'
        try:
            source = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        except FileNotFoundError:
            if not apply:
                print('Greeter layout would be installed')
                return
            source = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=fd)
            with os.fdopen(source, 'wb') as out:
                out.write(display)
                out.flush()
                os.fchmod(source, 0o600)
                os.fchown(source, owner.st_uid, owner.st_gid)
            print('changed')
            return
        with os.fdopen(source, 'rb') as current:
            info = os.fstat(source)
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                    and stat.S_IMODE(info.st_mode) == 0o600
                    and (info.st_uid, info.st_gid) == (owner.st_uid, owner.st_gid)
                    and current.read(len(display)+1) == display,
                    'Unexpected greeter layout or permissions: review locally')
        print('Greeter layout matches')
    finally:
        os.close(fd)


def daemon(data):
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(data.decode())
    return parser['daemon']


def enabled_config(original):
    group = daemon(original)
    require(group.get('automaticlogin', '').strip() in ('', USER)
            and not group.getboolean('automaticloginenable', False)
            and not group.getboolean('timedloginenable', False), 'Existing login policy')
    out = []
    inside = False
    for line in original.splitlines(keepends=True):
        if line.strip().startswith(b'['):
            inside = line.strip() == b'[daemon]'
        if inside and re.match(rb'^\s*AutomaticLogin(?:Enable)?\s*=', line, re.I):
            continue
        out.append(line)
        if line.strip() == b'[daemon]':
            out.append(b'AutomaticLoginEnable=True\nAutomaticLogin=glass-kiosk\n')
    result = b''.join(out)
    require(daemon(result).getboolean('automaticloginenable') and
            daemon(result)['automaticlogin'] == USER, 'Invalid GDM configuration')
    return result


def atomic(path, data, mode):
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(data)
            os.fchmod(tmp.fileno(), mode)
        Path(tmp.name).replace(path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def transaction(action, apply, path=GDM, state=STATE):
    backup, flag = state/'custom.conf.original', state/'enabled'
    require(not path.is_symlink() and path.is_file(), 'Unexpected GDM path')
    current = path.read_bytes()
    if not backup.exists():
        require(action in ('provision', 'status'), 'Missing original GDM backup')
        original = current
    else:
        original = backup.read_bytes()
    enabled = enabled_config(original)
    require(current in (original, enabled), 'GDM drift: compare original before proceeding')
    print('Autologin:', current == enabled, 'startup:', flag.exists(), 'backup:', backup.exists())
    if action == 'status' or not apply:
        return
    if action == 'provision':
        if not backup.exists():
            atomic(backup, original, 0o600)
            print('changed')
        return
    desired = enabled if action == 'enable' else original
    if action == 'enable' and not flag.exists():
        atomic(flag, b'enabled\n', 0o644)
        print('changed')
    if current != desired:
        atomic(path, desired, path.stat().st_mode & 0o777)
        print('changed')
    if action != 'enable' and flag.exists():
        flag.unlink()
        print('changed')


def inspect_account(account, groups):
    require(account.pw_dir == str(HOME) and account.pw_gecos == OWNER
            and account.pw_uid >= 1000 and account.pw_shell == '/bin/bash'
            and set(groups) == {account.pw_gid}, 'Unmanaged or privileged kiosk account')


def account_info():
    try:
        account = pwd.getpwnam(USER)
    except KeyError:
        return None
    inspect_account(account, os.getgrouplist(USER, account.pw_gid))
    require(grp.getgrgid(account.pw_gid).gr_name == USER and not HOME.is_symlink()
            and HOME.stat().st_uid == account.pw_uid, 'Unexpected kiosk home or group')
    return account


def check_access():
    status = subprocess.check_output(['passwd', '-S', USER], text=True).split()
    require(status[1] == 'L', 'Kiosk password must remain locked')
    sudo = subprocess.run(['/usr/bin/sudo.ws', '-n', '-l', '-U', USER], capture_output=True, text=True,
                          env=dict(os.environ, LC_ALL='C'))
    denial = f'User {USER} is not allowed to run sudo on {os.uname().nodename}.'
    require(sudo.returncode in (0, 1) and
            (not sudo.stdout or not sudo.stderr) and
            (sudo.stdout or sudo.stderr) in (denial, denial+"\n"),
            'Kiosk sudo denial unverified')
    output = subprocess.check_output(['/usr/sbin/sshd', '-T', '-C',
                                      'user=glass-kiosk,host=localhost,addr=127.0.0.1'], text=True)
    require(any(row.startswith('denyusers ') and USER in row.split()[1:]
                for row in output.splitlines()), 'Kiosk SSH denial missing')


def setup(account, action, display):
    # No inherited administrative desktop bus or home. Only the validated
    # display bytes go to the kiosk UID, through stdin on the target.
    with tempfile.TemporaryDirectory() as runtime:
        os.chown(runtime, account.pw_uid, account.pw_gid)
        subprocess.run(['dbus-run-session', '--', '/usr/bin/python3', '-I', '-B',
                        str(TOOLS/'profile.py'), action], input=display, check=True,
                       cwd=HOME, user=account.pw_uid, group=account.pw_gid, extra_groups=[],
                       env=dict(HOME=str(HOME), USER=USER, LOGNAME=USER, PATH='/usr/bin:/bin',
                                XDG_RUNTIME_DIR=runtime, GSETTINGS_BACKEND='dconf'))


def main(action, mode, source):
    require(action in ('status','provision','enable','disable','recover'), 'Invalid action')
    apply = mode == 'apply'
    # Disarm even if an account check would prevent further management.
    if action in ('disable', 'recover'):
        transaction(action, apply)
        if action == 'disable':
            return
    account = account_info()
    print('Managed account:', bool(account))
    if action in ('recover', 'status'):
        if action == 'status':
            transaction(action, False)
            if account:
                check_access()
                print('Password locked, no sudo, SSH denied')
                runtime = Path('/run/user', str(account.pw_uid))
                print('Kiosk runtime present:', runtime.exists())
                if (runtime/'bus').exists():
                    subprocess.run(['systemctl', '--user', '--machine=glass-kiosk@.host',
                                    'show', 'glass-kiosk.service', '-p', 'ActiveState',
                                    '-p', 'SubState', '-p', 'NRestarts'], check=True)
        if action == 'recover' and apply and account:
            if Path('/run/user', str(account.pw_uid)).exists():
                subprocess.run(['loginctl', 'terminate-user', USER], check=True)
                print('changed')
        return
    require(account or action == 'provision', 'Provision first')
    if not account:
        require(not HOME.exists() and not HOME.is_symlink(), 'Unmanaged home')
        require(subprocess.run(['getent','group',USER], capture_output=True).returncode == 2,
                'Existing group')
        require(all(not p.exists() and not p.is_symlink() for p in (TOOLS, STATE)),
                'Existing kiosk paths')
        require(not DENY.is_symlink() and (not DENY.exists() or
                DENY.read_bytes() == b'DenyUsers glass-kiosk\n'), 'Existing SSH policy')
    else:
        require(not Path('/run/user', str(account.pw_uid)).exists(), 'Log kiosk out first')
        check_access()
    require(not Path(source).is_symlink() and Path(source).is_file(), 'Monitor source missing')
    display = monitor(Path(source).read_bytes())
    require(all(Path(p).exists() for p in (
        '/usr/sbin/runuser', '/usr/sbin/sshd', '/usr/bin/sudo.ws',
        '/usr/bin/gsettings', '/usr/share/wayland-sessions/ubuntu.desktop',
        '/usr/lib/systemd/user/org.gnome.SettingsDaemon.MediaKeys.service')),
        'Missing Ubuntu desktop or management prerequisites')
    require(Path('/snap/bin/firefox').exists() and Path('/usr/bin/gnome-session-quit').exists()
            and Path('/usr/bin/dbus-run-session').exists(), 'Missing desktop tools')
    require(Path('/srv/glass-onion/current/index.html').is_file(), 'Production release required')
    if action == 'enable':
        for name in ('browser.py', 'profile.py', 'user.js', 'glass-kiosk.service'):
            tool = TOOLS/name
            require(tool.is_file() and not tool.is_symlink() and tool.stat().st_uid == 0
                    and not tool.stat().st_mode & 0o022, 'Invalid managed tool')
        subprocess.run(['systemctl', 'is-active', '--quiet', 'glass-onion.service'], check=True)
    transaction(action, False)
    if action == 'provision':
        greeter(display, apply)
    if apply:
        require(account is not None, 'Missing user')
        setup(account, action, display)
        transaction(action, True)


if __name__ == '__main__':
    main(*sys.argv[1:])
