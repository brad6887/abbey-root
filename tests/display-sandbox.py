"""Run explicitly on Ubuntu Dev with an active user bus and sudo. No DDC."""
import os
from pathlib import Path
import subprocess
import tempfile

files = Path(__file__).resolve().parents[1]/'ansible/roles/portal_display/files'
uid = os.getuid()
bus = Path(f'/run/user/{uid}/bus')
assert uid and bus.is_socket(), 'Run as a regular user with an active session bus'
unit = (files/'abbey-display.service').read_text().replace('{{ display_uid.stdout }}', str(uid))
with tempfile.TemporaryDirectory() as tmp:
    service = Path(tmp)/'abbey-display.service'
    service.write_text(unit)
    timer = service.with_suffix('.timer')
    timer.write_bytes((files/timer.name).read_bytes())
    watcher = service.with_suffix('.path')
    watcher.write_bytes((files/watcher.name).read_bytes())
    assert 'PartOf=abbey-display.timer' in watcher.read_text()
    assert 'Wants=abbey-display.path' in timer.read_text()
    subprocess.run(['systemd-analyze','verify',service,timer,watcher],check=True)

# Never copy ExecStart, gate or production runtime directory into the probe.
props = [line for line in unit.splitlines() if line.startswith(
    ('Protect','NoNewPrivileges=', 'Bind', 'Private', 'UMask=', 'Restrict'))]
assert 'ProtectHome=tmpfs' in props and 'NoNewPrivileges=yes' in props
assert [p for p in props if p.startswith('Bind')] == [f'BindReadOnlyPaths=-{bus}']
subprocess.run(['sudo','-n','systemd-run','--pipe','--wait','--collect','--quiet',
                *['--property='+p for p in props], '/usr/bin/python3','-IB','-c', '''
from pathlib import Path
import sys
bus = Path(sys.argv[1])
assert bus.is_socket()
assert list(bus.parent.iterdir()) == [bus]
assert list(Path('/run/user').iterdir()) == [bus.parent]
assert not list(Path('/home').iterdir()) and not list(Path('/root').iterdir())
''',bus],check=True)
print('PASS unit verification, bus-only bind and home isolation')
