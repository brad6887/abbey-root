"""Render with real Ansible file modules, never change users, devices or services."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import yaml

A = Path(__file__).resolve().parents[1]/'ansible'


def sandbox(root):
    role = root/'roles/portal_display'
    shutil.copytree(A/'roles/portal_display', role)
    shutil.copy(A/'playbooks/display.yml',root)
    (root/'inventory.yml').write_text('display_targets:\n  hosts:\n    fixture:\n      ansible_connection: local\n      ansible_become: false\n')
    (root/'ansible.cfg').write_text('[defaults]\ninventory=inventory.yml\nroles_path=roles\nretry_files_enabled=False\n')
    path = role/'tasks/main.yml'
    for directory in ('etc/systemd/system','etc/udev/rules.d','opt'):
        (root/directory).mkdir(parents=True,exist_ok=True)
    source = path.read_text().replace('/opt/abbey-display',str(root/'opt/abbey-display'))
    source = source.replace('/etc/',str(root/'etc')+'/').replace('stat.uid == 0','stat.uid == '+str(os.getuid()))

    def adapt(tasks):
        for t in tasks:
            if 'block' in t:
                adapt(t['block'])
                continue
            key, = [k for k in t if k.startswith('ansible.builtin.')]
            module = key.split('.')[-1]
            if module in ('copy','template','file','stat'):
                params = t[key]
                assert params.get('dest',params.get('path')).startswith(str(root)+'/')
                for item in ('owner','group'):
                    params.pop(item,None)
            elif module in ('debug','assert'):
                continue
            elif t.get('register') == 'display_access':
                # Exercise the real fail-closed Ansible predicate with fixture stdout/rc.
                t[key] = dict(argv=['/usr/bin/python3','-c',
                    "import sys; print(sys.argv[1]); sys.exit(int(sys.argv[2]))",
                    "{{ result | default('Kiosk I2C read and write denied') }}",
                    "{{ code | default('0') }}"])
            elif t.get('register') == 'display_uid':
                t[key] = '/usr/bin/echo 4321'
            elif module == 'command' and t[key].startswith('/usr/bin/grep -qx'):
                assert t[key].endswith(str(root/'opt/abbey-display/.managed'))
            else:
                del t[key]
                t['ansible.builtin.command'] = '/bin/false' if 'display_timer' == t.get('register') else '/bin/true'
                if t['ansible.builtin.command'] == '/bin/false':
                    t['ansible.builtin.command'] = 'python3 -c "exit(3)"'
                t['changed_when'] = False
    tasks = yaml.safe_load(source)
    adapt(tasks)
    path.write_text(yaml.safe_dump(tasks))

    def play(action, limit='fixture', strict=True, fail=False, check=False, changed=None, extra=None):
        args = ['ansible-playbook','display.yml','-e','display_action='+action]
        if extra:
            args.extend(['-e',extra])
        if check:
            args.append('--check')
        if limit:
            args.extend(['--limit',limit])
        proc = subprocess.run(args,cwd=root,env=dict(os.environ,ANSIBLE_CONFIG=str(root/'ansible.cfg'),
            ANSIBLE_HOST_KEY_CHECKING=str(strict)),text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        assert bool(proc.returncode) == fail, proc.stdout[-1200:]
        if changed is not None:
            assert 'changed='+str(changed)+' ' in proc.stdout, proc.stdout[-800:]
    play('status',changed=0)
    play('provision',limit='',fail=True)
    play('provision',limit='all',fail=True)
    play('provision',strict=False,fail=True)
    play('bad',fail=True)
    play('provision',check=True)
    base = root/'opt/abbey-display'
    assert not base.exists()
    play('provision')
    play('provision',changed=0)
    assert (base/'display.py').read_bytes() == (role/'files/display.py').read_bytes()
    import json
    assert json.loads((base/'policy.json').read_text()) == yaml.safe_load(
        (role/'defaults/main.yml').read_text())['display_policy']
    unit = (root/'etc/systemd/system/abbey-display.service').read_text()
    assert 'ProtectHome=tmpfs' in unit and 'NoNewPrivileges=yes' in unit
    assert [x for x in unit.splitlines() if x.startswith('Bind')] == [
        'BindReadOnlyPaths=-/run/user/4321/bus']
    gate = base/'enabled'
    for extra in ('result=unexpected','code=1','code=2','code=127'):
        play('enable',extra=extra,fail=True)
        assert not gate.exists()
    play('enable',check=True)
    assert not gate.exists()
    play('enable')
    play('enable',changed=0)
    assert gate.exists()
    play('disable')
    play('disable',changed=0)
    assert not gate.exists()
    play('enable')
    play('recover')
    assert not gate.exists()
    print('PASS display guards, rendering, check mode, repeat file operations, disable, recovery')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        sandbox(Path(directory))
