"""Static release format shared by builder, controller and portal."""
from decimal import Decimal
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def point(data):
    c = json.loads(data)
    require(set(c) == {'name','zip','timezone','latitude','longitude','timeoutMs'}
            and type(c['timeoutMs']) in (float, int) and c['timezone'] == 'America/Chicago' and c['name'].strip()
            and re.fullmatch('[0-9]{5}', c['zip'])
            and 1000 <= c['timeoutMs'] <= 60000, 'invalid location')
    result = []
    for key, limit in [('latitude', 90), ('longitude', 180)]:
        value = c[key]
        require(type(value) in (float, int) and -limit <= value <= limit
                and (not value or abs(value) >= 1e-6), 'invalid coordinates')
        # Short decimal notation matching JavaScript Number.toString.
        result.append(format(Decimal(str(value)).normalize(), 'f') if value else '0')
    return ','.join(result)


def manifest(files, version, revision):
    require(re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+(?:-[\w.-]+)?', version, re.ASCII)
            and re.fullmatch('[0-9a-f]{40}', revision), 'invalid release identity')
    point(files['location.json'])
    html = files['index.html'].decode()
    assets = set(files) - {'index.html', 'location.json'}
    refs = set(re.findall(r'(?:href|src)="/([^"]+)"', html))
    require('<title>Glass Onion</title>' in html and refs <= assets and len(refs) == 2
            and {Path(a).suffix for a in refs} == {'.css', '.js'}
            and all(re.fullmatch(r'assets/index-[a-zA-Z0-9_-]{8,}\.(js|css)', a)
                    for a in refs), 'invalid entry point')
    # The accepted Vite split has one lazy import with a two-file dependency map.
    entry = files[next(a for a in refs if a.endswith('.js'))].decode()
    lazy = assets - refs
    if lazy or '__vite__mapDeps' in entry or './Calendar-' in entry:
        pair = re.findall(r'\["(assets/Calendar-[a-zA-Z0-9_-]{8,}\.js)",'
                          r'"(assets/Calendar-[a-zA-Z0-9_-]{8,}\.css)"\]', entry)
        require(len(pair) == 1 and set(pair[0]) == lazy, 'invalid calendar assets')
        module = Path(pair[0][0]).name
        require(f'import(`./{module}`),__vite__mapDeps([0,1])' in entry,
                'missing calendar import')
    for name in assets:
        require(files[name] and not re.search(
                    rb'TEST ALERT|Fictional Weather Office|Design preview|BEGIN .*PRIVATE KEY',
                    files[name]), 'unexpected bundle')
    info = dict(schema=1, version=version, revision=revision, release=version+'-'+revision,
                files={name: digest(data) for name, data in files.items()})
    return json.dumps(info, sort_keys=True).encode()


def validate(files, rid, revision):
    raw = files.pop('release.json')
    meta = json.loads(raw)
    require(meta['release'] == rid and raw == manifest(files, meta['version'], revision),
            'manifest mismatch')
    files['release.json'] = raw
    return files


def verify(archive, rid, revision, checksum):
    path = Path(archive)
    require(path.is_file() and path.stat().st_size < 16000000, 'missing or oversized artifact')
    data = path.read_bytes()
    require(digest(data) == checksum,
            'artifact checksum mismatch')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require(len(z.namelist()) == len(set(z.namelist())) <= 12 and all(
            i.compress_type == zipfile.ZIP_STORED and i.file_size < 4000000
            for i in z.infolist()), 'invalid archive')
        return validate({n: z.read(n) for n in z.namelist()}, rid, revision)


def pack(out, rev):
    version = json.loads(Path('app/package.json').read_text())['version']
    root = Path('app/dist')
    files = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}
    files['release.json'] = manifest(files, version, rev)
    rid = version+'-'+rev
    dest = Path(out)/(rid+'.zip')
    with zipfile.ZipFile(dest, 'x') as z:
        for name in sorted(files):
            z.writestr(zipfile.ZipInfo(name), files[name])
    checksum = digest(dest.read_bytes())
    verify(dest, rid, rev, checksum)
    with dest.with_suffix('.sha256').open('x') as sidecar:
        sidecar.write(checksum+'  '+dest.name+'\n')
    print(rid, checksum)


if __name__ == '__main__':
    if sys.argv[1] == 'pack':
        pack(*sys.argv[2:])
    elif sys.argv[1] == 'verify':
        verify(*sys.argv[2:])
        print('verified', sys.argv[3])
    else:
        sys.exit('expected pack or verify')
