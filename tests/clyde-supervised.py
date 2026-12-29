"""Guest-only combined rehearsal. See docs/runbooks/clyde-dialogue.md."""
import hashlib
import json
import os
from pathlib import Path
import pwd
import socket
import subprocess
import time

ROOT = Path('/root')
UNIT = 'clyde-voice.service'
SOCK = Path('/run/clyde-voice/request.sock')
BASE = Path('/etc/clyde/credentials')
HOST = 'ubuntu-dev01'
AI = 'ai-worker01'
DIGEST = '99899cbb6f23cd2980459d9208c8f3b0dbd243d673612598e9c253bda992e8be'
REV = '718783342ad29481ca989f8b05cac4d8a1a09c68'
EXPORT = Path('/var/lib/abbey/clyde') / REV
A, B = 'a'*16, 'b'*16


def run(*cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, timeout=180, **kw).stdout.decode().strip()


def prop(name):
    return run('systemctl', 'show', UNIT, '-p', name, '--value')


def guard():
    if not __debug__:
        raise RuntimeError('assertions required')
    assert os.getuid() == 0 and Path.cwd() == ROOT
    assert run('systemd-detect-virt', '--container') == 'systemd-nspawn'
    assert socket.gethostname().startswith('clyde-h3-') and os.listdir('/sys/class/net') == ['lo']
    assert socket.gethostbyname(AI) == '127.0.0.1'
    assert Path('/proc/1/comm').read_text().strip() == 'systemd'
    assert Path('/run/clyde-h3-disposable').is_file()


def manifest(names):
    files = {}
    for name in names.split():
        filename = name+'.py'
        data = (ROOT/'voice'/filename).read_bytes()
        (EXPORT/filename).write_bytes(data)
        files[filename] = hashlib.sha256(data).hexdigest()
    return files


def public(path):
    return ' '.join(path.read_text().split()[:2])


def play(action, generation=A, keys=(), *, repeat=False, check=False):
    guard()
    client = not keys
    target = HOST if client else AI
    variables = dict(voice_release=REV, clyde_release=REV, voice_assets_sha256=DIGEST,
                     ansible_python_interpreter='/usr/bin/python3', clyde_generation=generation,
                     clyde_pin=public(Path('/etc/ssh/ssh_host_ed25519_key.pub')),
                     voice_manifest=manifest('conversation isolated_service model_turn piper_audio transport'),
                     clyde_manifest=manifest('conversation dialogue transport'))
    if action == 'stage':
        role = dict(name='clyde_dialogue', tasks_from='credentials')
        variables.update(clyde_owner='root', clyde_group_name='root', clyde_key_dir=str(BASE/generation))
    elif client:
        role = dict(name='clyde_voice')
        variables.update(voice_action=action)
    else:
        role = dict(name='clyde_dialogue')
        variables.update(clyde_action=action)
        if action not in ('remove','revoke'):
            variables.update(clyde_keys=[public(BASE/k/'key.pub') for k in keys])
    plan = [dict(hosts=target, gather_facts=False, vars=variables, tasks=[dict(include_role=role)])]
    cmd = ['ansible-playbook','-i','/run/inventory','--limit',target,'/run/plan.json']
    if check:
        cmd.append('--check')
    Path("/run/plan.json").write_text(json.dumps(plan))
    result = subprocess.run(cmd,text=True,capture_output=True,timeout=240)
    lines = result.stdout.splitlines()
    print(target,action, 'check' if check else 'apply', result.returncode, flush=True)
    if result.returncode or (repeat and 'changed=0' not in result.stdout):
        print([s for s in lines if s.startswith('TASK')][-3:],flush=True)
        raise RuntimeError(action)


