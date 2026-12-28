"""Opt-in real models for the existing Ubuntu Dev transient sandbox."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path.home()/'.local/share/glass-onion'


def provision(tmp, app):
    # Only approved offline packages and weights. No home binds or permission changes.
    code = tmp/'code'
    for name in ('model_turn.py','piper_audio.py'):
        shutil.copyfile(app/name,code/name)
    shutil.copyfile(Path(__file__).with_name('clyde-client.py'),code/'client.py')
    (code/'real').touch()
    for item in ('assets','entry'):
        (code/item).mkdir()
        (tmp/item).mkdir()
    assets = tmp/'assets'
    for name in ('voice','talk'):
        packages = ROOT/name/'env/lib/python3.12/site-packages'
        assert not any(p.is_symlink() for p in packages.rglob('*'))
        shutil.copytree(packages,assets/name,copy_function=shutil.copyfile,
                        ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    model = ROOT/'talk/model/models--Systran--faster-whisper-base.en'
    snapshot = model/'snapshots/3d3d5dee26484f91867d81cb899cfcf72b96be6c'
    (assets/'base.en').mkdir()
    for name in ('model.bin','vocabulary.txt','config.json','tokenizer.json'):
        src = (snapshot/name).resolve(strict=True)
        assert src.is_relative_to(model/'blobs') or src.is_relative_to(model.parent/'blobs')
        if name == 'model.bin':
            with src.open('rb') as f:
                assert hashlib.file_digest(f,'sha256').hexdigest() == '2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef'
        shutil.copyfile(src,assets/'base.en'/name)
    for name in ('alan.onnx','alan.onnx.json'):
        shutil.copyfile(ROOT/'voice/models'/name,assets/name)
    # The enclosing TemporaryDirectory is 0700. The worker alone gets a read-only mount.
    for f in assets.rglob('*'):
        f.chmod(0o755 if f.is_dir() else 0o644)


def usage(h):
    readings = {}
    for role in h.roles:
        group = Path('/sys/fs/cgroup')/h.prop(role,'ControlGroup').lstrip('/')
        assert group.name==h.unit(role)
        cpu = dict(line.split() for line in (group/'cpu.stat').read_text().splitlines())
        readings[role] = [int(cpu['usage_usec'])//1000,
                          round(int((group/'memory.peak').read_text())/1048576,1),
                          int((group/'pids.peak').read_text())]
    return readings


def measure(h, inputs):
    before = usage(h)
    with h.client() as process:
        process.stdin.write(json.dumps(inputs)+'\n')
        for i in range(len(inputs)):
            process.stdin.write('read\n')
            process.stdin.flush()
            status = process.stdout.readline().strip()
            assert status.startswith('verified '+str(i+1)+' '), (status,timing(h))
            print(status, timing(h),flush=True)
            after = usage(h)
            for role,(cpu,mem,tasks) in after.items():
                print(role,'cpu_ms',cpu-before[role][0],'peak_MiB',mem,'peak_tasks',tasks,flush=True)
            before = after
        assert process.wait(timeout=5)==0


def timing(h):
    path = '/run/'+h.name+'-worker/timing'
    raw = subprocess.run(['sudo','-n','cat',path],stdout=-1,stderr=-3).stdout
    return json.loads(raw) if raw else {}


def cancel(h, tmp, sample, stage):
    import socket
    import contextlib
    from select import select
    with contextlib.ExitStack() as stack:
        if stage == 'dialogue':
            # Read connection presence only. Never query the model to provoke activity.
            observer = stack.enter_context(subprocess.Popen(
                ['ssh','-T','-oBatchMode=yes','-oStrictHostKeyChecking=yes','-oForwardAgent=no',
                 '-oClearAllForwardings=yes','-oConnectTimeout=4','ai-worker01',
                 """for i in $(seq 1 300); do
                    if ss -ntH state established '( sport = :11434 )' | grep -q .; then
                      echo active; exit 0
                    fi
                    sleep .035
                 done; exit 1"""], stdin=-3,stdout=-1,stderr=-3))
        else:
            events = stack.enter_context(socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM))
            path = tmp/'assets/progress.sock'
            events.bind(str(path))
            stack.callback(path.unlink,missing_ok=True)
            path.chmod(0o666)
            events.settimeout(18)
        proc = stack.enter_context(h.client())
        proc.stdin.write(json.dumps([sample])+'\n')
        proc.stdin.flush()
        try:
            if stage == 'dialogue':
                assert select([observer.stdout],[],[],17)[0] and observer.stdout.readline()==b'active\n'
                assert timing(h)['stage']=='dialogue'
            else:
                while events.recv(32)!=stage.encode():
                    pass
                time.sleep(.02)
            start = time.monotonic()
        finally:
            output = proc.communicate('cancel\n',timeout=5)[0]
        assert proc.returncode==0 and output.strip()=='disconnect'
        h.wait_for(lambda: all(h.prop(r,'TasksCurrent')=='1' for r in h.roles))
        elapsed = time.monotonic()-start
        assert elapsed < 4 and timing(h)['stage']==stage
        if stage != 'dialogue':
            assert not select([events],[],[],.1)[0], 'model completed before cancellation'
        print(stage,'client disconnected, local children released ms',round(elapsed*1000),flush=True)


def offline_faults(h,tmp):
    """Run real recognition under failure, without starting the operator handoff."""
    import socket
    provision(tmp,h.APP)
    samples = json.loads(subprocess.check_output([ROOT/'voice/env/bin/python','-IB',h.APP/'trial_audio.py'],
                                               stderr=-3,timeout=20))
    for role in h.roles+['proxy']:
        h.start(tmp,role)
    for action,expected in [('broker','502'),('worker','503'),('offline','503'),('timeout','504')]:
        if action=='timeout':
            (tmp/'code'/'model-deadline').touch()
            h.ctl('restart','broker')
            h.wait_for(lambda: h.run_test('/run/'+h.name+'-broker/request.sock','-S'))
        path = tmp/'assets/progress.sock'
        with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as events, h.client() as proc:
            events.bind(str(path))
            events.settimeout(12)
            path.chmod(0o666)
            proc.stdin.write(json.dumps(samples[:1])+'\nread\n')
            proc.stdin.flush()
            if action in ('broker','worker'):
                assert events.recv(32)==b'recognize'
                if action=='broker':
                    h.ctl('restart','broker')
                else:
                    h.run('sudo','-n','systemctl','kill','--signal=SIGKILL','--kill-who=main',h.unit('worker'))
            status = proc.stdout.readline().strip()
            assert status=='error '+expected,(action,status)
            assert proc.wait(timeout=5)==0
            if action=='worker':
                h.wait_for(lambda: h.prop('worker','NRestarts')=='1')
                h.wait_for(lambda: h.run_test('/run/'+h.name+'-worker/request.sock','-S'))
            if action=='offline':
                assert timing(h)['stage']=='dialogue'
            if action=='timeout':
                assert timing(h)['stage']=='recognize'
            h.wait_for(lambda: all(h.prop(role,'TasksCurrent')=='1' for role in h.roles))
            assert h.probe('dashboard')=='200'
            print('offline fault passed',action,status,flush=True)
        path.unlink()


def exercise(h,tmp):
    provision(tmp,h.APP)
    samples = json.loads(subprocess.check_output([ROOT/'voice/env/bin/python','-IB',h.APP/'trial_audio.py'],
                                               stderr=-3,timeout=20))
    with subprocess.Popen(['/usr/bin/python3','-IB',h.APP/'trial_gate.py','--fictional-only',
                           tmp/'entry',str(h.ids['dialogue'])],stdin=-1) as gate:
        try:
            h.wait_for(lambda: (tmp/'entry/chat.sock').is_socket())
            for role in h.roles+['proxy']:
                h.start(tmp, role)
            h.probe('deny',caller='dialogue')
            h.probe('deny-worker')
            h.probe('deny-peer',caller='dialogue')
            assert h.probe('dashboard')=='200'
            measure(h,samples)
            for stage in ('recognize','dialogue','synthesize'):
                time.sleep(10)  # Respect the unchanged challenge and turn rate limits.
                cancel(h,tmp,samples[0],stage)
            time.sleep(10)
            measure(h,samples[:1])
            assert h.probe('dashboard')=='200'
        finally:
            gate.stdin.close()
            gate.wait(timeout=25)
