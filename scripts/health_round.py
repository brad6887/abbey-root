"""One time-bounded collection slot. The existing observers and publisher own all I/O."""
import datetime as dt
import os
from pathlib import Path
import signal
import socket
import stat
import subprocess
import sys
from zoneinfo import ZoneInfo

from scripts import health_daily as daily, health_evidence as evidence
from scripts import health_observe, health_publish, health_verified
from scripts.health_snapshot import require

CENTRAL = ZoneInfo("America/Chicago")
ROOT = health_observe.ROOT
SOCKET = "/run/abbey-health-publish.sock"
SLOTS = ("05:45", "09:30")
PLAN = tuple((host, key, check) for check in (evidence.AVAIL, evidence.CHECK)
             for host, key, _ in daily.ROSTER) + (("edge01", evidence.EDGE, evidence.DNS),)


def selection(all_checks, hosts, checks):
    if all_checks == 1 and not hosts and not checks:
        return PLAN
    require(not all_checks and len(hosts) == len(checks) == 1)
    chosen = tuple(p for p in PLAN if (p[0], p[2]) == (hosts[0], checks[0]))
    require(len(chosen) == 1)
    return chosen


def window(now, permit=None):
    """A two-minute launch grace, never a catch-up or a second start."""
    local = dt.datetime.fromtimestamp(now / 1000, CENTRAL)
    for clock in SLOTS:
        start = dt.datetime.combine(local.date(), dt.time.fromisoformat(clock), CENTRAL)
        if dt.timedelta() <= local - start < dt.timedelta(minutes=2):
            return clock
    require(permit is not None and 0 <= now - permit < 120000)
    require(local.hour < 23)
    return "acceptance"


def reserve(directory, now, name):
    day = dt.datetime.fromtimestamp(now / 1000, CENTRAL).date().isoformat()
    file = name.replace(":", "") + ".json"
    try:
        last = evidence.read_private(directory, file)
        require(set(last) == {"day"} and dt.date.fromisoformat(last["day"]).isoformat() < day)
    except FileNotFoundError:
        pass
    # Durable before the first invocation, even if the service is killed mid-round.
    evidence.publish(directory, {"day": day}, file)
    fd = os.open(directory, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def ready(root):
    require(socket.gethostname().split(".")[0] == health_observe.CONTROLLER)
    require(os.geteuid() != 0)
    env = subprocess.check_output(["/usr/bin/systemctl", "show", "abbey-health-round.service",
                                   "-p", "Environment", "--value"], text=True, timeout=5)
    pin, = [entry.split("=", 1)[1] for entry in env.split() if entry.startswith("ABBEY_ROUND_REVISION=")]
    head = subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD"], cwd=ROOT, text=True)
    require(head.strip() == pin)
    require(not subprocess.check_output(
        ["/usr/bin/git", "status", "--porcelain", "--", "scripts", "tools", "config", "ansible"],
        cwd=ROOT))
    require(subprocess.check_output(["/usr/bin/timedatectl", "show", "-p", "NTPSynchronized",
                                     "--value"], timeout=5).strip() == b"yes")
    require(daily.roster()[1] == {key for _, key, _ in daily.ROSTER})
    require(len(set(PLAN)) == len(PLAN) == 15)
    for host, key, _ in daily.ROSTER:
        scope, _ = health_observe.select(host)
        require(scope[host]["id"] == key)
    for _, key, check in PLAN:
        directory = evidence.slot(root, key, check)
        for path in (directory, directory / "observe"):
            try:
                evidence.check_directory(path)
            except FileNotFoundError:
                break
    info = os.lstat(SOCKET)
    require(stat.S_ISSOCK(info.st_mode) and info.st_uid == os.geteuid()
            and stat.S_IMODE(info.st_mode) == 0o600)


def observe(host, check):
    # The CLI performs its own mandatory single-task preflight before execution.
    cmd = [ROOT / "tools/bin/abbey", "health", "observe", "--host", host, "--check", check]
    env = dict(HOME=str(Path.home()), PATH="/usr/bin:/bin", LANG="C.UTF-8")
    with subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, start_new_session=True) as child:
        try:
            return child.wait()
        except BaseException:
            # Let the observer terminate its separate Ansible process group.
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
            raise