def setup():
    assert run('systemctl','is-system-running') == 'running'
    assert (ROOT/'ansible/roles/clyde_voice/files/clyde-voice.service').is_file()
    assert not Path('/var/lib/clyde-dialogue').exists()
    assert not BASE.exists() and not (Path('/etc/systemd/system')/UNIT).exists()
    EXPORT.mkdir(parents=True)
    Path('/run/inventory').write_text(''.join(h+' ansible_host=127.0.0.1 ansible_connection=local\n'
                                               for h in (HOST,AI)))
    play('install')
    play('install',repeat=True)
    play('assets',check=True)
    play('assets')
    play('assets',repeat=True)
    play('stage')
    play('install',keys=[A])
    play('audit',keys=[A])
    play('audit')
    assert not SOCK.exists() and not (BASE/'active').exists()
    play('activate')
    play('audit')



# This client is passed via -c to system Python under the worker UID.
CLIENT = r"""
import sys, os, socket, struct, time, secrets, base64, json, wave, io, array
sys.path.insert(0,'/opt/clyde/voice')
from transport import frame, envelope, validate_result, encode
from model_turn import QUESTIONS, render
from pathlib import Path
sys.path.insert(0,'/opt/clyde/voice/assets/voice')
def sample(text):
    with wave.open(io.BytesIO(render(text, Path('/opt/clyde/voice/assets/alan.onnx')))) as audio:
        data = array.array('h', audio.readframes(audio.getnframes()))
        hz = audio.getframerate()
        pcm = array.array('h',(data[int(i*hz/16000)] for i in range(int(len(data)*16000/hz))))
        return base64.b64encode(pcm).decode()
history=[]
mode=sys.argv[1]
for i,q in enumerate(QUESTIONS[:2 if mode=='context' else 1]):
    body=encode(dict(pcm=sample(q),history=history))
    nonce=secrets.token_hex(16)
    conn=socket.socket(socket.AF_UNIX)
    conn.settimeout(61)
    conn.connect('/run/clyde-voice/request.sock')
    start=time.monotonic()
    conn.sendall(frame(envelope(nonce,.2 if mode=='deadline' else 60,body)))
    if mode=='disconnect':
        while time.monotonic()-start < 15:
            if json.loads(Path('/run/clyde-voice/timing').read_bytes())['stage']=='dialogue':
                time.sleep(.8)
                conn.close()
                break
            time.sleep(.05)
        else:
            raise AssertionError('no dialogue stage')
        break
    if mode=='cancel':
        time.sleep(.18)
        conn.close()
        break
    with conn.makefile('rb') as src:
        header=src.read(4)
        if mode in ('deadline','denied'):
            assert not header and time.monotonic()-start < (3 if mode=='deadline' else 18)
            break
        length,=struct.unpack('>I',header)
        assert length <= 2**21+8196
        result=src.read(length)
        assert not src.read(1)
        pair=validate_result(result,nonce)
        assert ('paris','seine')[i] in pair[1].lower()
        offset=4+struct.unpack('>I',result[:4])[0]
        with wave.open(io.BytesIO(result[offset:])) as audio:
            assert max(array.array('h',audio.readframes(audio.getnframes())))>100
        history.append(pair)
        print('verified',i+1,round(time.monotonic()-start,3),Path('/run/clyde-voice/timing').read_text())
    conn.close()
"""


def client(mode):
    try:
        print(mode,run('runuser','-u','clyde-voice','--','env','-i','PATH=/usr/bin:/bin',
                   'OPENBLAS_NUM_THREADS=1','OMP_NUM_THREADS=2','/usr/bin/python3','-IB','-c',CLIENT,mode),
          flush=True)
    except subprocess.CalledProcessError as error:
        raise RuntimeError(mode, error.stderr.decode().splitlines()[-1][:80]) from None


