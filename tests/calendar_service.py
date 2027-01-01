"""Temporary text authorization services. Only the kiosk browser reads events."""
import asyncio
import os
from pathlib import Path
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
from calendar_transport import CalendarBroker, CalendarWorker, adapter
from isolated_service import peer
from transport import Hop


def socket_for(role):
    return CODE.with_name(CODE.name.removesuffix('-code') + '-' + role) / 'request.sock'


async def proxy(reader, writer, uid):
    """Forward a single connection unchanged. Broker enforces routes and headers."""
    async def pump(src, dst):
        while data := await src.read(8192):
            dst.write(data)
            await dst.drain()

    try:
        async with asyncio.timeout(10):
            upstream, client = await asyncio.open_unix_connection(socket_for('broker'))
            try:
                peer(client, uid)
                async with asyncio.TaskGroup() as group:
                    tasks = [group.create_task(pump(reader, client)),
                             group.create_task(pump(upstream, writer))]
                    _, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                    for task in pending:
                        task.cancel()
            finally:
                client.close()
    finally:
        writer.close()


def create_service(role, uid, target, port, source):
    if source not in ('synthetic', 'live'):
        raise ValueError('explicit calendar source required')
    path = socket_for(role)
    if role == 'worker':
        key = Ed25519PrivateKey.generate()
        service = CalendarWorker(uid, key, source)
        public = key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        path.with_name('verify').write_bytes(public)
        return service
    if role == 'broker':
        cred = Path(os.environ['CREDENTIALS_DIRECTORY'])
        public = Ed25519PublicKey.from_public_bytes((cred/'verify').read_bytes())
        # systemd credential ACLs report 0440. Preserve Hop's owner-only check.
        key = path.with_name('key')
        with os.fdopen(os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400), 'wb') as out:
            out.write((cred/'key').read_bytes())
        hop = Hop('relay@'+target, int(port), key, cred/'pins')
        hop.argv('calendar')
        return CalendarBroker(hop, proxy_uid=uid, public_key=public, source=source)
    raise ValueError


async def main(role, uid, target='127.0.0.1', port='21421', source=None):
    if role == 'proxy' and source != 'synthetic':
        raise ValueError('the test proxy is synthetic only')
    if role == 'broker' and uid == 'www-data':
        import pwd
        uid = pwd.getpwnam(uid).pw_uid
    uid = int(uid)
    if role == 'relay':
        return await adapter(socket_for('worker'), uid)
    if role == 'proxy':
        server = await asyncio.start_server(lambda r, w: proxy(r, w, uid), '127.0.0.1', 8080)
        Path(os.environ['RUNTIME_DIRECTORY'], 'pid').write_text(str(os.getpid()))
    else:
        path = socket_for(role)
        service = create_service(role, uid, target, port, source)
        server = await asyncio.start_unix_server(service.serve, path, limit=8192)
        path.chmod(0o660)
    async with server:
        await server.serve_forever()


if __name__ == '__main__':
    try:
        asyncio.run(main(*sys.argv[1:]))
    except Exception:
        sys.exit(1)
