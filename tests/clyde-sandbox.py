"""Ubuntu Dev only. Transient system units, numeric test UIDs, no host accounts."""
import json
import os
from pathlib import Path
import pwd
import grp
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
import sys

BASE = Path(__file__).resolve().parents[1]
APP = BASE.parent/'glass-onion/voice'
name = 'clyde-'+secrets.token_hex(5)
roles = ['relay','dialogue','worker','broker']
ids = {}
ports = dict(relay=21421, dialogue=21422)
targets = dict(broker='relay', worker='dialogue')
peers = dict(broker='proxy', worker='relay')
started = []


def run(*cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def unit(role):
    return name+'-'+role+'.service'


def ctl(verb, *roles):
    run('sudo','-n','systemctl',verb, *map(unit, roles))


def prop(role, key):
    return subprocess.check_output(['systemctl','show',unit(role),'-p',key,'--value'],text=True).strip()


def wait_for(fn):
    for _ in range(70):
        if fn():
            return
        time.sleep(.1)
    raise RuntimeError('condition did not become true')


def prepare(tmp):
    code = tmp/'code'
    code.mkdir()
    nginx = Path(os.environ.get('CLYDE_TEST_NGINX','/usr/sbin/nginx'))
    shutil.copyfile(nginx,code/'nginx')
    (code/'nginx').chmod(0o755)
    if not real:
        (code/'short-deadline').touch()
    private = tmp/'private'
    private.mkdir(mode=0o700)
    for filename in ('conversation.py','transport.py','isolated_service.py','ssh_fixture.py'):
        shutil.copyfile(APP/filename, code/filename)
    if not real:
        shutil.copyfile(APP/'dialogue.py',code/'dialogue.py')
        shutil.copyfile(BASE/'tests/clyde-dialogue-shell.py',code/'shell')
        (code/'shell').chmod(0o755)
    shutil.copyfile(BASE/'tests/clyde-proxy.py',code/'probe.py')
    identities(tmp)
    credentials(private, roles)
    render(tmp)


def identities(tmp):
    # A private passwd mount gives non-root sshd and ssh a login name only in this namespace.
    privsep = pwd.getpwnam('sshd')
    lines = ['root:x:0:0:root:/root:/bin/false',
             f'sshd:x:{privsep.pw_uid}:{privsep.pw_gid}::/run/sshd:/bin/false']
    for role in roles+['proxy']:
        account = name+'-'+role
        for lookup in (pwd.getpwnam,grp.getgrnam):
            try:
                lookup(account)
            except KeyError:
                continue
            raise RuntimeError('test identity collision')
        # Keep transient NSS identities stable through restarts, including the proxy.
        holder = unit(role+'-uid')
        props = ['DynamicUser=yes', 'User='+account, 'PrivateNetwork=yes', 'RuntimeMaxSec=240']
        (tmp/holder).write_text('[Service]\n'+'\n'.join(props)+'\nExecStart=/usr/bin/sleep 235\n')
        run('sudo','-n','systemd-run','--quiet','--collect','--unit='+holder,
            *[arg for p in props for arg in ('-p',p)],'/usr/bin/sleep','235')
        started.append(role+'-uid')
        wait_for(lambda: prop(role+'-uid','ActiveState') == 'active')
        uid = ids[role] = pwd.getpwnam(account).pw_uid
        assert 61184 <= uid <= 65519 and grp.getgrnam(account).gr_gid == uid
        shell = f'/run/{name}-code/shell' if role == 'dialogue' and not real else '/bin/sh'
        lines.append(f'{role}:x:{uid}:{uid}::/:'+shell)
    (tmp/'passwd').write_text('\n'.join(lines)+'\n')


def credentials(private, keys):
    for role in keys:
        run('/usr/bin/ssh-keygen','-q','-t','ed25519','-N','','-f',private/role)
    def public(role):
        return ' '.join((private/(role+'.pub')).read_text().split()[:2])
    for client, server in targets.items():
        (private/(client+'.pins')).write_text(f'[127.0.0.1]:{ports[server]} '+public(server)+'\n')
        options = 'restrict,from="127.0.0.1" '
        if server == 'dialogue' and not real:
            options = 'restrict,from="127.0.0.1",command="clyde-dialogue-v1" '
        (private/(server+'.allowed')).write_text(options+public(client)+'\n')


def render(tmp, **options):
    variables = dict(**options, real_models=real, ansible_python_interpreter='/usr/bin/python3',
                     name=name, workspace=str(tmp), ids=ids, ports=ports, targets=targets, peers=peers)
    runner = BASE/'.abbey/validation/contributor/venv/bin/ansible-playbook'
    cmd = [runner,'-i','localhost,','-c','local',BASE/'tests/clyde-fixture.yml','-e',json.dumps(variables)]
    (tmp/'ansible.cfg').write_text('[defaults]\n')
    env = dict(PATH='/usr/bin:/bin',HOME=str(tmp),ANSIBLE_CONFIG=str(tmp/'ansible.cfg'),
               ANSIBLE_ROLES_PATH=str(BASE/'ansible/roles'),ANSIBLE_NOCOLOR='1')
    for extra in (['--syntax-check'],[]):
        run(*cmd,*extra,env=env,cwd=tmp)
    run('systemd-analyze','verify',*sorted(tmp.glob('*.service')))


def start(tmp, role):
    props = []
    for line in (tmp/unit(role)).read_text().splitlines():
        if '=' not in line:
            continue
        if line.startswith('ExecStart='):
            cmd = line.split('=',1)[1].split()
        elif not line.startswith('Description='):
            props += ['-p',line]
    started.append(role)
    run('sudo','-n','systemd-run','--collect','--unit='+unit(role),*props,*cmd)
    path = Path('/run')/(name+'-'+role)
    if role in peers:
        wait_for(lambda: run_test(path/'request.sock','-S'))
        info = subprocess.check_output(['sudo','-n','stat','-c','%u:%g:%a',path,path/'request.sock'],text=True)
        pair = str(ids[role])+':'+str(ids[peers[role]])
        assert info.splitlines()==[pair+':750',pair+':660']
    else:
        wait_for(lambda: run_test(path/'pid','-f'))
    assert prop(role,'MemoryMax') == str((1536 if role=='worker' else 128)*1024**2)
    assert prop(role,'CPUQuotaPerSecUSec') == ('2s' if role=='worker' else '500ms')
    print(role, 'ready', flush=True)


def run_test(path, flag):
    return subprocess.run(['sudo','-n','test',flag,path]).returncode == 0


def client_command(check,caller):
    uid = str(ids[caller])
    if check.startswith('deny'):
        group = str(ids['proxy']) if check == 'deny-peer' else uid
        identity = ['--uid='+uid, '--gid='+group]
    else:
        # A separate client in the same private network, without proxy socket access.
        identity = ['-p','DynamicUser=yes','-p','JoinsNamespaceOf='+unit('relay'),
                    '-p','After='+unit('relay')]
    cmd = ['sudo','-n','systemd-run','--quiet','--collect','--wait','--pipe',*identity,
           '-p','PrivateNetwork=yes','-p','NoNewPrivileges=yes','-p','RuntimeMaxSec=140' if check=='real' else 'RuntimeMaxSec=15',
           '-p',f'BindReadOnlyPaths={tmp}/code:/run/{name}-code',
           '/usr/bin/python3','-IB',f'/run/{name}-code/'+('client.py' if check=='real' else 'probe.py'),name,check]
    return cmd


def client():
    return subprocess.Popen(client_command('real','proxy'),stdin=-1,stdout=-1,text=True)


def probe(check='send', token='', caller='proxy'):
    cmd = client_command(check, caller)
    if check == 'hold':
        process = subprocess.Popen(cmd,stdin=-1,stdout=-1,text=True)
        process.stdin.write(token+'\n')
        process.stdin.flush()
        return process
    return subprocess.check_output(cmd,input=token+'\n',text=True).strip()


def turn():
    nonce = probe()
    assert len(nonce)==32, nonce
    status = probe(token=nonce)
    assert status == 'verified', status
    return nonce


def lifecycle(tmp):
    """Exercise real credential snapshots and key retirement in the private network."""
    private = tmp/'private'
    first = private/'first'
    second = private/'second'
    for generation in (first, second):
        generation.mkdir(mode=0o700)
        shutil.copyfile(private/'worker.pins',generation/'pins')
    (private/'worker').rename(first/'key')
    (private/'worker.pub').rename(first/'key.pub')
    run('/usr/bin/ssh-keygen','-q','-t','ed25519','-N','','-f',second/'key')
    # Keep the LoadCredential source beneath the same root-owned service manager.
    service = tmp/unit('worker')
    conf = service.read_text()
    for item, suffix in [('key',''),('pins','.pins')]:
        conf = conf.replace(f'LoadCredential={item}:{private}/worker{suffix}',
                            f'LoadCredential={item}:{private}/active/{item}')
    service.write_text(conf)
    active = private/'active'
    socket_path = Path('/run')/(name+'-worker')/'request.sock'

    def allow(*generations):
        grants = []
        for generation in generations:
            public = ' '.join((generation/'key.pub').read_text().split()[:2])
            grants.append('restrict,from="127.0.0.1",command="clyde-dialogue-v1" '+public+'\n')
        (private/'dialogue.allowed').write_text(''.join(grants))
        ctl('restart','dialogue')
        wait_for(lambda: run_test('/run/'+name+'-dialogue/pid','-f'))

    def select(generation):
        link = private/'next'
        link.symlink_to(generation)
        link.replace(active)
        if 'worker' in started:
            ctl('restart','worker')
            wait_for(lambda: run_test(socket_path,'-S'))
        else:
            start(tmp,'worker')
        assert int(prop('worker','MainPID')) > 0
        probe('deny-key-worker',caller='relay')

    last = 0
    def check(ok):
        # Exercise normal challenge refill without restarting the broker.
        nonlocal last
        time.sleep(max(0, last + 10.3 - time.monotonic()))
        last = time.monotonic()
        assert probe(token=probe()) == ('verified' if ok else '503')

    for role in ('relay','dialogue','broker','proxy'):
        start(tmp,role)
    began = time.monotonic()
    assert not active.exists() and not run_test(socket_path,'-S')
    check(False)
    select(first)
    check(True)
    ctl('restart','worker')
    wait_for(lambda: run_test(socket_path,'-S'))
    check(True)
    print('Inactive, activation, cross-UID denial and restart passed',flush=True)
    allow(first,second)
    check(True)
    select(second)
    check(True)
    # The worker and adapter both retain their systemd start limits.
    time.sleep(max(0, began + 63 - time.monotonic()))
    allow(second)
    select(first)
    check(False)
    select(second)
    check(True)
    print('Overlap, replacement and retired key denial passed',flush=True)
    allow()
    check(False)
    allow(second)
    check(True)
    ctl('stop','worker')
    started.remove('worker')
    wait_for(lambda: prop('worker','LoadState')=='not-found')
    active.unlink()
    assert not run_test(socket_path.parent,'-d')
    check(False)
    assert probe('dashboard') == '200'
    select(second)
    check(True)
    print('Revocation, withdrawal, dashboard continuity and recovery passed',flush=True)


def exercise(tmp):
    for role in roles+['proxy']:
        start(tmp, role)
    assert probe('dashboard')=='200'
    assert probe('wrong-origin')=='403'
    probe('deny',caller='dialogue')
    probe('deny-worker')
    probe('deny-peer',caller='dialogue')
    assert probe('large')=='413'
    nonce = turn()
    assert probe(token=nonce)=='403'
    print('Unix access, size, two hops and replay passed', flush=True)
    # Never allow a different UID to read the local key, even in the peer group.
    for role, caller in peers.items():
        path = '/run/'+name+'-'+role+'/private/key'
        assert subprocess.check_output(['sudo','-n','stat','-c','%u:%a',path],text=True).strip() == str(ids[role])+':400'
        probe('deny-key-'+role,caller=caller)
    print('Cross-UID key denial passed',flush=True)

    def ready(role):
        wait_for(lambda: run_test('/run/'+name+'-'+role+'/request.sock','-S'))

    def quiet():
        wait_for(lambda: all(prop(r,'TasksCurrent') == '1' for r in roles))

    def restart():
        ctl('restart','broker')
        ready('broker')

    def interrupt(action):
        nonce = probe()
        assert len(nonce)==32, nonce
        flag = tmp/'code'/('stall' if action=='worker' else 'stall-dialogue')
        flag.touch()
        began = time.monotonic()
        try:
            with probe('hold',nonce) as client:
                hop = 'relay' if action=='worker' else 'dialogue'
                wait_for(lambda: int(prop(hop,'TasksCurrent')) > 1)
                time.sleep(.35)
                if action=='cancel':
                    assert probe()=='409'
                elif action=='broker':
                    restart()
                elif action=='worker':
                    # Only this session's disposable worker. Exercise Restart=on-failure.
                    run('sudo','-n','systemctl','kill','--signal=SIGKILL','--kill-who=main',unit('worker'))
                answer = client.communicate('cancel\n' if action=='cancel' else 'read\n',timeout=10)[0].strip()
                assert client.returncode==0 and answer in {
                    'cancel':('',), 'broker':('502',), 'worker':('503',), 'deadline':('504',)
                }[action], (action,answer)
        finally:
            flag.unlink()
        if action=='worker':
            wait_for(lambda: prop('worker','NRestarts') == '1')
            ready('worker')
        quiet()
        elapsed = time.monotonic()-began
        if action in ('cancel','broker'):
            assert elapsed < 4, 'cleanup must precede five-second test deadline'
        print(action,'passed, all children released in',round(elapsed,2),'seconds',flush=True)
        return nonce

    quiet()
    restart()
    interrupt('cancel')
    time.sleep(10)  # Preserve the broker rate limits.
    interrupt('worker')
    time.sleep(10)
    turn()
    restart()
    old = interrupt('broker')
    assert probe(token=old)=='403'
    interrupt('deadline')
    time.sleep(10)
    ctl('stop','dialogue')
    started.remove('dialogue')
    wait_for(lambda: prop('dialogue','LoadState')=='not-found')
    assert probe(token=probe())=='503'
    assert probe('dashboard')=='200'
    start(tmp,'dialogue')
    time.sleep(10)
    turn()
    quiet()
    for role in roles+['proxy']:
        journal = subprocess.check_output(['journalctl','--no-pager','-o','cat','-u',unit(role)])
        assert all(value not in journal for value in
                   (b'Synthetic question',b'Synthetic reply',b'X-Clyde-Nonce',b'PRIVATE KEY',b'AAAA'*12))
    print('Dialogue outage and final fresh recovery passed',flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    assert os.getuid()!=0 and socket.gethostname().split('.')[0]=='ubuntu-dev01'
    offline = sys.argv[1:] == ['--offline-model-faults']
    real = offline or sys.argv[1:] == ['--fictional-real-models']
    rotate = sys.argv[1:] == ['--worker-lifecycle']
    if sys.argv[1:2] == ['--prepare-calendar']:
        import argparse
        import clyde_calendar
        parser = argparse.ArgumentParser(prog='clyde-sandbox.py --prepare-calendar', allow_abbrev=False)
        parser.add_argument('worker_verify', type=Path)
        parser.add_argument('relay_host_pub', type=Path)
        parser.add_argument('--source', choices=clyde_calendar.MODES, default='synthetic')
        args = parser.parse_args(sys.argv[2:])
        with tempfile.TemporaryDirectory(prefix='clyde-', dir='/tmp') as directory:
            out = clyde_calendar.prepare_kiosk(sys.modules[__name__], Path(directory),
                                               args.worker_verify, args.relay_host_pub, source=args.source)
            dest = BASE/'.abbey'/name
            shutil.copytree(out, dest)
            print('Prepared', args.source, 'review package', dest)
        sys.exit(0)
    if sys.argv[1:] == ['--check-calendar-sources']:
        import calendar_sources
        calendar_sources.check(sys.modules[__name__])
        sys.exit(0)
    calendar = sys.argv[1:] == ['--calendar']
    assert real or rotate or calendar or not sys.argv[1:]
    if calendar:
        roles.remove('dialogue')
        del targets['worker']
    parent = f'/run/user/{os.getuid()}' if calendar else '/tmp'
    if calendar:
        assert subprocess.check_output(['stat', '-f', '-c', '%T', parent]).strip() == b'tmpfs'
    with tempfile.TemporaryDirectory(prefix='clyde-',dir=parent) as directory:
        tmp = Path(directory)
        try:
            if calendar:
                import clyde_calendar
                clyde_calendar.exercise(sys.modules[__name__], tmp)
            else:
                prepare(tmp)
            if real:
                import clyde_models
                trial = clyde_models.offline_faults if offline else clyde_models.exercise
                trial(sys.modules[__name__],tmp)
            elif rotate:
                lifecycle(tmp)
            elif not calendar:
                exercise(tmp)
        finally:
            if started:
                live = [r for r in reversed(started) if prop(r,'LoadState') != 'not-found']
                if live:
                    ctl('stop',*live)
            for suffix in ('code', 'web'):
                mount = Path('/run')/(name+'-'+suffix)
                if mount.is_dir():
                    run('sudo','-n','rmdir',mount)
            assert not list(Path('/run').glob(name+'-*'))