def deliver(raw):
    # A short-lived systemd worker runs the installed publisher as health-out.
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as channel:
        channel.settimeout(16)
        channel.connect(SOCKET)
        channel.sendall(raw)
        channel.shutdown(socket.SHUT_WR)
        with channel.makefile("rb") as reply:
            require(reply.read(64) == b"Health publication accepted\n")


def collect(root, directory, start, name, plan):
    if name:
        reserve(directory, start, name)
    seen = set()
    failures = 0
    for host, key, check in plan:
        tick = evidence.now_ms()
        require(start <= tick < start + 540000)
        prior = health_verified.current(evidence.slot(root, key, check))
        previous = prior.get("observation") or prior.get("attempt") or {}
        rc = observe(host, check)
        require(rc in (0, 1))
        result = health_verified.current(evidence.slot(root, key, check))
        item = result.get("observation") or result.get("attempt")
        current = item and item["issued"] >= tick and item["run"] != previous.get("run")
        if current:
            require(item["system"] == key and item["check"] == check and item["run"] not in seen)
            seen.add(item["run"])
        ok = (current and result["status"] == "verified" and rc == 0
              and (check != evidence.DNS or item["value"] == "healthy"))
        failures += int(not ok)
        outcome = "no-new-evidence"
        if current:
            outcome = str(item["value"])
            if check == evidence.AVAIL and outcome == "pong":
                outcome = "local" if host == health_observe.CONTROLLER else "reachable"
        print(key, check, outcome, "verified" if ok else "attention", flush=True)
    with evidence.locked(root):
        report = daily.assemble(root)
        day = report["today"]
        require(report["schema"] == 3 and report["source"] == "verified-handoff"
                and day["definition"] == 3 and day["cohort"] == 1)
        raw = health_publish.encode(report)
        now = evidence.now_ms()
        require(start <= day["created"] <= now < start + 570000)
        require(dt.datetime.fromtimestamp(now / 1000, CENTRAL).date()
                == dt.datetime.fromtimestamp(start / 1000, CENTRAL).date())
        require(dt.datetime.fromtimestamp(now / 1000, CENTRAL).strftime("%H:%M") != "23:59")
        print("Publishing", day["created"], "attempts", len(plan), "attention", failures, flush=True)
        try:
            deliver(raw)
        except Exception:
            print("Publication not confirmed. No retry.", file=sys.stderr)
            return 2
        print("Publication accepted", day["created"], flush=True)
    return int(bool(failures))


def execute(root, manual=None):
    try:
        evidence.check_directory(root)
        directory = root / "rounds"
        directory.mkdir(mode=0o700, exist_ok=True)
        with evidence.locked(directory):
            ready(root)
            now = evidence.now_ms()
            if manual is not None:
                # Leave room to verify and deliver before the Central day changes.
                local = dt.datetime.fromtimestamp(now / 1000, CENTRAL)
                require((local.hour, local.minute) < (23, 49))
                require(manual == PLAN or (len(manual) == 1 and manual[0] in PLAN))
                return collect(root, directory, now, None, manual)
            permit = Path("/run/abbey-health-supervised")
            stamp = None
            if permit.exists():
                info = permit.lstat()
                require(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_mode & 0o022 == 0)
                stamp = info.st_mtime_ns // 1000000
            return collect(root, directory, now, window(now, stamp), PLAN)
    except BlockingIOError:
        print("Round or evidence busy. No retry.", file=sys.stderr)
        return 2
    except Exception:
        print("Round failed or blocked. Check window, scope, evidence and publication.", file=sys.stderr)
        return 2


def main(manual=None):
    def stop(*_):
        raise KeyboardInterrupt

    os.umask(0o077)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGALRM, stop)
    signal.alarm(590)
    try:
        return execute(Path.home() / ".local/state/abbey-health", manual)
    except KeyboardInterrupt:
        print("Round interrupted. Check evidence and publication before further action.", file=sys.stderr)
        return 130
    finally:
        signal.alarm(0)
