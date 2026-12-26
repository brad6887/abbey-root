"""Ubuntu Dev only. sudo -n python3 -IB tests/commute-stage.py

Run copied operator and runtime with redirected roots, a non-login fixture
identity and a mock transport in a network-isolated transient unit.
"""
from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import pty
import secrets
import select
import shutil
import sqlite3
import subprocess
import tempfile
import time
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
FILES = ROOT/'ansible/roles/portal_commute/files'
APP = ROOT.parent/'glass-onion/commute'


def console(command, prompts, scenario, ledger):
    master, slave = pty.openpty()
    process = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave)
    os.close(slave)
    transcript = b''
    deadline = time.monotonic()+25
    try:
        while time.monotonic()<deadline:
            if not select.select([master],[],[],.25)[0]:
                if process.poll() is not None:
                    break
                continue
            try:
                part = os.read(master,8192)
            except OSError:
                break
            if not part:
                break
            transcript += part
            if prompts and transcript.endswith(b'Confirm '+prompts[0]+b': '):
                prompt=prompts.pop(0)
                if prompt==b'RESOLVE':
                    with sqlite3.connect(ledger) as db:
                        assert db.execute('SELECT count(*) FROM sessions').fetchone()==(1,)
                abort = ((scenario=='interrupt' and prompt==b'RESOLVE') or
                         (scenario=='cancel-route' and prompt.startswith(b'ROUTE-')))
                answer=b'CANCEL' if abort else prompt
                os.write(master,answer+b'\n')
        return process.wait(timeout=2), transcript
    finally:
        os.close(master)
        if process.poll() is None:
            process.kill()
            process.wait()


