"""Install an independently approved local offline bundle without following links."""
import grp
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
import tarfile
import tempfile

ROOT = Path('/opt/clyde/voice')
DEST = ROOT / 'assets'
REQUIRED = {'alan.onnx', 'alan.onnx.json', 'base.en/model.bin', 'base.en/config.json',
            'base.en/tokenizer.json', 'base.en/vocabulary.txt',
            'talk/faster_whisper/__init__.py', 'voice/piper_tts/__init__.py'}


def require(ok):
    if not ok:
        raise ValueError('offline asset verification failed')


def secure(path, directory):
    st = path.lstat()
    require(st.st_uid == 0 and not st.st_mode & 0o022)
    if path == DEST or DEST in path.parents:
        require(st.st_gid == grp.getgrnam('clyde-voice').gr_gid)
        require(stat.S_IMODE(st.st_mode) == (0o750 if directory else 0o640))
    require(stat.S_ISDIR(st.st_mode) if directory else
            stat.S_ISREG(st.st_mode) and st.st_nlink == 1)


def verify(tree, expected):
    secure(tree, True)
    directories = {parent.as_posix() for name in expected
                   for parent in Path(name).parents if parent != Path('.')}
    seen = set()
    for path in tree.rglob('*'):
        name = path.relative_to(tree).as_posix()
        if path.is_dir():
            require(name in directories)
            secure(path, True)
            continue
        secure(path, False)
        require(name in expected)
        with path.open('rb') as src:
            require(hashlib.file_digest(src, 'sha256').digest() == expected[name])
        seen.add(name)
    require(seen == set(expected))


def stage(digest, mode):
    require(os.geteuid() == 0 and re.fullmatch('[0-9a-f]{64}', digest))
    require(mode in ('check', 'install'))
    for path in (ROOT.parent.parent, ROOT.parent, ROOT):
        secure(path, True)
    group = grp.getgrnam('clyde-voice').gr_gid
    require(group > 0)
    with tempfile.TemporaryDirectory(dir=ROOT) as temporary:
        # Verify a private snapshot before parsing any archive headers.
        source = '/var/tmp/clyde-voice-' + digest + '.tar'
        with os.fdopen(os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as src, \
                tempfile.TemporaryFile(dir=temporary) as copy:
            st = os.fstat(src.fileno())
            require(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o600 and st.st_nlink == 1)
            require(0 < st.st_size <= 2**30)
            h = hashlib.sha256()
            left = st.st_size
            while left:
                data = src.read(min(left, 1024**2))
                require(data)
                left -= len(data)
                copy.write(data)
                h.update(data)
            require(h.hexdigest() == digest)
            copy.seek(0)
            candidate = Path(temporary) / 'assets'
            candidate.mkdir()
            expected = {}
            with tarfile.open(fileobj=copy, mode='r:') as archive:
                for item in archive:
                    name = item.name
                    require(item.type == tarfile.REGTYPE and item.sparse is None and name not in expected)
                    require(not set(name.split('/')) & {'', '..', '.'})
                    require(name.startswith(('talk/', 'voice/')) or name in REQUIRED)
                    path = candidate / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with archive.extractfile(item) as data, path.open('xb') as out:
                        h = hashlib.sha256()
                        while block := data.read(1024**2):
                            h.update(block)
                            out.write(block)
                        expected[name] = h.digest()
            require(REQUIRED <= expected.keys())
            if os.path.lexists(DEST):
                verify(DEST, expected)
                return 'verified'
            for path in [candidate, *candidate.rglob('*')]:
                os.chown(path, 0, group)
                path.chmod(0o750 if path.is_dir() else 0o640)
            verify(candidate, expected)
            if mode == 'install':
                candidate.rename(DEST)
            return 'new'


if __name__ == '__main__':
    try:
        os.umask(0o077)
        print(stage(*sys.argv[1:]))
    except Exception:
        sys.exit('Cannot verify or install approved offline assets')
