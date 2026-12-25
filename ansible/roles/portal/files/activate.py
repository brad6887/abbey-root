"""Serial, local release transactions. Only the history file commits a switch."""
import fcntl
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from release import digest, require, validate, verify

ROOT = Path('/srv/glass-onion')


def health(files):
    subprocess.run(['runuser', '-u', 'www-data', '--', '/usr/sbin/nginx', '-e', 'stderr', '-t', '-c', '/opt/glass-onion/nginx.conf'], check=True)
    sockets = subprocess.check_output(['ss', '-Hlnt',
                                       'sport = :8080 or sport = :18080 or sport = :80 or sport = :443'], text=True)
    require(sorted(line.split()[3] for line in sockets.splitlines()) ==
            ['127.0.0.1:18080', '127.0.0.1:8080'], 'unexpected listeners')
    probe(files, 8080)


def probe(files, port):
    for name, data in files.items():
        conn = http.client.HTTPConnection('127.0.0.1', port, timeout=3)
        conn.request('GET', '/' if name == 'index.html' else '/'+name)
        response = conn.getresponse()
        mime = {'.js': ('application/javascript', 'text/javascript'), '.css': ('text/css',),
                '.html': ('text/html',), '.json': ('application/json',)}
        require(response.headers.get_content_type() in mime[Path(name).suffix], 'bad MIME '+name)
        require(response.status == 200 and response.read() == data, 'served bytes differ '+name)
        conn.close()
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=3)
    conn.request('GET', '/api/nws/active?point=invalid')
    response = conn.getresponse()
    require(response.status == 400 and response.getheader('X-Portal-Relay') == '1',
            'local relay not ready')
    conn.close()


def read_release(path, fingerprint):
    require(path.is_dir() and not path.is_symlink(), 'missing release')
    files = {}
    for p in path.rglob('*'):
        require(not p.is_symlink(), 'unsafe release')
        require(p.is_file() or p == path/'assets', 'unexpected release entry')
        if p.is_file():
            files[str(p.relative_to(path))] = p.read_bytes()
    require(digest(files['release.json']) == fingerprint, 'changed manifest')
    return validate(files, path.name, path.name.rsplit('-', 1)[1])


def switch(root, rid):
    link = root/'current'
    if not rid:
        link.unlink(missing_ok=True)
        return
    tmp = root/'.next'
    if tmp.is_symlink():
        tmp.unlink()
    tmp.symlink_to('releases/'+rid)
    tmp.replace(link)


def run(root, action, rid='', archive='', revision='', checksum='', check=health):
    releases, current, ledger = root/'releases', root/'current', root/'.history'
    history = json.loads(ledger.read_text()) if ledger.exists() else {}
    require(isinstance(history, dict) and len(history) <= 3 and all(
        re.fullmatch(r'[0-9][\w.-]*-[0-9a-f]{40}', name) and re.fullmatch('[0-9a-f]{64}', fingerprint)
        for name, fingerprint in history.items()), 'invalid history')
    old = next(iter(history), '')
    actual = os.readlink(current) if current.is_symlink() else ''
    require(actual or not current.exists(), 'unmanaged current')
    require(not actual or re.fullmatch(r'releases/[0-9][\w.-]*-[0-9a-f]{40}', actual),
            'foreign current link')
    print(json.dumps(dict(current=actual, validated=old, proposed=rid,
                          rollback=list(history)[1:3])), flush=True)
    if action == 'recover':
        if old:
            files = read_release(releases/old, history[old])
        switch(root, old)
        if old:
            check(files)
        return
    require(actual == ('releases/'+old if old else ''), 'interrupted switch, recover first')
    if action == 'status':
        if old:
            check(read_release(releases/old, history[old]))
        return
    require(action in ('rollback', 'deploy'), 'invalid action')
    if old and action == 'deploy':
        read_release(releases/old, history[old])
    dest = releases/rid
    if action == 'deploy':
        files = verify(archive, rid, revision, checksum)
        fingerprint = digest(files['release.json'])
        if dest.exists() or dest.is_symlink():
            require(read_release(dest, fingerprint) == files, 'release collision')
        else:
            with tempfile.TemporaryDirectory(dir=releases, prefix='.stage-') as temp:
                stage = Path(temp)
                for name, data in files.items():
                    p = stage/name
                    p.parent.mkdir(exist_ok=True)
                    p.write_bytes(data)
                    p.chmod(0o644)
                (stage/'assets').chmod(0o755)
                stage.chmod(0o755)
                stage.rename(dest)
    else:
        require(rid in list(history)[1:3], 'rollback not retained')
        fingerprint = history[rid]
    files = read_release(dest, fingerprint)
    if rid == old:
        check(files)
        return
    # Reject attempts to replace an already validated identity.
    require(history.get(rid, fingerprint) == fingerprint, 'release identity changed')
    updated = {rid: fingerprint, **history}
    keep = dict(list(updated.items())[:3])
    tmp = root/'.history.new'
    tmp.write_text(json.dumps(keep))
    try:
        switch(root, rid)
        check(files)
        tmp.replace(ledger)
    except BaseException:
        switch(root, old)
        if old:
            check(read_release(releases/old, history[old]))
        raise
    print('activated', rid)
    for name in updated.keys()-keep.keys():
        victim = releases/name
        require(not victim.samefile(current), 'active release protected')
        read_release(victim, history[name])
        shutil.rmtree(victim)


if __name__ == '__main__':
    with Path(__file__).open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        run(ROOT, *sys.argv[1:])
