"""Run real provisioning file tasks with fake service/package operations on Rocky."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import yaml

ROLE = Path(__file__).resolve().parents[1]/'ansible/roles/portal'


def exercise(root):
    role = root/'roles/portal'
    shutil.copytree(ROLE, role)
    for directory in ('opt','run','srv','etc/systemd/system'):
        (root/directory).mkdir(parents=True)
    path = role/'tasks/provision.yml'
    source = path.read_text()
    for prefix in ('/opt/', '/run/', '/srv/', '/etc/'):
        source = source.replace(prefix, str(root)+prefix)
    tasks = yaml.safe_load(source)
    block = tasks[1]['block']
    for task in block:
        key, = (k for k in task if k.startswith('ansible.builtin.'))
        args = task[key]
        if key in ('ansible.builtin.copy','ansible.builtin.file'):
            target = args.get('dest',args.get('path'))
            if target == '{{ item }}':
                assert all(i.startswith(str(root)+'/') for i in task['loop'])
            else:
                assert str(root)+'/' in target
            if target.endswith('/run/glass-onion'):
                assert args['owner'] == args['group'] == 'www-data'
            for k in ('owner','group'):
                args.pop(k,None)
        elif key == 'ansible.builtin.command':
            assert 'nginx -t' in args
            task[key] = '/bin/grep -q worker_processes '+str(root/'opt/glass-onion/nginx.candidate')
        elif key == 'ansible.builtin.systemd_service':
            del task[key]
            task['ansible.builtin.debug'] = dict(msg=args.get('state','reload units'))
        elif key in ('ansible.builtin.apt','ansible.builtin.wait_for'):
            del task[key]
            task['ansible.builtin.debug'] = dict(msg=key)
        else:
            assert key == 'ansible.builtin.set_fact'
    path.write_text(yaml.safe_dump(tasks[1:]))
    (role/'tasks/main.yml').write_text('''- stat: {path: /opt/glass-onion/activate.py}
  register: portal_tool
- import_tasks: provision.yml
'''.replace('/opt/',str(root)+'/opt/'))
    (root/'play.yml').write_text('- hosts: localhost\n  gather_facts: false\n  roles: [portal]\n')
    (root/'ansible.cfg').write_text('[defaults]\nretry_files_enabled=False\n')

    def play(restarts='', check=False, fail=False, unchanged=False, reload=False):
        args = ['ansible-playbook','-i','localhost,','-c','local','play.yml']
        if check:
            args.append('--check')
        result = subprocess.run(args,cwd=root,text=True,stderr=subprocess.STDOUT,
            stdout=subprocess.PIPE,env=dict(os.environ,ANSIBLE_CONFIG=str(root/'ansible.cfg')))
        out = result.stdout
        assert bool(result.returncode) == fail, out[-1400:]
        if fail:
            assert 'Test candidate before replacement' in out and 'Start independent' not in out
            return
        if unchanged:
            assert 'changed=0 ' in out, out[-500:]
        assert ('reload units' in out) == reload, out[-1300:]
        for flag,name in [('r','glass-onion-nws.service'),('n','glass-onion.service')]:
            assert (name+' restart' in out) == (flag in restarts), out[-1400:]
        assert out.count('"msg": "restarted"') == len(restarts), out[-1400:]

    runtime = root/'run/glass-onion'
    files = root/'opt/glass-onion'
    play(check=True,unchanged=True)
    assert not runtime.exists()
    play('rn',reload=True)
    assert runtime.stat().st_mode & 0o777 == 0o750
    play(unchanged=True)
    runtime.chmod(0o755)
    (files/'relay.py').write_text('# drift')
    play('r',check=True)
    assert runtime.stat().st_mode & 0o777 == 0o755 and (files/'relay.py').read_text() == '# drift'
    play('r')
    assert runtime.stat().st_mode & 0o777 == 0o750
    (files/'nginx.conf').write_text('# drift')
    play('n')
    (files/'alert_state.py').unlink()
    (root/'etc/systemd/system/glass-onion.service').write_text('# old unit')
    play('rn',check=True)
    play('rn',reload=True)
    play(unchanged=True)
    config = files/'nginx.conf'
    good = config.read_bytes()
    (role/'files/nginx.conf').write_text('invalid')
    play(fail=True)
    assert config.read_bytes() == good
    print('PASS provisioning, drift preview, restart selection, repeat convergence and invalid candidate')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        exercise(Path(directory))
