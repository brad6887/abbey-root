"""Prepare offline inputs locally with the existing fixture's allowlist."""
import base64
import csv
import hashlib
import json
import platform
import sys
import os
from pathlib import Path
import tarfile
import tempfile
import clyde_models


def inventory(tree):
    # Installed RECORDs check local consistency, not publisher authenticity.
    files = {}
    for part in ('voice', 'talk'):
        folder = tree/part
        recorded = set()
        for record in sorted(folder.glob('*.dist-info/RECORD')):
            with record.open(newline='') as rows:
                for name, signature, size in csv.reader(rows):
                    if name.startswith('../') or name.endswith('.pyc'):
                        continue
                    path = folder/name
                    if Path(name).is_absolute() or '..' in Path(name).parts:
                        raise ValueError('unsafe package path')
                    recorded.add(path)
                    if record.parent.name.startswith('pip-'):
                        continue
                    with path.open('rb') as stream:
                        digest = hashlib.file_digest(stream, 'sha256').digest()
                    actual = 'sha256=' + base64.urlsafe_b64encode(digest).decode().rstrip('=')
                    if path != record and (actual != signature or int(size) != path.stat().st_size):
                        raise ValueError('dependency drift')
                    files[path.relative_to(tree).as_posix()] = digest.hex()
        if recorded != {p for p in folder.rglob('*') if p.is_file()}:
            raise ValueError('unrecorded or missing dependency')
    for name in ('alan.onnx', 'alan.onnx.json', 'base.en/model.bin',
                 'base.en/config.json', 'base.en/tokenizer.json', 'base.en/vocabulary.txt'):
        with (tree/name).open('rb') as stream:
            files[name] = hashlib.file_digest(stream, 'sha256').hexdigest()
    return files


def pack(work):
    work = Path(work)
    if (not __debug__ or os.getuid() == 0 or work.is_symlink() or not work.is_dir()
            or work.stat().st_uid != os.getuid() or work.stat().st_mode & 0o077
            or any(work.iterdir()) or sys.version_info[:2] != (3, 12)
            or platform.machine() != 'x86_64'):
        raise ValueError('require empty private workspace and native Python 3.12 on x86_64')
    with tempfile.TemporaryDirectory(dir=work) as folder:
        root = Path(folder)
        (root/'code').mkdir()
        clyde_models.provision(root, Path(__file__).resolve().parents[2]/'glass-onion/voice')
        tree = root/'assets'
        files = inventory(tree)
        bundle = root/'bundle.tar'
        with tarfile.open(bundle, 'x:') as out:
            for name in sorted(files):
                path = tree/name
                info = tarfile.TarInfo(name)
                info.size = path.stat().st_size
                with path.open('rb') as f:
                    out.addfile(info, f)
        with bundle.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        with (work/'inventory.json').open('x') as stream:
            json.dump(dict(machine=platform.machine(), python=platform.python_version(),
                           sha256=digest, files=files), stream, sort_keys=True, indent=2)
        os.link(bundle, work/('clyde-voice-'+digest+'.tar'))
        print(digest)


if __name__ == '__main__':
    os.umask(0o077)
    pack(sys.argv[1])