def exercise(root, ident, scenario):
    name = 'abbey-stage-'+root.name
    base, config, state = [root/k for k in ('bin','config','state')]
    private = config/'private'
    current = config/'current'
    for directory in (base,config,current,private,state):
        directory.mkdir()
    private.chmod(0o700)
    shutil.chown(state,user='nobody',group='nogroup')
    state.chmod(0o700)
    for directory in (config,current):
        shutil.chown(directory,group='nogroup')
        directory.chmod(0o750)
    (base/'.managed').write_text('Abbey commute v1')
    (private/'ledger-created').touch(mode=0o600)
    key=private/'here-api-key'
    key.write_text('fictional-placeholder' if scenario!='bad-key' else '!'*24)
    key.chmod(0o600)
    def redirect(s):
        return (s.replace('/opt/glass-commute',str(base)).replace('/etc/glass-commute',str(config))
                .replace('/var/lib/glass-commute',str(state))
                .replace('glass-commute-commission',name)
                .replace('glass-commute.service',name+'-idle.service'))
    op=redirect((FILES/'operator.py').read_text()).replace("USER = 'glass-commute'","USER = 'nobody'")
    op=op.replace("'--gid='+USER", "'--gid=nogroup', '-p', 'PrivateNetwork=yes', '-p', 'IPAddressDeny=any'")
    op=op.replace("group=USER","group='nogroup'")
    op=op.replace("TemporaryDirectory(dir='/run')",f"TemporaryDirectory(dir='{private}')")
    assert 'PrivateNetwork=yes' in op
    (base/'operator.py').write_text(op)
    release=hashlib.sha256(name.encode()).hexdigest()
    code=base/release
    code.mkdir()
    (base/'current').symlink_to(code)
    # Release validation is separately covered by test-commute.py. These
    # path-adjusted fixture sources cannot pass production release pinning.
    (base/'release.py').write_text("import sys; assert sys.argv[1:]==['inspect']")
    for f in ('acquisition','budget','here','locations','policy','service','here_preview'):
        s=redirect((APP/(f+'.py')).read_text()).replace("pw_name == 'glass-commute'","pw_name == 'nobody'")
        (code/(f+'.py')).write_text(s)
    shutil.copyfile(FILES/'commissioning.py',code/'commissioning.py')
    shutil.copyfile(APP/'addresses.example.json',code/'addresses.example.json')
    runtime=redirect((FILES/'runtime.py').read_text())
    fake="""
import here_preview
if sys.argv[1]=='stage': assert set(os.listdir('/sys/class/net')) == {'lo'}
def simulated(product, params):
    if product=='time_aware':
        return here_preview.simulate(params)
    text=dict(params).get('q','')
    if '&' in text:
        streets=text.split(',')[0].split(' & ')
        item=dict(resultType='intersection', scoring=dict(queryScore=1),
                  position=dict(lat=0,lng=20 if 'OAK' in text else 21),
                  address=dict(countryCode='USA',city='Sampleville',stateCode='ZZ',streets=streets))
        return 200,here_preview.headers(),json.dumps(dict(items=[item])).encode()
    if product=='search' and text!='Example Cafe':
        item=dict(resultType='place',title=text,access=[dict(lat=0,lng=4 if text=='Studio' else 7)],
                  address=dict(countryCode='USA',city='Sampleville',stateCode='ZZ',postalCode='00000',
                               houseNumber='4' if text=='Studio' else '7',street='Fictional Street'))
        return 200,here_preview.headers(),json.dumps(dict(items=[item])).encode()
    return here_preview.geocode(product,params)
here.request=simulated
"""
    if scenario=='directory':
        fake+="if sys.argv[1]=='stage': os.environ['CREDENTIALS_DIRECTORY']='/invalid'\n"
    (code/'runtime.py').write_text(runtime.replace("if __name__ == '__main__':",fake+"\nif __name__ == '__main__':"))
    cfg=json.loads((APP/'profiles.example.json').read_text())
    data=json.loads((APP/'addresses.example.json').read_text())
    for loc in data['locations'].values():
        loc.update(source='independent',retention='authorized-private')
    for k in ('Oak','Elm'):
        data['locations'][k]=dict(source='independent',retention='authorized-private',atGradeConfirmed=True,
            address=dict(firstStreet=k+' Road',secondStreet='Pine Lane',city='Sampleville',state='ZZ'))
    data['locations']['Example North']['business']='Studio'
    data['locations']['Example South']['business']='Gallery'
    data['routes']['1']['via']=['Oak','Example Cafe','Elm']
    data['routes']['2']['via']=['Oak']
    for filename,value in [('profiles',cfg),('routing',data)]:
        path=current/(filename+'.json')
        path.write_text(json.dumps(value))
        shutil.chown(path,group='nogroup')
        path.chmod(0o640)
    run=['runuser','-u','nobody','--','/usr/bin/python3','-IB',str(code/'runtime.py')]
    for action in ['initialize-reconciled','reconcile']:
        subprocess.run(run+[action],check=True,capture_output=True)
    raw,canon=subprocess.check_output(run+['check']).decode().split()
    def consent(purpose):
        return dict(provider='HERE',configuration=canon,purpose=purpose,approved=[
            'household','dedicated-app-and-key','entitlement','metering','visible-credit-and-supplier-link',
            'http-expiry','address-resolution','product-limits','one-shot'])
    now=int(time.time())
    today=datetime.now(ZoneInfo('America/Chicago')).date()
    day=today+timedelta(days=1)
    while day.weekday() not in (0,1):
        day+=timedelta(days=1)
    grant=dict(configuration=raw,release=release,issued=now,expires=now+180,token=secrets.token_hex(16),
               profiles=[ident],geocodes=5 if ident==1 else 3,searches=2 if ident==1 else 1,
               resolution=consent('resolve'),routing=dict(date=day.isoformat(),attempts={str(ident):3},approval=consent('probe')))
    ledger=state/'account.sqlite'
    with sqlite3.connect(ledger) as db:
        original=dict(db.execute('SELECT product,monthly FROM products'))
        baseline=db.execute('SELECT monthly FROM counters').fetchone()[0]
        if scenario=='replay':
            db.execute('INSERT INTO sessions VALUES(?,?)',(grant['token'],now))
    if scenario=='expired':
        grant.update(issued=now-185, expires=now-5)
    if scenario=='counts':
        grant['geocodes']-=1
    if scenario=='binding':
        grant['configuration']='0'*64
    if scenario=='consent':
        grant['resolution']['purpose']='routine'
    if scenario=='permissions':
        key.chmod(0o644)
    if scenario=='corrupt':
        ledger.write_bytes(b'invalid synthetic database')
    stage=private/'stage.json'
    stage.write_text(json.dumps(grant))
    if scenario=='approval':
        stage.write_text('invalid')
    stage.chmod(0o600)
    prompts=[b'STAGE',b'RESOLVE',b'ROUTE-'+str(ident).encode()]
    try:
        rc,out=console(['/usr/bin/python3','-IB',str(base/'operator.py'),'stage'],prompts,scenario,ledger)
        assert not stage.exists()
        assert all(s.encode() not in out for s in (grant['token'],raw,canon,'fictional-placeholder','Sampleville'))
        assert b'Traceback' not in out and b'Fictional Street' not in out
        if scenario!='ok':
            category={'bad-key':'key-delivery','expired':'grant-lifetime','counts':'resolution-counts',
                      'binding':'grant-binding','consent':'resolution-consent','replay':'session-claim',
                      'interrupt':'resolution-confirmation','permissions':'key-source',
                      'directory':'credential-directory','approval':'approval-delivery',
                      'cancel-route':'routing-confirmation','corrupt':'ledger-access'}[scenario]
            assert rc!=0 and category.encode() in out,scenario
            if scenario!='corrupt':
                with sqlite3.connect(ledger) as db:
                    assert db.execute('SELECT monthly FROM counters').fetchone()[0]==baseline+(7 if scenario=='cancel-route' else 0)
                    assert db.execute('SELECT count(*) FROM sessions').fetchone()[0]==int(scenario in ('interrupt','cancel-route','replay'))
            print('PASS',category)
            return
        with sqlite3.connect(state/'account.sqlite') as db:
            claims=db.execute('SELECT count(*) FROM sessions').fetchone()[0]
            amounts=dict(db.execute('SELECT product,monthly FROM products'))
            increments={k:v-original.get(k,0) for k,v in amounts.items()}
            assert increments==dict(geocode=5 if ident==1 else 3,search=2 if ident==1 else 1,time_aware=2)
            used=db.execute('SELECT monthly FROM counters').fetchone()[0]
        print(ident,scenario,'rc',rc,'prompts',3-len(prompts),'claims',claims,'monthly',used)
        assert rc==0 and not prompts and claims==1 and used==baseline+(9 if ident==1 else 6)
        assert b'"route": "alternative"' in out if ident==1 else b'"route": "preferred"' in out
        assert b'"total": 1140' in out if ident==1 else b'"total": 1800' in out
        assert b'"tollScreen": "passed"' in out and b'"managedLaneScreen": "passed"' in out
        assert b'"status": "complete"' in out and b'"stop": '+(b'300' if ident==1 else b'0') in out
    finally:
        subprocess.run(['systemctl','stop',name+'.service'],capture_output=True)


if __name__=='__main__':
    if not __debug__ or os.getuid()!=0 or os.uname().nodename.split('.')[0]!='ubuntu-dev01':
        raise SystemExit('Use an isolated Ubuntu Dev test host')
    for profile,case in [(1,'ok'),(2,'ok')]+[(1,k) for k in (
            'bad-key','expired','counts','binding','consent','permissions','corrupt','interrupt','cancel-route','replay','directory','approval')]:
        with tempfile.TemporaryDirectory(dir='/run',prefix='commute-fixture-') as tmp:
            Path(tmp).chmod(0o711)
            exercise(Path(tmp),profile,case)
