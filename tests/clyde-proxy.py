"""Run under the fictional proxy UID, never on a managed host."""
import base64
import json
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from transport import validate_result

name, check = sys.argv[1:]
assert name.startswith('clyde-')
if check.startswith('deny-key-'):
    path = Path('/run')/(name+'-'+check.removeprefix('deny-key-'))/'private/key'
    try:
        path.open('rb').close()
    except PermissionError:
        sys.exit(0)
    raise RuntimeError('key exposed')
sock = socket.socket(socket.AF_UNIX if check.startswith('deny') else socket.AF_INET)
sock.settimeout(8)
target = 'worker' if check == 'deny-worker' else 'broker'
try:
    if check.startswith('deny'):
        sock.connect('/run/'+name+'-'+target+'/request.sock')
    else:
        sock.connect(('127.0.0.1',8080))
except PermissionError:
    assert check.startswith('deny') and check != 'deny-peer'
    sys.exit(0)
if check == 'deny-peer':
    # A group member can open the socket but must fail the SO_PEERCRED check.
    assert sock.recv(1) == b''
    sys.exit(0)
assert not check.startswith('deny')
if check == 'dashboard':
    sock.sendall(b'GET / HTTP/1.1\r\nHost: 127.0.0.1:8080\r\nConnection: close\r\n\r\n')
    assert sock.makefile('rb').read().endswith(b'fixture')
    print('200')
    sys.exit(0)
token = sys.stdin.readline().strip()
body = json.dumps(dict(pcm=base64.b64encode(bytes(8000)).decode(), history=[])).encode() if token else b''
path = 'turn' if token else 'challenge'
headers = [f'POST /api/clyde/{path} HTTP/1.1','Host: 127.0.0.1:8080',
           'Origin: http://127.0.0.1:8080','Sec-Fetch-Site: same-origin',
           'X-Clyde: talk','Content-Type: application/json',
           'Content-Length: '+str(680001 if check == 'large' else len(body))]
headers.append('Connection: close')
if check == 'wrong-origin':
    headers[2] = 'Origin: http://invalid.test'
if token:
    headers.append('X-Clyde-Nonce: '+token)
sock.sendall(('\r\n'.join(headers)+'\r\n\r\n').encode()+body)
if check == 'hold' and sys.stdin.readline().strip() == 'cancel':
    sock.close()
    sys.exit(0)
with sock.makefile('rb') as stream:
    raw = stream.read(2105350)
if not raw and check == 'hold':
    print('closed')
else:
    head, data = raw.split(b'\r\n\r\n',1)
    code = int(head.split()[1])
    if code != 200:
        assert len(data)<1024 and b'Synthetic' not in data
        print(code)
    elif token:
        assert validate_result(data,token) == ['Synthetic question','Synthetic reply']
        print('verified')
    else:
        assert len(data) == 32
        print(data.decode())
