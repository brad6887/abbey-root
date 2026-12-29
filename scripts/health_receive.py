"""Forced command. Installed beside the shared application contract by Abbey."""
import fcntl
import json
import os
import signal
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

DEST = Path("/var/lib/abbey-health")
VALIDATOR = "/opt/abbey-health/health_validate.mjs"
LIMIT = 6144
MAX_STATE = 12288


def require(condition):
    if not condition:
        raise ValueError()


def previous(directory):
    # Provision a single literal null only at first commissioning. Loss fails closed.
    fd = os.open(directory/"installed.json", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid()
                and info.st_gid == os.getgid() and stat.S_IMODE(info.st_mode) == 0o640)
        data = stream.read(MAX_STATE+1)
        require(len(data) <= MAX_STATE and (data == b"null" or data.startswith(b"{")))
        return data


def install(directory, raw):
    require(0 < len(raw) <= LIMIT and directory.resolve(strict=True) == directory)
    owner = directory.lstat()
    require(stat.S_ISDIR(owner.st_mode) and owner.st_uid == os.getuid()
            and owner.st_gid == os.getgid() and stat.S_IMODE(owner.st_mode) == 0o750)
    guard = os.open(directory, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        old = previous(directory)
        # Keep both documents separate. No interpolation into code or shell.
        pair = json.dumps([old.decode("ascii"), raw.decode("ascii")]).encode()
        result = subprocess.run(["/usr/local/bin/node", VALIDATOR], input=pair, capture_output=True,
                                timeout=3, check=True, env={"PATH": "/usr/bin:/bin"})
        require(0 < len(result.stdout) <= MAX_STATE)
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
            name = tmp.name
            try:
                tmp.write(result.stdout)
                tmp.flush()
                os.fchmod(tmp.fileno(), 0o640)
                os.fsync(tmp.fileno())
                os.replace(name, directory/"installed.json")
                os.fsync(guard)
            finally:
                Path(name).unlink(missing_ok=True)
    finally:
        os.close(guard)


if __name__ == "__main__":
    signal.alarm(7)
    try:
        require(os.getuid() != 0 and os.environ.get("SSH_ORIGINAL_COMMAND") == "abbey-health-v1")
        install(DEST, sys.stdin.buffer.read(LIMIT+1))
    except Exception:
        sys.exit(1)
