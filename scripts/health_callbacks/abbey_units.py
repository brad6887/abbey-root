"""Explicitly enabled aggregate callback for the approved health tasks."""
import json
import os
from pathlib import Path

from ansible.plugins.callback import CallbackBase

from scripts.health_snapshot import require
from scripts.health_evidence import AVAIL, CHECK, DNS, check_of, result_file
from scripts.health_units import MAX_BYTES, convert
from scripts.health_evidence import claim, locked, now_ms, publish, read_private, slot

PLAYBOOK = Path(__file__).resolve().parents[2] / "ansible/playbooks/lab-check.yml"
REGISTER = "failed_systemd_units"
FIELDS = ("cmd", "end", "rc", "stdout", "stdout_lines", "stderr", "stderr_lines",
          "failed_when_result", "failed", "skipped", "unreachable")


class Handoff:
    def __init__(self, directory, *, run=None):
        self.directory = directory
        self.check = check_of(directory)
        with locked(directory):
            self.started = now_ms()
            self.intent, self.expected, self.report = claim(
                directory, run if run is not None else os.environ.get("ABBEY_HEALTH_RUN"), self.started)
            self.run = self.intent["run"]
            self.expected_ids = self.intent["expected"]
            self.marker = dict(schema=1, run=self.run, started=self.started,
                               expected=self.expected_ids, status="collecting")
            publish(directory, self.marker, "run.json")
        self.remaining = MAX_BYTES
        self.seen = set()

    def accept_dns(self, exchange, token):
        from scripts.health_dns import HOST, project
        require(self.check == DNS and self.run == token.run and list(self.expected) == [HOST])
        key = self.expected[HOST]["id"]
        require(self.report["records"][key]["status"] == "absent")
        require(self.started <= exchange.received)
        self.report["records"][key] = project(exchange, token)

    def accept(self, host, kind, raw, received):
        require(self.check != DNS)
        require(host in self.expected and isinstance(raw, dict))
        spec = self.expected[host]
        key = spec["id"]
        require(self.report["records"][key]["status"] == "absent")
        require(type(received) is int and self.started <= received < 2**53)
        if self.check == AVAIL:
            # Receipt is the first trusted time for a response. Ping has no target clock.
            require(kind in ("ok", "failed", "skipped", "unreachable"))
            for flag in ("failed", "skipped", "unreachable"):
                require(raw.get(flag, kind == flag) is (kind == flag))
            if kind == "ok":
                require(raw.get("ping") == "pong" and raw.get("changed") is False)
                row = dict(status="observed", at=received, value="pong")
            else:
                require("ping" not in raw)
                row = dict(status="collection_failed" if kind == "failed" else kind)
            self.report["records"][key] = dict(row, received=received)
            return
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
        with locked(self.directory):
            require(read_private(self.directory, "intent.json") == self.intent)
            require(read_private(self.directory, "run.json") == self.marker)
            publish(self.directory, dict(self.report, schema=1, run=self.run,
                                         started=self.started, generated=generated,
                                         expected=self.expected_ids, status=status,
                                         complete=complete), result_file(self.check))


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
        label = "availability" if os.environ.get("ABBEY_HEALTH_CHECK") == AVAIL else "failed-unit"
        self._display.warning(f"Abbey {label} export rejected. No new evidence.")

    def v2_playbook_on_start(self, playbook):
        self.batch = None
        self.started = self.collecting = False
        try:
            check = os.environ.get("ABBEY_HEALTH_CHECK", CHECK)
            require(check in (CHECK, AVAIL))
            approved = PLAYBOOK.with_name("health-availability.yml") if check == AVAIL else PLAYBOOK
            if Path(playbook._file_name).resolve() == approved:
                root = Path.home() / ".local/state/abbey-health"
                system = os.environ.get("ABBEY_HEALTH_SYSTEM")
                require(system is not None or check == CHECK)
                self.batch = Handoff(root if system is None else slot(root, system, check))
        except Exception:
            self.reject()

    def v2_playbook_on_play_start(self, play):
        if self.batch is not None and self.batch.check == AVAIL:
            if self.started or play.name != "Verify Abbey controller communication":
                self.reject()
        elif self.batch is not None and not self.started and play.name != "Check Abbey Root lab health":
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
            if self.batch.check == AVAIL:
                require(task.register == "abbey_availability" and task.action == "ansible.builtin.ping"
                        and task.name == "Verify authenticated response")
                self.batch.accept(host, kind, result._result, received)
            elif task.register == REGISTER:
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
