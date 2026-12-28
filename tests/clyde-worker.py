"""Run only inside the networkless Abbey test image, never on the host."""
import grp
import hashlib
import json
import os
from pathlib import Path
import pwd
import subprocess

assert __debug__ and Path('/.dockerenv').exists() and os.getuid() == 0
assert os.environ['CLYDE_DISPOSABLE'] == 'worker-test' and os.listdir('/sys/class/net') == ['lo']
assert not Path('/run/systemd/system').exists()
account = 'clyde-voice'
unit = Path('/etc/systemd/system/clyde-voice.service')
unit.parent.mkdir(parents=True,exist_ok=True)
base = Path('/etc/clyde/credentials')
assert not unit.exists() and not base.exists()
original = {p.pw_name:p for p in pwd.getpwall()}
assert account not in original
os.environ['ANSIBLE_ROLES_PATH'] = '/roles'
os.environ['ANSIBLE_NOCOLOR'] = '1'
os.environ['ANSIBLE_LOCAL_TEMP'] = '/tmp/ansible'
inventory = Path('/tmp/inventory')
inventory.write_text('ubuntu-dev01 ansible_connection=local\n')
subprocess.run(['ansible-playbook','-i',inventory,'--syntax-check','/play.yml'],check=True)
subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f','/tmp/host'],check=True)
pin = ' '.join(Path('/tmp/host.pub').read_text().split()[:2])
a,b = 'a'*16,'b'*16
release = 'a'*40
export = Path('/var/lib/abbey/clyde')/release
export.mkdir(parents=True)
manifest = {}
for name in ['isolated_service.py','model_turn.py','conversation.py','piper_audio.py','transport.py']:
    (export/name).write_text('# inert test module')
    manifest[name] = hashlib.sha256((export/name).read_bytes()).hexdigest()
assets = Path('/opt/clyde/voice/assets')
for name in ('talk','voice','base.en'):
    (assets/name).mkdir(parents=True)
for name in ('base.en/model.bin','alan.onnx','alan.onnx.json'):
    (assets/name).write_bytes(b'fixture')

def apply(*tasks, generation=a, action='install', inactive=True, fail=False, repeat=False):
    # PID 1 is not systemd here. The separate private-network test covers
    # actual credential mounts, stop/restart and SSH admission.
    steps = [dict(include_role=dict(name='clyde_dialogue' if task=='credentials'
                                    else 'clyde_voice',tasks_from=task)) for task in tasks]
    variables = dict(voice_release=release,voice_manifest=manifest,voice_action=action,clyde_generation=generation,clyde_pin=pin,
                     clyde_key_dir=str(base/generation),clyde_owner='root',clyde_group_name='root',
                     voice_status=dict(stdout_lines=['ActiveState=inactive','UnitFileState=disabled']
                                       if inactive else ['ActiveState=active','UnitFileState=enabled']),
                     voice_active=dict(stat=dict(exists=(base/'active').is_symlink())),
                     ansible_python_interpreter='/usr/bin/python3')
    play = Path('/tmp/tasks.json')
    play.write_text(json.dumps([dict(hosts='localhost',connection='local',gather_facts=False,
                                     vars=variables,tasks=steps)]))
    result = subprocess.run(['ansible-playbook','-i','localhost,',play],stdout=-1,stderr=-1,timeout=60)
    if bool(result.returncode) != fail or (repeat and b'changed=0' not in result.stdout):
        print([s[:110] for s in result.stdout.decode().splitlines() if s.startswith(('TASK','PLAY RECAP','localhost'))][-4:])
        raise AssertionError(tasks)

for cycle in range(2):
    apply('identity','export','provision','release')
    person = pwd.getpwnam(account)
    assert person.pw_uid != 0 and person.pw_shell == '/usr/sbin/nologin'
    assert os.getgrouplist(account,person.pw_gid) == [person.pw_gid]
    assert grp.getgrgid(person.pw_gid).gr_name == account
    assert subprocess.check_output(['passwd','-S',account]).split()[1] == b'L'
    policy = subprocess.run(['sudo','-n','-l','-U',account],stdout=-1,stderr=-2)
    assert b'not allowed to run sudo' in policy.stdout
    assert subprocess.run(['runuser','-u',account,'--','sudo','-n','id'],stdout=-3,stderr=-3).returncode != 0
    assert subprocess.run(['su','-',account,'-c','true'],stdout=-3,stderr=-3).returncode != 0
    assert unit.stat().st_uid == 0 and unit.stat().st_mode & 0o777 == 0o644
    apply('identity','export','provision','release',repeat=True)
    apply('credentials','validate')
    assert not (base/'active').is_symlink()
    assert subprocess.run(['runuser','-u',account,'--','test','-r',base/a/'key']).returncode != 0
    apply('validate','select')
    assert (base/'active').resolve() == base/a
    apply('validate','select',repeat=True)
    apply('purge',fail=True)
    apply('credentials','validate','select',generation=b)
    assert (base/'active').resolve() == base/b
    apply('retire',fail=True)
    apply('deselect')
    extra = base/a/'unrelated'
    extra.touch()
    apply('purge',generation=a,fail=True)
    assert extra.exists()
    extra.unlink()
    apply('purge',generation=a)
    apply('purge',generation=b)
    apply('retire')
    assert not list(base.iterdir()) and not unit.exists()
    assert not (assets.parent/'isolated_service.py').exists() and assets.is_dir()
    assert {p.pw_name:p for p in pwd.getpwall()} == original
    assert account not in {g.gr_name for g in grp.getgrall()}
    print('Disposable account, permissions, unit, staging, selection and retirement passed',cycle+1,flush=True)
