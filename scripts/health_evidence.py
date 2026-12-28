"""Private local execution contract. No Ansible, host access or scheduling."""
from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import time
import uuid

from scripts.health_snapshot import require
from scripts.health_units import convert, invalid_number, unique

FRESH_MS = 4 * 3600 * 1000


def now_ms():
    return time.time_ns() // 1_000_000


def private(info, mode):
    require(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == mode)


def check_directory(directory):
    info = directory.lstat()
    require(stat.S_ISDIR(info.st_mode))
    private(info, 0o700)


def read_private(directory, name):
    check_directory(directory)
    fd = os.open(directory / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
        private(info, 0o600)
        raw = stream.read(16385)
    require(len(raw) <= 16384)
    return json.loads(raw.decode("utf8"), object_pairs_hook=unique, parse_constant=invalid_number)


def publish(directory, evidence, name="units.json"):
    check_directory(directory)
    data = json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()
    require(len(data) <= 16384)
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as stream:
        path = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(path, directory / name)
        finally:
            path.unlink(missing_ok=True)


@contextmanager
def locked(directory):
    """Nonblocking, short critical section on the private directory inode."""
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        private(os.fstat(fd), 0o700)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def scope_info(directory):
    scope = read_private(directory, "expected.json")
    raw = json.dumps({"expected": scope, "results": []}, sort_keys=True).encode()
    return scope, json.loads(convert(raw)), hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class Expectation:
    run: str
    issued: int
    expected: tuple
    scope: str

    def intent(self, state):
        return dict(schema=1, run=self.run, issued=self.issued, expected=list(self.expected),
                    scope=self.scope, state=state)


def prepare(directory):
    """Caller must discard any previous handle before attempting a new launch."""
    with locked(directory):
        _, report, digest = scope_info(directory)
        token = Expectation(str(uuid.uuid4()), now_ms(), tuple(sorted(report["records"])), digest)
        try:
            previous = read_private(directory, "intent.json")
        except FileNotFoundError:
            previous = {}
        require(type(previous) is dict and previous.get("run") != token.run)
        publish(directory, token.intent("pending"), "intent.json")
        return token


def claim(directory, run, started):
    """Under the writer lock, bind a single callback to the caller's frozen scope."""
    intent = read_private(directory, "intent.json")
    scope, report, digest = scope_info(directory)
    require(type(intent) is dict and type(intent.get("schema")) is int)
    require(type(run) is str and str(uuid.UUID(run, version=4)) == run)
    issued = intent.get("issued")
    require(type(issued) is int and 0 < issued <= started < issued + FRESH_MS)
    token = Expectation(run, issued, tuple(sorted(report["records"])), digest)
    require(intent == token.intent("pending"))
    claimed = token.intent("claimed")
    publish(directory, claimed, "intent.json")
    return claimed, scope, report
