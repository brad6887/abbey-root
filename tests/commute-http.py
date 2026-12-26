"""Usage: pass temporary nginx binary and mime.types. No application network calls."""
import http.client
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT.parent/'glass-onion/commute'
sys.path[:0] = [str(ROOT/'ansible/roles/portal_commute/files'),str(APP)]
import runtime
import here_preview


def run(tmp,binary,mime):
    profiles,data = here_preview.profiles()
    api = runtime.service.Service(profiles,tmp/'never-created',runtime.Paused(data))
    addr = '127.0.0.1'
    with runtime.service.LocalServer(api,0) as listener:
        upstream = listener.server_port
        with socket.socket() as sock:
            sock.bind((addr,0))
            port = sock.getsockname()[1]
        conf = (ROOT/'ansible/roles/portal/files/nginx.conf').read_text()
        conf = conf.replace('/etc/nginx/mime.types',mime).replace('/run/glass-onion',str(tmp))
        conf = conf.replace('/srv/glass-onion/current',str(tmp)).replace(':8080;',f':{port};')
        conf = conf.replace(':18081',f':{upstream}').replace(':18080;',':1;')
        (tmp/'index.html').write_text('dashboard')
        (tmp/'nginx.conf').write_text(conf)
        args=[binary,'-p',str(tmp),'-c',str(tmp/'nginx.conf'),'-e','stderr']
        subprocess.run(args+['-t'],check=True)
        def get(status,path='/api/commutes',method='GET'):
            conn=http.client.HTTPConnection(addr,port,timeout=4)
            conn.request(method,path)
            res=conn.getresponse()
            body=res.read()
            conn.close()
            assert res.status==status,(status,res.status)
            assert 'no-store' in res.getheader('Cache-Control','')
            return body
        proc=subprocess.Popen(args+['-g','daemon off;'])
        try:
            for _ in range(60):
                try:
                    assert get(200,'/')==b'dashboard'
                    break
                except ConnectionRefusedError:
                    time.sleep(.05)
            for _ in range(2):
                server=listener if _==0 else runtime.service.LocalServer(api,upstream)
                thread=threading.Thread(target=server.serve_forever,daemon=True)
                thread.start()
                try:
                    for method in ('POST','PUT','OPTIONS','HEAD','DELETE'):
                        get(405,method=method)
                    get(400,'/api/commutes?extra')
                    get(400,'/api//commutes')
                    get(404,'/api/commutes/')
                    trips=json.loads(get(200))
                    assert len(trips)==2 and all(not t['simulated'] and t['advice'] is None for t in trips)
                    assert not (tmp/'never-created').exists()
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join()
                get(502)
                assert get(200,'/')==b'dashboard'
        finally:
            proc.terminate()
            proc.wait(timeout=4)
    print('PASS nginx contract, no acquisition, outage isolation and recovery')


with tempfile.TemporaryDirectory() as directory:
    run(Path(directory),*sys.argv[1:])
