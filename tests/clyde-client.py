"""Synthetic PCM sender and volatile history. Only status and timings leave this process."""
import http.client
import json
import re
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from transport import encode, require, validate_result


def post(path, body=b'', token=None):
    conn = http.client.HTTPConnection('127.0.0.1',8080,timeout=65)
    headers = {'Origin':'http://127.0.0.1:8080','Content-Type':'application/json',
               'X-Clyde':'talk','Sec-Fetch-Site':'same-origin'}
    if token:
        headers['X-Clyde-Nonce'] = token
    conn.request('POST','/api/clyde/'+path,body,headers)
    return conn


def run():
    inputs = json.loads(sys.stdin.buffer.readline(1350000))
    history = []
    for n, pcm in enumerate(inputs):
        body = encode(dict(pcm=pcm,history=history))
        require(n<2 and len(body)<=680000)
        connection = post('challenge')
        try:
            response = connection.getresponse()
            require(response.status==200)
            nonce = response.read(33).decode()
            require(re.fullmatch('[0-9a-f]{32}',nonce))
        finally:
            connection.close()
        start = time.monotonic()
        conn = post('turn',body,nonce)
        try:
            if sys.stdin.buffer.readline(10)==b'cancel\n':
                print('disconnect',flush=True)
                return
            response = conn.getresponse()
            if response.status != 200:
                print('error', response.status,flush=True)
                return
            data = response.read(2105350)
            question, reply = validate_result(data,nonce)
            require(all(word in question.lower() for word in [('capital','france'),('river','city')][n]))
            require(('paris','seine')[n] in reply.lower())
            size = int.from_bytes(data[:4],'big')
            samples = data[4+size+44:]
            require(len(samples)>8000 and any(samples))
            print('verified',n+1,round((time.monotonic()-start)*1000),'ms',
                  round(len(samples)/44100,2),'audio seconds',flush=True)
            history.append([question,reply])
        finally:
            conn.close()


if __name__ == '__main__':
    try:
        run()
    except Exception:
        print('rejected',flush=True)
        sys.exit(1)
