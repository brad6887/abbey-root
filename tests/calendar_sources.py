"""Offline source checks. Render split units but never start them or open the page."""
import asyncio
import json
import os
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

import clyde_calendar as calendar


def command(unit):
    line = next(s for s in unit.read_text().splitlines() if s.startswith('ExecStart='))
    return line.split('calendar_service.py ')[1].split()


async def turns(broker, worker, source):
    from calendar_transport import LIMIT, QUESTION, proof
    from transport import encode, unpack

    async def exchange(role, packet, budget):
        assert role == 'calendar'
        return await worker.authorize(*unpack(packet, LIMIT))

    async def ask(label):
        nonce, client = secrets.token_hex(16), secrets.token_hex(16)
        body = encode(dict(question=QUESTION, client=client, source=label))
        status, reply = await broker.dispatch(asyncio.StreamReader(), nonce, body)
        if status == 200:
            message, signature = reply.rsplit(b'|', 1)
            assert message == proof(source, nonce, client, int(message.split(b'|')[-1]))
            broker.public_key.verify(bytes.fromhex(signature.decode()), message)
        return status

    other = 'live' if source == 'synthetic' else 'synthetic'
    with patch.object(type(broker.voice), 'exchange', side_effect=exchange) as hop:
        try:
            await ask(other)
        except ValueError:
            hop.assert_not_called()
        else:
            raise AssertionError('broker accepted the wrong source')
        with patch.object(worker, 'source', other):
            assert await ask(source) == 503
        with patch.object(broker, 'public_key', Ed25519PrivateKey.generate().public_key()):
            assert await ask(source) == 503
        for _ in range(2):
            assert await ask(source) == 200


def check_source(lab, entry, root, tmp, source):
    lab.render(root, calendar_test=True, calendar_side='worker',
               calendar_peer_key=(root/'client.pub').read_text(), calendar_source=source)
    args = command(root/lab.unit('worker'))
    assert args[0] == 'worker' and args[-1] == source
    with patch.object(entry, 'socket_for', return_value=root/'request.sock'):
        worker = entry.create_service(*args)
        for invalid in (None, 'unknown'):
            try:
                entry.create_service(*args[:-1], invalid)
            except ValueError:
                continue
            raise AssertionError('missing or invalid source accepted')

    out = calendar.prepare_kiosk(lab, tmp, root/'verify', root/'relay.pub', source=source)
    manifest = json.loads((out/'manifest.json').read_text())
    assert manifest['source'] == source and manifest['glass_onion_revision'] == calendar.REV
    assert (out/'private/verify').read_bytes() == (root/'verify').read_bytes()
    assert not (out/'private/broker').exists()
    args = command(out/lab.unit('broker'))
    assert args[0] == 'broker' and args[-1] == source
    cred = tmp/'credentials'
    cred.mkdir(mode=0o700)
    shutil.copyfile(out/'private/verify', cred/'verify')
    shutil.copy(out/'private/broker.pins', cred/'pins')
    (cred/'key').write_bytes(b'unusable')
    with patch.dict(os.environ, CREDENTIALS_DIRECTORY=str(cred)), \
            patch.object(entry, 'socket_for', return_value=tmp/'request.sock'):
        broker = entry.create_service(*args)
    assert worker.source == broker.source == source
    asyncio.run(turns(broker, worker, source))

    app = tmp/'app'
    shutil.copyfile(lab.BASE/'tests/calendar-snapshot.mjs', app/'check.mjs')
    lab.run('node', 'check.mjs', calendar.MODES[source], source, cwd=app)
    print(source, 'source checks passed', flush=True)


def check(lab):
    with tempfile.TemporaryDirectory(prefix='clyde-', dir='/tmp') as directory:
        root = Path(directory)
        calendar.export_services(lab, root, worker=True)
        sys.path.insert(0, str(root/'code'))
        import calendar_service as entry
        # Numeric placeholders for systemd-analyze only. No accounts or keys installed.
        lab.ids.update(relay=61201, worker=61202, broker=61203, proxy=61204)
        for role in ('worker', 'relay'):
            (root/lab.unit(role+'-uid')).write_text('[Service]\nExecStart=/usr/bin/true\n')
        for name in ('client.pub', 'relay.pub'):
            public = Ed25519PrivateKey.generate().public_key()
            (root/name).write_bytes(public.public_bytes(Encoding.OpenSSH, PublicFormat.OpenSSH))
        for source in calendar.MODES:
            with tempfile.TemporaryDirectory(prefix='clyde-', dir='/tmp') as kiosk:
                check_source(lab, entry, root, Path(kiosk), source)
