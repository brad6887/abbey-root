"""Run only under the inactive kiosk UID on a private session bus."""
import os
from pathlib import Path
import subprocess
import sys

MEDIA = 'org.gnome.settings-daemon.plugins.media-keys'
BINDING = '/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/abbey/'
KEY = MEDIA + '.custom-keybinding:' + BINDING
SETTINGS = [
    ('org.gnome.desktop.session', 'idle-delay', 'uint32 0'),
    ('org.gnome.desktop.screensaver', 'lock-enabled', 'false'),
    ('org.gnome.settings-daemon.plugins.power', 'idle-dim', 'false'),
    ('org.gnome.settings-daemon.plugins.power', 'sleep-inactive-ac-type', "'nothing'"),
    ('org.gnome.settings-daemon.plugins.power', 'sleep-inactive-battery-type', "'nothing'"),
    ('org.gnome.shell', 'welcome-dialog-last-shown-version', "'50.1'"),
    (KEY, 'name', "'Exit Glass Onion'"),
    (KEY, 'binding', "'<Control><Alt><Shift>k'"),
    (KEY, 'command', "'/usr/bin/python3 -I -B /opt/abbey-kiosk/browser.py escape'"),
    (MEDIA, 'custom-keybindings', "['" + BINDING + "']"),
]


def configure(home, tools, display, apply):
    changed = False
    config = home / '.config'
    files = {
        config / 'monitors.xml': display,
        config / 'gnome-initial-setup-done': b'yes\n',
        config / 'gnome-initial-setup/upgrade-26.04-done': b'yes\n',
        home / 'snap/firefox/common/abbey-kiosk/user.js': (tools / 'user.js').read_bytes(),
    }
    for item in ['ubuntu-report-on-upgrade', 'update-notifier', 'user-dirs-update-gtk']:
        files[config / ('autostart/' + item + '.desktop')] = (
            b'[Desktop Entry]\nType=Application\nName=Kiosk override\nHidden=true\n')
    for path, content in files.items():
        if path.is_file() and path.read_bytes() == content:
            continue
        if not apply:
            raise ValueError('Provision kiosk files first')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        changed = True
    unit = 'glass-kiosk.service'
    user = config / 'systemd/user'
    if not (tools / unit).is_file():
        raise ValueError('Missing kiosk service')
    for link in [user / unit, user / 'graphical-session.target.wants' / unit]:
        if link.is_symlink() and link.readlink() == tools / unit:
            continue
        if not apply:
            raise ValueError('Missing kiosk user unit')
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(tools / unit)
        changed = True
    for schema, name, value in SETTINGS:
        def read():
            return subprocess.check_output(['gsettings', 'get', schema, name], text=True).strip()
        current = read()
        if current == value:
            continue
        if not apply or (name == 'custom-keybindings' and current != '@as []'):
            raise ValueError('Unexpected setting: ' + name)
        subprocess.run(['gsettings', 'set', schema, name, value], check=True)
        if read() != value:
            raise ValueError('Could not persist: ' + name)
        changed = True
    return changed


if __name__ == '__main__':
    home = Path.home()
    if os.getuid() == 0 or home != Path('/home/glass-kiosk') or home.stat().st_uid != os.getuid():
        sys.exit('Wrong kiosk identity')
    os.umask(0o077)
    if configure(home, Path('/opt/abbey-kiosk'), sys.stdin.buffer.read(), sys.argv[1] == 'provision'):
        print('changed')