def synthetic():
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import threading

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_POST(self):
            assert self.path == '/api/chat'
            size = int(self.headers['Content-Length'])
            assert 0 < size <= 65536
            data = json.loads(self.rfile.read(size))
            assert data['model'] == 'qwen3:8b' and data['think'] is False
            assert data['options']['num_predict'] == 160
            messages = data['messages']
            question = messages[-1]['content'].lower()
            if 'river' in question and 'city' in question:
                assert len(messages)==10 and messages[-2]['content']=='Paris.'
                assert 'france' in messages[-3]['content'].lower()
                reply = 'The Seine.'
            else:
                assert 'france' in question and 'capital' in question
                reply = 'Paris.'
            if self.server.pause:
                self.connection.settimeout(5)
                if self.connection.recv(1) == b'':
                    self.server.disconnected.set()
                return
            body = json.dumps(dict(done=True, model=data['model'],
                                   message=dict(role='assistant',content=reply))).encode()
            self.send_response(200)
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = HTTPServer(('127.0.0.1',11434),Handler)
    server.pause = False
    server.disconnected = threading.Event()
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server


def running():
    assert Path('/etc/systemd/system/clyde-voice.service').read_bytes() == (
        ROOT/'ansible/roles/clyde_voice/files/clyde-voice.service').read_bytes()
    for _ in range(100):
        if SOCK.is_socket() and prop('ActiveState')=='active':
            break
        time.sleep(.1)
    pid = int(prop('MainPID'))
    user = pwd.getpwnam('clyde-voice')
    assert pid and Path('/proc',str(pid)).stat().st_uid == user.pw_uid
    assert Path('/proc',str(pid),'cmdline').read_bytes().split(b'\0')[:-1] == [
        b'/usr/bin/python3', b'-IB', b'/opt/clyde/voice/isolated_service.py', b'managed']
    for p,mode in ((SOCK,0o660),(SOCK.parent,0o750),(SOCK.parent/'private/key',0o400)):
        assert p.stat().st_uid == user.pw_uid and p.stat().st_gid == user.pw_gid
        assert p.stat().st_mode & 0o777 == mode
    for field,expected in dict(MemoryMax='1610612736',TasksMax='64',RestartUSec='5s',
                               StartLimitBurst='3',StartLimitIntervalUSec='1min',
                               CPUQuotaPerSecUSec='2s').items():
        assert prop(field)==expected,field
    group = Path('/sys/fs/cgroup')/prop('ControlGroup').lstrip('/')
    limits = [(group/f).read_text().strip() for f in ('cpu.max','memory.max','pids.max')]
    assert limits==['200000 100000','1610612736','64']
    print('verified managed PID',pid,'peak', (group/'memory.peak').read_text().strip(),
          'CPU ns',prop('CPUUsageNSec'),flush=True)
    return pid


def deny(*opts, key=None, pins=None, remote=('clyde-dialogue-v1',), expected=b'Permission denied'):
    cmd=['ssh','-F','/dev/null','-T','-oBatchMode=yes','-oIdentityAgent=none',
         '-oIdentitiesOnly=yes','-oStrictHostKeyChecking=yes','-oGlobalKnownHostsFile=/dev/null',
         '-oUserKnownHostsFile='+str(pins or BASE/'active/pins'),'-i',str(key or BASE/'active/key'),
         *opts,'clyde-dialogue@ai-worker01',*remote]
    r=subprocess.run(cmd,input=b'',capture_output=True,timeout=8)
    assert r.returncode and not r.stdout and expected in r.stderr
    if expected==b'':
        assert r.returncode==1


