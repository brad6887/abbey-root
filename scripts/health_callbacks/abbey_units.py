"""Explicitly enabled aggregate callback for the existing lab play only."""
import json
import os
from pathlib import Path
import stat
import tempfile
import time
import uuid

from ansible.plugins.callback import CallbackBase

from scripts.health_snapshot import require
from scripts.health_units import MAX_BYTES, convert, unique

PLAYBOOK = Path(__file__).resolve().parents[2] / "ansible/playbooks/lab-check.yml"
REGISTER = "failed_systemd_units"
FIELDS = ("cmd", "end", "rc", "stdout", "stdout_lines", "stderr", "stderr_lines",
          "failed_when_result", "failed", "skipped", "unreachable")


def now_ms():
    return time.time_ns() // 1_000_000


def private(info, mode):
    require(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == mode)


def check_directory(directory):
    info = directory.lstat()
    require(stat.S_ISDIR(info.st_mode))
    private(info, 0o700)


def read_scope(directory):
    check_directory(directory)
    fd = os.open(directory / "expected.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
        private(info, 0o600)
        raw = stream.read(16385)
    require(len(raw) <= 16384)
    return json.loads(raw.decode("utf8"), object_pairs_hook=unique)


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


class Handoff:
    def __init__(self, directory):
        self.directory = directory
        self.run = str(uuid.uuid4())
        self.started = now_ms()
        # Invalidate an earlier success before reading this run's private scope.
        publish(directory, dict(schema=1, run=self.run, started=self.started,
                                status="started"), "run.json")
        self.expected = read_scope(directory)
        # Validate the independently supplied cohort before the first play.
        self.report = json.loads(convert(json.dumps(
            {"expected": self.expected, "results": []}).encode()))
        self.expected_ids = sorted(self.report["records"])
        publish(directory, dict(schema=1, run=self.run, started=self.started,
                                expected=self.expected_ids, status="collecting"), "run.json")
        self.remaining = MAX_BYTES
        self.seen = set()

    def accept(self, host, kind, raw, received):
        require(host in self.expected and isinstance(raw, dict))
        spec = self.expected[host]
        key = spec["id"]
        require(self.report["records"][key]["status"] == "absent")
        require(type(received) is int and self.started <= received < 2**53)
        # TaskResult.clean_copy can remove failed and skipped. The callback
        # method supplies that evidence even when the command payload lacks it.
        result = {k: raw[k] for k in FIELDS if k in raw}
        for flag in ("failed", "skipped", "unreachable"):
            if flag in result:
                require(result[flag] is (kind == flag))
        if kind != "ok":
            require(kind in ("failed", "unreachable", "skipped"))
            result[kind] = True
        # Bound the projection before serialization. Ansible already owns
        # the event, including any unrelated diagnostics which we ignore.
        for value in result.values():
            parts = value if isinstance(value, list) else [value]
            require(len(parts) <= 9999)
            require(all(isinstance(v, (str, int, type(None))) for v in parts))
            require(sum(len(v) for v in parts if isinstance(v, str)) <= self.remaining)
        row = {"host": host, REGISTER: result}
        data = json.dumps({"expected": {host: spec}, "results": [row]},
                          allow_nan=False, separators=(",", ":")).encode()
        self.remaining -= len(data)
        require(self.remaining >= 0)
        record = json.loads(convert(data))["records"][key]
        require(record.get("at", 0) <= received)
        if "at" in record:
            record["clock"] = "target_wall"
            if record["at"] < self.started:
                record["before_start"] = True
        self.report["records"][key] = dict(record, received=received)

    def finish(self, generated):
        for key in self.seen:
            if self.report["records"][key]["status"] == "absent":
                self.report["records"][key] = {"status": "missing_result"}
        records = self.report["records"].values()
        require(type(generated) is int and self.started <= generated < 2**53)
        require(all(r.get("received", 0) <= generated for r in records))
        complete = all(r["status"] == "observed" for r in records)
        uncertain = any(r.get("before_start") for r in records)
        status = "partial" if not complete else "clock_uncertain" if uncertain else "completed"
        # A single atomic rename commits the outcome. The start marker remains
        # independent so a crash cannot assign this run to a previous report.
        publish(self.directory, dict(self.report, schema=1, run=self.run,
                                     started=self.started, generated=generated,
                                     expected=self.expected_ids, status=status,
                                     complete=complete))


class CallbackModule(CallbackBase):
    CALLBACK_VERSION = 2.0
    CALLBACK_TYPE = "aggregate"
    CALLBACK_NAME = "abbey_units"
    CALLBACK_NEEDS_ENABLED = True

    def __init__(self):
        super().__init__()
        self.batch = None
        self.collecting = False
        self.started = False

    def reject(self):
        self.batch = None
        self._display.warning("Abbey failed-unit export rejected. No new evidence.")

    def v2_playbook_on_start(self, playbook):
        self.batch = None
        self.started = self.collecting = False
        try:
            if Path(playbook._file_name).resolve() == PLAYBOOK:
                self.batch = Handoff(Path.home() / ".local/state/abbey-health")
        except Exception:
            self.reject()

    def v2_playbook_on_play_start(self, play):
        if self.batch is not None and not self.started and play.name != "Check Abbey Root lab health":
            self.reject()
        self.collecting = not self.started and self.batch is not None
        self.started = True

    def event(self, result, kind):
        if self.batch is None or not self.collecting:
            return
        try:
            received = now_ms()
            task = result._task
            host = result._host.get_name()
            key = self.batch.expected[host]["id"]
            self.batch.seen.add(key)
            if task.register == REGISTER:
                require(task.action in ("command", "ansible.builtin.command"))
                require(task.name == "Read failed systemd units")
                self.batch.accept(host, kind, result._result, received)
            elif kind == "unreachable":
                # Fact gathering or a preceding task may remove the host.
                previous = self.batch.report["records"][key]["status"]
                require(previous != "unreachable")
                if previous == "absent":
                    self.batch.accept(host, kind, {}, received)
        except Exception:
            self.reject()

    def v2_runner_on_ok(self, result):
        self.event(result, "ok")

    def v2_runner_on_failed(self, result, ignore_errors=False):
        self.event(result, "failed")

    def v2_runner_on_skipped(self, result):
        self.event(result, "skipped")

    def v2_runner_on_unreachable(self, result):
        self.event(result, "unreachable")

    def v2_playbook_on_stats(self, stats):
        if self.batch is not None:
            try:
                require(self.started)
                self.batch.finish(now_ms())
            except Exception:
                self.reject()
            self.batch = None
