"""One bounded delivery. No collection, retries, user destinations or shell."""
import datetime as dt
import json
import signal
import subprocess
import sys
from zoneinfo import ZoneInfo

LIMIT = 6144
COMMAND = "abbey-health-v1"
SSH = ["ssh", "-F", "/dev/null", "-T", "-x", "-a", "-i", "/etc/abbey-health/publisher",
       "-oBatchMode=yes", "-oIdentitiesOnly=yes", "-oIdentityAgent=none",
       "-oClearAllForwardings=yes", "-oStrictHostKeyChecking=yes",
       "-oUserKnownHostsFile=/etc/abbey-health/pinned", "-oGlobalKnownHostsFile=/dev/null",
       "-oUpdateHostKeys=no", "-oHostKeyAlgorithms=ssh-ed25519", "-oConnectTimeout=4",
       "-oConnectionAttempts=1", "health-in@glass-onion"]


def encode(report):
    created = report["today"]["created"]
    central = ZoneInfo("America/Chicago")
    tomorrow = dt.datetime.fromtimestamp(created/1000, central).date()+dt.timedelta(days=1)
    midnight = dt.datetime.combine(tomorrow, dt.time(), central)
    expires = min(created+86400000, int(midnight.timestamp()*1000))
    envelope = dict(version=1, publisher="abbey-health", revision=created,
                    expires=expires, report=report)
    raw = json.dumps(envelope, separators=(",", ":"), allow_nan=False).encode()
    if len(raw) > LIMIT:
        raise ValueError()
    return raw


def deliver(raw):
    if not 0 < len(raw) <= LIMIT:
        raise ValueError()
    subprocess.run([*SSH, COMMAND], input=raw, timeout=10, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   env={"PATH": "/usr/bin:/bin"})


if __name__ == "__main__":
    try:
        if len(sys.argv) != 1:
            raise ValueError()
        signal.alarm(5)
        payload = sys.stdin.buffer.read(LIMIT+1)
        signal.alarm(0)
        deliver(payload)
    except Exception:
        sys.exit("Health publication failed")
    print("Health publication accepted")
