"""Disposable calendar rehearsal on Ubuntu Dev. No remote execution."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile

REV = '387aab60cc4871035b31cbbf66c0388e2ba94dd9'
MODES = {'synthetic': 'calendar-rehearsal', 'live': 'calendar-live-rehearsal'}
BROKER = ('conversation', 'transport', 'isolated_service', 'calendar_transport')


def export_services(lab, tmp, worker=False):
    checkout = lab.APP.parent
    code = tmp/'code'
    code.mkdir()
    for module in BROKER + (('model_turn',) if worker else ()):
        data = subprocess.check_output(['git', '-C', checkout, 'show', f'{REV}:voice/{module}.py'])
        (code/(module+'.py')).write_bytes(data)
    shutil.copyfile(lab.BASE/'tests/calendar_service.py', code/'calendar_service.py')


def export(lab, tmp, worker=False):
    export_services(lab, tmp, worker)
    checkout = lab.APP.parent
    archive = subprocess.check_output(['git', '-C', checkout, 'archive', REV, 'app'])
    lab.run('tar', '-x', '-C', tmp, input=archive)
    shutil.copytree(checkout/'app/node_modules', tmp/'app/node_modules', symlinks=True)


def build(lab, app, verify, *, kiosk, source):
    node = shutil.which('node')
    assert node and len(verify) == 32
    if source == 'live' and not kiosk:
        raise ValueError('live requires a kiosk build')
    env = dict(HOME=str(app), PATH=str(Path(node).parent)+':/usr/bin:/bin')
    lab.run('node_modules/.bin/vite', 'build', '--mode', MODES[source],
            '--base', '/clyde-calendar/' if kiosk else '/', cwd=app,
            env=dict(env, VITE_CALENDAR_PUBLIC_KEY=verify.hex()), stdout=subprocess.DEVNULL)
    bundle = b''.join(p.read_bytes() for p in (app/'dist/assets').glob('*.js'))
    assert verify.hex().encode() in bundle and b'PRIVATE KEY' not in bundle
    assert (b'/fixtures/calendar.json' in bundle) == (source == 'synthetic')
    assert (b'/api/calendar' in bundle) == (source == 'live')
    assert (b'Live calendar ' in bundle) == (source == 'live')
    assert (b'Synthetic calendar ' in bundle) == (source == 'synthetic')


def prepare_kiosk(lab, tmp, verify_file, relay_file, *, source):
    """Local review package. Only public trust inputs leave the workspace."""
    verify = verify_file.read_bytes()
    if source not in MODES or len(verify) != 32:
        raise ValueError('expected a known source and 32 public verification bytes')
    relay = ' '.join(relay_file.read_text().split()[:2])
    export(lab, tmp)
    lab.render(tmp, calendar_test=True, calendar_side='kiosk', calendar_peer_key=relay,
               calendar_portal=True, calendar_source=source)
    build(lab, tmp/'app', verify, kiosk=True, source=source)
    unit = lab.unit('broker')
    service = (tmp/unit).read_text()
    assert 'Group=www-data\n' in service and ' broker www-data ' in service
    assert next(line for line in service.splitlines() if line.startswith('ExecStart=')).endswith(' '+source)
    assert str(tmp) not in service and 'IPAddressDeny=any' in service
    out = tmp/'package'
    out.mkdir(mode=0o700)
    shutil.copytree(tmp/'code', out/'code')
    shutil.copytree(tmp/'private', out/'private')
    assert {p.name for p in (out/'private').iterdir()} == {'broker.pins'}
    (out/'private/verify').write_bytes(verify)
    shutil.copyfile(tmp/unit, out/unit)
    web = out/'web'
    (web/'assets').mkdir(parents=True)
    dist = tmp/'app/dist'
    shutil.copyfile(dist/'index.html', web/'index.html')
    for asset in (dist/'assets').iterdir():
        assert re.fullmatch(r'[A-Za-z0-9_-]+[.](css|js)', asset.name)
        shutil.copyfile(asset, web/'assets'/asset.name)
    assert '/clyde-calendar/assets/' in (web/'index.html').read_text()

    def hashes(root):
        return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(root.rglob('*')) if p.is_file()}

    manifest = dict(calendar_instance=lab.name, calendar_files=hashes(web),
                    glass_onion_revision=REV, source=source, checksums=hashes(out))
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    for path in out.rglob('*'):
        if (out/'private' in path.parents or path == out/'private'):
            path.chmod(0o700 if path.is_dir() else 0o600)
        else:
            path.chmod(0o755 if path.is_dir() else 0o644)
    return out


def prepare_proxy(lab, code, nginx):
    """Keep the production listener inside the transient private network."""
    shutil.copyfile(nginx, code/'nginx')
    (code/'nginx').chmod(0o755)
    base = '/run/'+lab.name
    conf = (lab.BASE/'ansible/roles/portal/files/nginx.conf').read_text()
    conf = conf.replace('/run/glass-onion', base+'-proxy').replace('nginx.pid', 'pid')
    conf = conf.replace('/srv/glass-onion/current', base+'-code/ordinary')
    conf = conf.replace('/opt/glass-onion/', base+'-code/')
    conf = conf.replace('include /etc/nginx/mime.types;', 'types { text/html html; text/css css; application/javascript js; }')
    conf = conf.replace('/run/glass-calendar.sock', base+'-absent.sock')
    (code/'nginx.conf').write_text('daemon off;\n'+conf)
    (code/'ordinary').mkdir()
    (code/'ordinary/index.html').write_text('ordinary')
    shutil.copyfile(code/'voice.routes', code/'clyde.enabled')


def exercise(lab, tmp):
    assert subprocess.check_output(['timedatectl', 'show', '-p', 'NTPSynchronized',
                                    '--value']).strip() == b'yes'
    checkout = lab.APP.parent
    code = tmp/'code'
    export(lab, tmp, worker=True)
    app = tmp/'app'
    shutil.copyfile(lab.BASE/'tests/calendar-browser.mjs', app/'probe.mjs')
    private = tmp/'private'
    private.mkdir(mode=0o700)
    lab.identities(tmp)
    lab.credentials(private, ['broker', 'relay', 'unknown'])
    # Verify both split layouts in a different workspace. Never start these files.
    with tempfile.TemporaryDirectory(prefix='clyde-', dir='/tmp') as preview:
        stage = Path(preview)
        (stage/'code').mkdir()
        for holder in tmp.glob('*-uid.service'):
            shutil.copyfile(holder, stage/holder.name)
        for side, key in [('worker', 'broker'), ('kiosk', 'relay')]:
            public = ' '.join((private/(key+'.pub')).read_text().split()[:2])
            lab.render(stage, calendar_test=True, calendar_side=side, calendar_peer_key=public)
        assert (stage/'private/relay.allowed').read_text().startswith('restrict,from="')
        assert (stage/'private/broker.pins').read_text().startswith('[')
        assert 'PrivateNetwork=yes' in (stage/lab.unit('worker')).read_text()
        assert 'PrivateNetwork=yes' in (stage/lab.unit('proxy')).read_text()
        for role in ('relay', 'broker'):
            unit = (stage/lab.unit(role)).read_text()
            assert 'IPAddressDeny=any' in unit and 'JoinsNamespaceOf' not in unit
    nginx = os.environ.get('CLYDE_TEST_NGINX')
    lab.render(tmp, calendar_test=True, calendar_nginx=bool(nginx))
    if nginx:
        prepare_proxy(lab, code, nginx)
    for role in lab.roles+['proxy']:
        assert 'PrivateNetwork=yes' in (tmp/lab.unit(role)).read_text()
    lab.start(tmp, 'relay')
    lab.start(tmp, 'worker')
    root = Path('/run')/(lab.name+'-worker')
    verify = subprocess.check_output(['sudo', '-n', 'cat', root/'verify'])
    assert len(verify) == 32
    (private/'verify').write_bytes(verify)
    assert subprocess.check_output(['sudo', '-n', 'stat', '-c', '%u:%a', root/'verify']
                                    ).decode().strip() == f"{lab.ids['worker']}:600"
    assert not lab.run_test(root/'key', '-e')
    assert lab.prop('worker', 'Restart') == 'no'

    browsers = checkout/'app/.playwright'
    node = shutil.which('node')
    assert browsers.is_dir()
    build(lab, app, verify, kiosk=bool(nginx), source='synthetic')

    lab.start(tmp, 'proxy')
    marker = secrets.token_hex(8)
    (app/'marker').write_text(marker)

    def stop(role):
        lab.ctl('stop', role)
        lab.started.remove(role)
        lab.wait_for(lambda: lab.prop(role, 'LoadState') == 'not-found')

    def probe(mode):
        props = ['DynamicUser=yes', 'PrivateNetwork=yes', 'JoinsNamespaceOf='+lab.unit('proxy'),
                 'After='+lab.unit('proxy'), 'PrivateTmp=yes', 'ProtectHome=yes',
                 'PrivateDevices=yes', 'NoNewPrivileges=yes', 'RuntimeMaxSec=35',
                 'InaccessiblePaths=-/run/glass-calendar -/run/glass-calendar.sock -/etc/glass-calendar',
                 'LimitCORE=0', 'MemoryMax=1G', 'WorkingDirectory=/tmp/app',
                 f'BindReadOnlyPaths={app}:/tmp/app {node}:/tmp/node {browsers}:/tmp/browsers',
                 'Environment=HOME=/tmp PLAYWRIGHT_BROWSERS_PATH=/tmp/browsers '
                 'LD_LIBRARY_PATH=/tmp/browsers/libs/usr/lib/x86_64-linux-gnu']
        lab.run('sudo', '-n', 'systemd-run', '--wait', '--pipe', '--collect', '--quiet',
                '--unit='+lab.unit('browser'), *[arg for prop in props for arg in ('-p', prop)],
                '/usr/bin/env', '/tmp/node', 'probe.mjs', mode, 'nginx' if nginx else 'proxy')
        print(mode, 'passed', flush=True)

    def switch(profile):
        shutil.copyfile(code/(profile+'.routes'), code/'next')
        (code/'next').replace(code/'clyde.enabled')
        lab.run('sudo', '-n', 'systemctl', 'kill', '--kill-whom=main', '--signal=HUP', lab.unit('proxy'))
        probe(profile+'-route')

    if nginx:
        probe('voice-route')
        switch('calendar')

    for fault, file in [('wrong-pin', 'broker.pins'), ('wrong-client', 'broker')]:
        path = private/file
        original = path.read_bytes()
        if file == 'broker':
            shutil.copyfile(private/'unknown', path)
        else:
            pin = ' '.join((private/'unknown.pub').read_text().split()[:2])
            path.write_text(f'[127.0.0.1]:{lab.ports["relay"]} {pin}\n')
        lab.start(tmp, 'broker')
        probe(fault)
        stop('broker')
        path.write_bytes(original)

    lab.start(tmp, 'broker')
    probe('browser')
    stop('broker')
    lab.start(tmp, 'broker')
    probe('firefox' if nginx else 'recovered')
    stop('broker')
    lab.start(tmp, 'broker')
    lab.run('sudo', '-n', 'systemctl', 'freeze', lab.unit('worker'))
    try:
        probe('timeout')
    finally:
        lab.run('sudo', '-n', 'systemctl', 'thaw', lab.unit('worker'))
    stop('worker')
    probe('unavailable')
    stop('broker')
    if nginx:
        switch('voice')
    for role in lab.roles+['proxy', 'browser']:
        journal = subprocess.check_output(['sudo', '-n', 'journalctl', '--no-pager',
                                           '-o', 'cat', '-u', lab.unit(role)])
        assert not re.search(rb'PRIVATE KEY|X-Clyde-Nonce|calendar tomorrow|all day|'
                             + marker.encode(), journal, re.I)
    print('Unit journal checks passed', flush=True)
