"""Stay in the user service while Snap moves Firefox into its own scope."""
import fcntl
import http.client
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading

URL = 'http://127.0.0.1:8080/'
PROFILE = Path.home() / 'snap/firefox/common/abbey-kiosk'
UNIT = 'glass-kiosk.service'


def ready():
    conn = http.client.HTTPConnection('127.0.0.1', 8080, timeout=3)
    try:
        conn.request('GET', '/')
        reply = conn.getresponse()
        return reply.status == 200 and b'<title>Glass Onion</title>' in reply.read(65536)
    except (OSError, http.client.HTTPException):
        return False
    finally:
        conn.close()


def supervise(stop, probe=ready, executable='/snap/bin/firefox', profile=PROFILE):
    with (profile / '.supervisor').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print('Waiting for local dashboard', flush=True)
        while not stop.is_set() and not probe():
            stop.wait(3)
        if stop.is_set():
            return
        child = subprocess.Popen([executable, '--no-remote', '--profile', str(profile),
                                  '--kiosk', URL])
        print('Started Firefox pid', child.pid, flush=True)
        while child.poll() is None:
            if stop.wait(1):
                child.terminate()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                return
        print('Firefox exited', child.returncode, flush=True)


def escape():
    # systemd suppresses Restart=always on an explicit stop, including during backoff.
    subprocess.run(['systemctl', '--user', 'stop', UNIT], check=True, timeout=25)
    subprocess.run(['gnome-session-quit', '--logout', '--no-prompt', '--force'], check=True)


if __name__ == '__main__':
    if Path.home() != Path('/home/glass-kiosk') or os.getuid() == 0:
        sys.exit('Kiosk account required')
    if sys.argv[1:] == ['escape']:
        escape()
    else:
        if not os.getenv('WAYLAND_DISPLAY'):
            sys.exit('Waiting for GNOME Wayland environment')
        stopping = threading.Event()
        signal.signal(signal.SIGTERM, lambda *_: stopping.set())
        supervise(stopping)
