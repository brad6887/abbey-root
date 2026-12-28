"""Deterministic source allowlist. Never extract paths supplied by an archive."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

PREVIOUS = ('acquisition.py', 'budget.py', 'here.py', 'policy.py', 'service.py')
NAMES = PREVIOUS + ('locations.py',)
PREVIOUS_HASH = '8716c4f8518740a84cdc0f865fedd7fd3c8a1180067afa6c2bf18ab2f495a2a9'
# Reviewed application modules. Update only after contract and rollback tests.
PHASE6B = '2385396c6e07ea159a8a7089298cbf451ccda258341ef24338c993a9118a4272'
PHASE7 = '05ebc7ceb5b9a11eabcbb41bd7bef01bcfa850dea2cfbc1bc972f08b408521f6'
PHASE8 = 'b590b588e08738c90a8fdc704c016c23616fd0af521a84a7cd1e454750d40d10'
MODULES = 'b4d9e5381a91283a021f977fea0ea1a085158f7c93012353948caff03e79746c'
CORRIDORS = '079fb03ac6a2edff6643c0c53e04dffbdb8e3a46233c0b1e80a85fce7e10fed7'
TYPICAL = '7ce34749ade2aa73724916e4b1fe373b355ac30503fffbe0b52bf98a97e30b34'
VARY = '37fcac4269c3a41b296e39ea27e45c1a86f10b90f93ee0f334a08432b8791d3c'
IDENTITY_ONLY = 'fb4afe6939868c97630ed789c9d0b09f3ba7ba3a6faad438ab02ae18883d8126'
HOUSEHOLD = 'fb101b27413f05a722fe7e70d42729db30f5ca93e5f61c3a6f8db642753e0030'
PHASE9C = 'f2c7feafa4bd6e03ca276ecceb4661f414ab9c0566fe7eae3e27817c807d5fd4'
PHASE9A = '7abb7c1756fb45fb209a8e3a7f138f21b084fcf924ee8254b3e5d48f77d0d779'
ROOT = Path('/opt/glass-commute')


def require(value):
    if not value:
        raise ValueError('Invalid commute release')


def compatible(files, retained=False):
    previous = retained and 'locations.py' not in files
    names = PREVIOUS if previous else NAMES
    legacy = retained and 'commissioning.py' not in files
    expected = {*names,'runtime.py'}
    if not legacy:
        expected.add('commissioning.py')
    require(set(files)==expected)
    modules = {name: files[name] for name in names}
    digest = hashlib.sha256(json.dumps(modules, sort_keys=True).encode()).hexdigest()
    allowed = {PREVIOUS_HASH} if previous else {PHASE6B} if legacy else {MODULES}
    if retained and not legacy:
        allowed.update((PHASE7, PHASE8, PHASE9A, PHASE9C, HOUSEHOLD, IDENTITY_ONLY, VARY, TYPICAL, CORRIDORS))
    require(digest in allowed)
    version = '6' if previous else '6B' if legacy else 'appliance'
    require(files['runtime.py'].startswith('# commute-contract: '+version+'\n'))


def assemble(revision, files):
    files = dict(files, **{'runtime.py': Path(__file__).with_name('runtime.py').read_text()})
    files['commissioning.py'] = Path(__file__).with_name('commissioning.py').read_text()
    compatible(files)
    return json.dumps([revision, files], sort_keys=True, separators=(',', ':')).encode()


def build(app):
    def git(*args):
        return subprocess.check_output(['git', '-C', app, *args])
    require(not git('status', '--porcelain'))
    revision = git('rev-parse', 'HEAD').decode().strip()
    files = {n: git('show', revision+':commute/'+n).decode() for n in NAMES}
    return assemble(revision, files)


def verify(body, revision, digest, retained=False):
    require(re.fullmatch('[a-f0-9]{40}', revision) and hashlib.sha256(body).hexdigest() == digest)
    rev, files = json.loads(body)
    require(rev == revision)
    compatible(files, retained)
    for name, source in files.items():
        compile(source, name, 'exec')
    return files


def switch(root, action, revision, digest, check=False):
    require(re.fullmatch('[a-f0-9]{64}', digest))
    release = root/'releases'/digest
    exists = release.exists()
    require(not release.is_symlink() and (exists or action == 'deploy'))
    artifact = release/'bundle' if exists else root/'candidate'
    body = artifact.read_bytes()
    files = verify(body, revision, digest, retained=exists and action == "rollback")
    if exists:
        require(set(p.name for p in release.iterdir()) == {*files, 'bundle'})
        for name, source in files.items():
            path = release/name
            require(not path.is_symlink() and path.read_bytes() == source.encode()
                    and path.stat().st_uid == os.getuid() and not path.stat().st_mode & 0o022)
    elif not check:
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            stage = Path(tmp)
            for name, source in dict(files, bundle=body.decode()).items():
                (stage/name).write_text(source)
                (stage/name).chmod(0o644)
            stage.chmod(0o755)
            stage.rename(release)
    current = root/'current'
    require(not current.exists() or current.is_symlink())
    if current.is_symlink() and current.readlink() == release:
        return 'unchanged'
    if not check:
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            pointer = Path(tmp)/'current'
            pointer.symlink_to(release)
            pointer.replace(current)
    return 'switch'


if __name__ == '__main__':
    action, *args = sys.argv[1:]
    if action == 'build':
        app, output = args
        data = build(app)
        with open(output, 'xb') as stream:
            stream.write(data)
        print(hashlib.sha256(data).hexdigest())
    elif action == 'inspect':
        selected = (ROOT/'current').resolve(strict=True)
        require(selected.parent == ROOT/'releases')
        rev, _ = json.loads((selected/'bundle').read_bytes())
        require(switch(ROOT, 'rollback', rev, selected.name, True) == 'unchanged')
        print(rev, selected.name)
    elif action == 'verify':
        path, rev, sha = args
        verify(Path(path).read_bytes(), rev, sha)
    else:
        require(action in ('rollback', 'deploy'))
        rev, sha, mode = args
        print(switch(ROOT, action, rev, sha, mode == 'check'))
