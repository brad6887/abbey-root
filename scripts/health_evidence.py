"""Private local execution contract. No Ansible, host access or scheduling."""
from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time
import uuid

import yaml

from scripts.health_snapshot import require
from scripts.health_units import convert, invalid_number, unique

FRESH_MS = 4 * 3600 * 1000
ENROLLMENT = Path(__file__).resolve().parents[1]/"config/health.yml"
CHECK = "failed-units"
AVAIL = "availability"
DNS = "dns"
EDGE = "h0004"
DNS_SOURCE = "controller/authoritative-a"
CHECKS = (CHECK, AVAIL, DNS)
PING_SOURCE = "health-availability/abbey_availability"


def check_of(directory):
    if directory.name == f"v1-{EDGE}-{DNS}":
        return DNS
    return AVAIL if re.fullmatch(r"v1-h[0-9]{4}-availability", directory.name) else CHECK


def result_file(check):
    require(check in CHECKS)
    if check == DNS:
        return "dns.json"
    return "availability.json" if check == AVAIL else "units.json"


class _UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        return unique(self.construct_pairs(node, deep=deep))


def load_mapping(path):
    """Reject duplicate keys in approved task and inventory inputs."""
    return yaml.load(path.read_text(), Loader=_UniqueLoader)


def enrollment():
    """Validate all enrolled identities together, including ID uniqueness."""
    allowed = load_mapping(ENROLLMENT)
    require(type(allowed) is dict)
    if allowed:
        convert(json.dumps(dict(expected=allowed, results=[])).encode())
    return allowed


def slot(root, system, check=CHECK):
    """A single deterministic directory per approved system/check pair."""
    check_directory(root)
    return root / _slot_name(system, check)


def _slot_name(system, check=CHECK):
    require(type(system) is str and re.fullmatch(r"h[0-9]{4}", system) and check in CHECKS)
    require(check != DNS or system == EDGE)
    return f"v1-{system}-{check}"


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
    if directory.name.startswith("v1-"):
        # Recompute the one-member scope in memory. Never persist inventory names.
        check_directory(directory.parent)
        check_directory(directory)
        scope = {name: spec for name, spec in enrollment().items()
                 if f'v1-{spec["id"]}-{check_of(directory)}' == directory.name}
        require(len(scope) == 1)
    else:
        # Original single-directory callback and offline fixtures.
        scope = read_private(directory, "expected.json")
    raw = json.dumps({"expected": scope, "results": []}, sort_keys=True).encode()
    report = json.loads(convert(raw))
    if check_of(directory) == AVAIL:
        report.update(check=AVAIL, source=PING_SOURCE)
        raw = b"availability\0" + raw
    if check_of(directory) == DNS:
        from scripts.health_dns import binding
        report.update(check=DNS, source=DNS_SOURCE)
        raw = binding(scope) + raw
    return scope, report, hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class Expectation:
    run: str
    issued: int
    expected: tuple
    scope: str
    check: str = CHECK

    def intent(self, state):
        return dict(schema=1, run=self.run, issued=self.issued, expected=list(self.expected),
                    scope=self.scope, state=state)


def prepare(directory, *, selected=None):
    """Caller must discard any previous handle before attempting a new launch."""
    with locked(directory):
        scope, report, digest = scope_info(directory)
        if selected is not None:
            require(scope == selected)
        token = Expectation(str(uuid.uuid4()), now_ms(), tuple(sorted(report["records"])), digest, check_of(directory))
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
    token = Expectation(run, issued, tuple(sorted(report["records"])), digest, check_of(directory))
    require(intent == token.intent("pending"))
    claimed = token.intent("claimed")
    publish(directory, claimed, "intent.json")
    return claimed, scope, report