def security():
    running()
    for name in ('clyde-voice','clyde-dialogue'):
        user=pwd.getpwnam(name)
        assert user.pw_uid>0 and os.getgrouplist(name,user.pw_gid)==[user.pw_gid]
        assert run('passwd','-S',name).split()[1]=='L'
        assert subprocess.run(['runuser','-u',name,'--','sudo','-n','id'],capture_output=True).returncode
    creds = Path('/run/credentials')/UNIT
    for f in ('key','pins'):
        assert (creds/f).read_bytes()==(BASE/'active'/f).read_bytes()
        assert subprocess.run(['runuser','-u','clyde-dialogue','--','test','-r',creds/f]).returncode==1
    assert subprocess.run(['runuser','-u','clyde-dialogue','--','test','-r',SOCK.parent/'private/key']).returncode==1
    # Root can traverse the directory but must still fail the peer UID check.
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(1)
        s.connect(str(SOCK))
        assert s.recv(1)==b''
    assert subprocess.run(['runuser','-u','clyde-dialogue','--','test','-w',SOCK]).returncode==1
    wrong=Path('/run/clyde-unrelated')
    if not wrong.exists():
        run('ssh-keygen','-q','-t','ed25519','-N','','-f',wrong)
    pins=Path('/run/wrong-pins')
    pins.write_text(AI+' '+public(wrong.with_suffix('.pub'))+'\n')
    deny(key=wrong)
    deny('-b','127.0.0.2')
    deny(pins=pins,expected=b'Host key verification failed')
    deny('-oPubkeyAuthentication=no')
    deny(remote=('id',),expected=b'')
    deny(remote=(),expected=b'')
    deny('-oExitOnForwardFailure=yes','-N','-R','127.0.0.1:0:127.0.0.1:22',
         remote=(),expected=b'remote port forwarding failed')
    print('account, credential, peer and SSH negative checks passed',flush=True)


def restart():
    old=running()
    run('systemctl','restart',UNIT)
    assert running()!=old and not Path('/proc',str(old)).exists()


def stopped():
    assert prop('ActiveState')=='inactive' and prop('UnitFileState')=='disabled'
    assert not (BASE/'active').is_symlink() and not SOCK.exists()
    assert not (Path('/run/credentials')/UNIT).exists()
    assert not (SOCK.parent/'private/key').exists()


def turns():
    server=synthetic()
    try:
        client('context')
        running()
        for mode in ('cancel','deadline'):
            client(mode)
            time.sleep(.6)
            assert prop('TasksCurrent')=='1'
            assert json.loads((SOCK.parent/'timing').read_bytes())['stage']=='recognize'
        server.pause = True
        client('disconnect')
        assert server.disconnected.wait(5)
        server.pause = False
        assert prop('TasksCurrent')=='1'
        client('fresh')
    finally:
        server.shutdown()
        server.server_close()


def rotate():
    server=synthetic()
    try:
        play('stage',B)
        play('rotate',keys=[A,B])
        client('original')
        old=running()
        play('activate',B)
        assert old!=running()
        assert (BASE/'active').resolve()==BASE/B
        client('replacement')
        play('rotate',keys=[B])
        deny(key=BASE/A/'key')
        client('retained')
        play('revoke',keys=[B])
        deny(key=BASE/B/'key')
        client('denied')
        play('withdraw')
        stopped()
        play('audit',B)
        play('rotate',keys=[B])
        # Missing trust must stop activation before selecting the credential.
        for field in ('pins','key'):
            path=BASE/B/field
            hidden=path.with_suffix('.saved')
            path.rename(hidden)
            try:
                try:
                    play('activate',B)
                except RuntimeError:
                    stopped()
                else:
                    raise AssertionError('accepted missing credential')
            finally:
                hidden.rename(path)
        play('activate',B)
        play('audit',B)
        running()
        client('recovered')
    finally:
        server.shutdown()
        server.server_close()


def retire():
    play('revoke',keys=[B])
    play('withdraw')
    stopped()
    play('purge',A)
    play('purge',B)
    play('remove')
    play('remove',keys=[B])
    for name in ('clyde-voice','clyde-dialogue'):
        try:
            pwd.getpwnam(name)
        except KeyError:
            continue
        raise AssertionError(name)
    assert not list(BASE.iterdir())
    assert not Path('/etc/systemd/system/clyde-voice.service').exists()
    assert not Path('/var/lib/clyde-dialogue/.ssh/authorized_keys').exists()
    print('accounts, selection, system unit and credentials removed')


if __name__ == '__main__':
    guard()
    os.umask(0o077)
    os.environ.update(ANSIBLE_ROLES_PATH='/root/ansible/roles',ANSIBLE_NOCOLOR='1',
                      ANSIBLE_PIPELINING='True',ANSIBLE_HOST_KEY_CHECKING='True')
    setup()
    security()
    restart()
    turns()
    rotate()
    retire()
