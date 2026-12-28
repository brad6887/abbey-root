"""Local-only grant and credential preparation. Never execute the managed play."""
import getpass
import grp
import json
import os
from pathlib import Path
import subprocess
import tempfile

BASE = Path(__file__).resolve().parents[1]
runner = BASE/'.abbey/validation/contributor/venv/bin/ansible-playbook'
assert __debug__ and os.getuid() != 0
with tempfile.TemporaryDirectory(prefix='clyde-policy-') as folder:
    root = Path(folder)
    (root/'ansible.cfg').write_text('[defaults]\n')
    env = dict(PATH='/usr/bin:/bin',HOME=folder,ANSIBLE_CONFIG=folder+'/ansible.cfg',
               ANSIBLE_ROLES_PATH=str(BASE/'ansible/roles'))
    (root/'inventory').write_text('ai-worker01 ansible_connection=local\nubuntu-dev01 ansible_connection=local\n')
    subprocess.run([runner,'-i',root/'inventory','--syntax-check',
                    BASE/'ansible/playbooks/clyde-dialogue.yml'],cwd=root,env=env,check=True)
    subprocess.run([runner,'-i',root/'inventory','--syntax-check',
                    BASE/'ansible/playbooks/clyde-credential.yml'],cwd=root,env=env,check=True)
    grant = root/'allowed'
    keys = []
    for name in ('first','second'):
        subprocess.run(['/usr/bin/ssh-keygen','-q','-t','ed25519','-N','','-f',root/name],
                       check=True,stdin=-3)
        keys.append(' '.join((root/(name+'.pub')).read_text().split()[:2]))
    play = root/'test.yml'
    play.write_text("""- hosts: localhost
  gather_facts: false
  connection: local
  become: false
  tasks:
    - ansible.builtin.include_role:
        name: clyde_dialogue
        tasks_from: grants
    - ansible.builtin.assert:
        that: clyde_grant.changed == expected
""")

    def render(values, changed, *, source='192.0.2.10', action='rotate', fail=False):
        args = dict(clyde_owner=getpass.getuser(),clyde_group_name=grp.getgrgid(os.getgid()).gr_name,
                    clyde_grant_path=str(grant),clyde_keys=values,clyde_source=source,
                    clyde_action=action,expected=changed,ansible_python_interpreter='/usr/bin/python3')
        p = subprocess.run([runner,'-i','localhost,',play,'-e',json.dumps(args)],
                           cwd=root,env=env,stdout=-1,stderr=-1,timeout=25)
        assert (p.returncode == 0) == (not fail), (action,len(values),p.returncode)
        if not fail:
            assert grant.stat().st_mode & 0o777 == 0o640
            assert grant.read_text().splitlines() == [
                f'restrict,from="{source}",command="clyde-dialogue-v1" {key}' for key in values]

    render(keys[:1],True)
    render(keys[:1],False)
    render(keys[:1],False,action='audit')
    original = grant.read_bytes()
    render(keys,False,action='audit',fail=True)
    render(keys,False,source='*',fail=True)
    render([keys[0]+'\nother'],False,fail=True)
    assert grant.read_bytes() == original
    render(keys,True)
    render(keys[1:],True)
    render(keys[1:],False)
    print('Syntax, source validation, idempotence, read-only drift, overlap and removal passed')
    play.write_text("""- hosts: localhost
  gather_facts: false
  connection: local
  become: false
  tasks:
    - ansible.builtin.include_role:
        name: clyde_dialogue
        tasks_from: credentials
""")
    generation = root/'credentials'/'generation'
    def prepare(pin, fail=False):
        args = dict(clyde_owner=getpass.getuser(),clyde_group_name=grp.getgrgid(os.getgid()).gr_name,
                    clyde_key_dir=str(generation),clyde_pin=pin,ansible_python_interpreter='/usr/bin/python3')
        result = subprocess.run([runner,'-i','localhost,',play,'-e',json.dumps(args)],
                                cwd=root,env=env,stdout=-1,stderr=-1,timeout=30)
        assert (result.returncode == 0) == (not fail), result.returncode
        return b'changed=0' in result.stdout
    prepare(keys[0])
    assert (generation/'key').stat().st_mode & 0o777 == 0o600
    assert not (generation/'dialogue.conf').exists()
    assert (generation/'pins').read_text() == 'ai-worker01 '+keys[0]+'\n'
    assert prepare(keys[0])
    prepare(keys[1],fail=True)
    (generation/'key.pub').write_text(keys[1]+'\n')
    prepare(keys[0],fail=True)
    print('Disposable key generation, repeat, pin drift and sidecar checks passed')
