"""Rocky localhost only. Exercise actual file and release operations in an empty root."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import yaml

A = Path(__file__).resolve().parents[1]/'ansible'


def test(root, bundle):
    role = root/'roles/portal_commute'
    shutil.copytree(A/'roles/portal_commute', role)
    shutil.copyfile(A/'playbooks/commute.yml', root/'play.yml')
    (root/'inventory.yml').write_text('commute_targets:\n  hosts:\n    glass-onion:\n      ansible_connection: local\n      ansible_become: false\n')
    (root/'ansible.cfg').write_text('[defaults]\ninventory=inventory.yml\nroles_path=roles\nretry_files_enabled=False\n')
    for directory in ('etc/systemd/system', 'var/lib', 'opt', 'portal-artifacts'):
        (root/directory).mkdir(parents=True)
    for path in (role/'tasks/main.yml', role/'tasks/provision.yml', role/'files/release.py'):
        text = path.read_text().replace("{{ lookup('env','HOME') }}", str(root))
        for prefix in ('/etc/', '/opt/', '/var/lib/'):
            text = text.replace(prefix, str(root)+prefix)
        if path.suffix == '.yml':
            tasks = yaml.safe_load(text)
            for task in tasks:
                for item in task.get('block', [task]):
                    if 'ansible.builtin.command' in item and 'register' in item and item['register']=='running':
                        item['ansible.builtin.command'] = '/bin/echo inactive'
                    for name in ('user','group','systemd_service','uri','shell'):
                        key = 'ansible.builtin.'+name
                        if key in item:
                            del item[key]
                            item.pop("args", None)
                            item['ansible.builtin.debug'] = dict(msg=name)
                    for name in ('copy','file'):
                        args = item.get('ansible.builtin.'+name)
                        if args:
                            args.pop('owner',None)
                            args.pop('group',None)
                            assert str(root) in str(args.get('dest',args.get('path'))) or (
                                item.get('loop') and all(str(root) in str(x) for x in item['loop']))
            text = yaml.safe_dump(tasks)
        path.write_text(text)
    body = bundle.read_bytes()
    rev = json.loads(body)[0]
    sha = hashlib.sha256(body).hexdigest()
    (root/'portal-artifacts'/(sha+'.commute')).write_bytes(body)

    def play(action, check=False, expect=None, reject=False, limit=True, digest=sha, strict=True):
        args = ['ansible-playbook','play.yml','-e',json.dumps(dict(
            commute_action=action, commute_revision=rev, commute_sha256=digest))]
        if check:
            args.append('--check')
        if limit:
            args.extend(['--limit','glass-onion'])
        r = subprocess.run(args, cwd=root, capture_output=True, text=True,
                           env=dict(os.environ, ANSIBLE_CONFIG=str(root/'ansible.cfg'),
                                    ANSIBLE_HOST_KEY_CHECKING=str(strict)))
        assert bool(r.returncode)==reject, (action,r.stdout[-1300:],r.stderr[-400:])
        if reject:
            assert 'Require strict checking' in r.stdout and 'TASK [portal_commute' not in r.stdout
        if expect is not None:
            assert 'changed='+str(expect)+' ' in r.stdout, r.stdout[-700:]

    play('provision',limit=False,reject=True)
    play('provision',strict=False,reject=True)
    base = root/'opt/glass-commute'
    play('provision',True)
    assert not base.exists()
    play('provision')
    ledger = root/'var/lib/glass-commute/account.sqlite'
    ledger.write_bytes(b'preserve')
    play('provision',True,0)
    play('provision',expect=0)
    play('deploy',True)
    assert not (base/'current').exists()
    play('deploy')
    play('deploy',expect=0)
    subprocess.run(['python3','-IB',base/'release.py','inspect'],check=True)
    play('rollback',True,0)
    play('disable',expect=0)
    assert ledger.read_bytes()==b'preserve' and (base/'current').resolve().name==sha
    print('PASS isolated provision, check, deploy, repeat, targeting, ledger preservation')


with tempfile.TemporaryDirectory() as directory:
    test(Path(directory), A.parent/'sample.commute')
