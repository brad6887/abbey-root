"""Controller-only operator entry point. No implicit targets, retries or publication to clients."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import pwd
import re
import signal
import socket
import subprocess
import sys
import tempfile

import yaml

from scripts.health_consumer import consume
from scripts.health_evidence import AVAIL, CHECK, CHECKS, DNS, EDGE, load_mapping, now_ms
from scripts.health_verified import withdraw
from scripts.health_evidence import check_directory, enrollment, locked, prepare, scope_info, slot
from scripts.health_units import COMMAND, convert

ROOT = Path(__file__).resolve().parents[1]
PLAY = ROOT / "ansible/playbooks/lab-check.yml"
CALLBACKS = ROOT / "scripts/health_callbacks"
TASK = "Read failed systemd units"
TAG = "health_failed_units"
CONTROLLER = "rocky-ansible01"


class Rejected(Exception):
    """Only fixed operator messages may cross this boundary."""


def ensure(condition, reason):
    if not condition:
        raise Rejected(reason)


class Options(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "Target or check rejected. Specify one host and one approved check.\n")


def arguments(args):
    parser = Options(prog="abbey health", allow_abbrev=False)
    subs = parser.add_subparsers(dest="command", required=True)
    observe = subs.add_parser("observe", allow_abbrev=False, help="Verify one approved observation")
    observe.add_argument("--host", required=True, action="append", metavar="HOST")
    observe.add_argument("--check", required=True, action="append", choices=CHECKS)
    observe.add_argument("--preflight-only", action="store_true",
                         help="Check local prerequisites and selection without contacting the host")
    subs.add_parser("round", allow_abbrev=False, help="Run one controller-managed collection window")
    refresh = subs.add_parser("refresh", allow_abbrev=False, help="Observe again and publish the full report")
    refresh.add_argument("--all", action="count", default=0, help="All 15 approved checks, once each")
    refresh.add_argument("--host", action="append", default=[], metavar="HOST")
    refresh.add_argument("--check", action="append", default=[], choices=CHECKS)
    if args == ["help"]:
        parser.print_help()
        parser.exit()
    opts = parser.parse_args(args)
    if opts.command == "refresh":
        from scripts import health_round
        try:
            plan = health_round.selection(opts.all, opts.host, opts.check)
        except ValueError:
            parser.error("invalid refresh")
        sys.exit(health_round.main(plan))
    if opts.command == "round":
        from scripts import health_round
        sys.exit(health_round.main())
    if len(opts.host) != 1 or len(opts.check) != 1:
        parser.error("duplicate")
    return opts.host[0], opts.preflight_only, opts.check[0]


def select(host):
    reason = "Target selection rejected"
    ensure(re.fullmatch(r"[a-z][a-z0-9-]{0,62}", host) and
           host not in {"all", "ungrouped", "localhost"}, reason)
    allowed = enrollment()
    ensure(host in allowed, reason)
    groups = load_mapping(ROOT / "ansible/inventory/hosts.yml")["all"]["children"]
    ensure(host not in groups, reason)
    # Enrollment groups can repeat an alias with no connection attributes.
    matches = [group["hosts"][host] for group in groups.values()
               if host in group.get("hosts", {}) and group["hosts"][host]]
    fields = {"ansible_host", "ansible_user"}
    if host == CONTROLLER:
        fields.add("ansible_connection")
    ensure(len(matches) == 1 and set(matches[0]) == fields, reason)
    connection = matches[0]
    ensure(re.fullmatch(r"[a-z_][a-z0-9_-]*", connection["ansible_user"]), reason)
    address = ipaddress.ip_address(connection["ansible_host"])
    ensure(address.is_private and not address.is_loopback and not address.is_link_local
           and not address.is_unspecified, reason)
    if host == CONTROLLER:
        ensure(connection["ansible_connection"] == "local" and
               socket.gethostname().split(".")[0] == host and
               os.geteuid() != 0 and pwd.getpwuid(os.geteuid()).pw_name == connection["ansible_user"],
               reason)
        # Local Ansible runs as the launching account. Never pass SSH overrides.
        connection = {"ansible_connection": "local"}
    else:
        connection = dict(connection, ansible_connection="ssh")
    scope = {host: allowed[host]}
    convert(json.dumps(dict(expected=scope, results=[])).encode())
    return scope, dict(connection, ansible_python_interpreter="/usr/bin/python3")


def play_for(check):
    ensure(check in (CHECK, AVAIL), "Check rejected")
    return PLAY.with_name("health-availability.yml") if check == AVAIL else PLAY


def check_play(check=CHECK):
    if check == AVAIL:
        task = {"name": "Verify authenticated response", "ansible.builtin.ping": {},
                "register": "abbey_availability", "tags": ["health_availability"]}
        expected = [{"name": "Verify Abbey controller communication", "hosts": "all",
                     "gather_facts": False, "become": False, "tasks": [task]}]
        actual = load_mapping(play_for(check))
        ensure(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True),
               "Availability task rejected")
        return task["name"], task["tags"][0], 1
    plays = load_mapping(PLAY)
    ensure(all(set(p) == {"name", "hosts", "gather_facts", "become", "tasks"}
               and p["hosts"] == "all" and p["become"] is False for p in plays)
           and plays[0]["name"] == "Check Abbey Root lab health", "Play scope rejected")
    tagged = [(i, t) for i, play in enumerate(plays) for t in play["tasks"] if "tags" in t]
    ensure(tagged == [(0, {"name": TASK, "ansible.builtin.command": {"argv": COMMAND},
                          "register": "failed_systemd_units", "tags": [TAG],
                          "changed_when": False, "failed_when": False})], "Task selection rejected")
    return TASK, TAG, 3


def invoke(args, env, folder):
    with subprocess.Popen(args, cwd=folder, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          start_new_session=True) as proc:
        try:
            out, err = proc.communicate(timeout=60)
        except BaseException:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            raise
    return proc.returncode, out.decode(errors="replace"), bool(err)


PROBE = """
import sys
from pathlib import Path
from ansible import constants as c
from ansible.plugins.loader import callback_loader
from ansible.release import __version__
cb = callback_loader.get('abbey_units')
if not (tuple(__version__.split('.')[:2]) in (('2','16'), ('2','18'))
        and c.HOST_KEY_CHECKING and c.DEFAULT_STDOUT_CALLBACK == 'default'
        and c.CALLBACKS_ENABLED == ['abbey_units']
        and Path(c.CONFIG_FILE).resolve() == Path(sys.argv[1])
        and cb.CALLBACK_NEEDS_ENABLED and cb.CALLBACK_TYPE == 'aggregate'
        and Path(cb._original_path).resolve() == Path(sys.argv[2])):
    sys.exit(1)
"""


def preflight(folder, host, connection, check=CHECK):
    task, tag, plays = check_play(check)
    inventory = folder / "single.yml"
    inventory.write_text(yaml.safe_dump({"all": {"hosts": {host: connection}}}))
    cfg = folder / "isolated.cfg"
    cfg.write_text("[defaults]\nstdout_callback=default\nhost_key_checking=True\n"
                   "retry_files_enabled=False\n[privilege_escalation]\nbecome=False\n")
    env = dict(HOME=str(Path.home()), PATH="/usr/bin:/bin", LANG="C.UTF-8",
               PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE="1", ANSIBLE_CONFIG=str(cfg),
               ANSIBLE_HOST_KEY_CHECKING="True", ANSIBLE_SSH_RETRIES="0", ANSIBLE_PIPELINING="True",
               ANSIBLE_SSH_ARGS="-F /dev/null -o BatchMode=yes -o StrictHostKeyChecking=yes "
               "-o UpdateHostKeys=no -o ControlMaster=no -o ControlPath=none "
               "-o ConnectTimeout=8 -o ConnectionAttempts=1",
               ANSIBLE_NOCOLOR="1", ANSIBLE_CALLBACK_PLUGINS=str(CALLBACKS),
               ANSIBLE_CALLBACKS_ENABLED="abbey_units")
    if os.environ.get("SSH_AUTH_SOCK"):
        env["SSH_AUTH_SOCK"] = os.environ["SSH_AUTH_SOCK"]
    rc, _, err = invoke([sys.executable, "-c", PROBE, str(cfg),
                         str(CALLBACKS/"abbey_units.py")], env, folder)
    ensure(not rc and not err, "Ansible configuration or callback unavailable")
    cmd = [sys.executable, "-m", "ansible.cli.playbook", "-i", str(inventory),
           "--limit", host, "--tags", tag, "--skip-tags", "always", str(play_for(check))]
    rc, output, err = invoke(cmd+["--list-hosts"], env, folder)
    hosts = re.findall(r"hosts \((\d+)\):\s+(\S+)", output)
    ensure(not rc and not err and hosts == [("1", host)]*plays, "Effective target rejected")
    rc, output, err = invoke(cmd+["--list-tasks"], env, folder)
    tasks = [s.strip() for s in output.splitlines() if "TAGS:" in s and "play #" not in s]
    ensure(not rc and not err and tasks == [task+"\tTAGS: ["+tag+"]"], "Effective tasks rejected")
    return cmd, env


def summary(result, rc, check=CHECK, local=False):
    if check == AVAIL:
        status = result["status"]
        if status == "verified" and rc == 0:
            print("Execution: Verified\nCoverage: Complete\nEvidence: Current")
            print("Result: Local check passed" if local else "Result: Reachable")
            return 0
        if status == "diagnostic":
            outcome = next(iter(result["records"].values()))["status"]
            print("Execution: Verified attempt\nResult: " + (
                "Unreachable from controller" if outcome == "unreachable" and not local else "Collection failure"))
        else:
            print("Execution: Unverified\nResult: No verified availability response")
        return 1
    status = result["status"]
    if status == "partial":
        status = next(iter(result["checks"].values()))
    if status == "verified" and rc == 0:
        count = next(iter(result["records"].values()))["value"]
        print("Execution: Verified\nCoverage: Complete\nEvidence: Current")
        label = "unit" if count == 1 else "units"
        print(f"Result: {count} failed {label}" + (" (attention required)" if count else ""))
        return 0
    messages = {"command_failed": "Observation command failed", "unreachable": "Host unreachable",
                "skipped": "Observation skipped", "missing_result": "Missing task result",
                "absent": "Incomplete inventory coverage", "missing": "No new evidence",
                "busy": "Evidence busy", "clock_uncertain": "Clock uncertain",
                "stale": "Evidence expired", "interrupted": "Interrupted or unpublished",
                "superseded": "Execution identity superseded", "execution_failed": "Ansible execution failed",
                "verified": "Ansible execution failed"}
    print("Execution: Unverified\nResult: " + messages.get(status, "Evidence verification failed"))
    return 1


def observe_dns(connection, state, scope, dry):
    from scripts import health_dns
    from scripts.health_callbacks.abbey_units import Handoff

    ensure(os.geteuid() != 0 and health_dns.endpoint()[0] == connection["ansible_host"],
           "DNS inventory or account rejected")
    ensure(scope_info(state)[0] == scope, "Conflicting protected scope")
    if dry:
        # Check local socket capability without connecting or sending.
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM):
            pass
        print("Preflight passed. No observation attempted.")
        return 0
    token = prepare(state, selected=scope)
    ensure(token.check == DNS and token.expected == (EDGE,), "Execution scope changed")
    batch = Handoff(state, run=token.run)
    try:
        exchange = health_dns.probe(token, connection["ansible_host"])
        batch.accept_dns(exchange, token)
    except (OSError, ValueError):
        print("Execution: Unverified\nResult: DNS collection failure")
        return 1
    batch.finish(now_ms())
    rc = 4 if exchange.timeout or exchange.elapsed > health_dns.TIMEOUT else 0
    result = consume(state, token, execution_rc=rc, exchange=exchange)
    if result["status"] == "verified":
        healthy = result["records"][EDGE]["value"] == "healthy"
        print("Execution: Verified\nCoverage: Complete\nEvidence: Current")
        print("Result: Healthy" if healthy else "Result: Failed authoritative answer")
        return 0 if healthy else 1
    if result["status"] == "diagnostic":
        print("Execution: Verified attempt\nResult: Unreachable from controller")
    else:
        print("Execution: Unverified\nResult: DNS collection failure")
    return 1


def observe(host, dry, check=CHECK):
    ensure(socket.gethostname().split(".")[0] == CONTROLLER, "Approved Rocky controller required")
    scope, connection = select(host)
    if check == DNS:
        from scripts.health_dns import HOST
        ensure(host == HOST and scope[host]["id"] == EDGE, "DNS target rejected")
    root = Path.home()/".local/state/abbey-health"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    system = scope[host]["id"]
    state = slot(root, system, check)
    guard = state/"observe"
    for path in (state, guard):
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        check_directory(path)
    print(f"Abbey Health Observation\nHost: {host}\nCheck: {check}", flush=True)
    with locked(root), locked(guard), tempfile.TemporaryDirectory(dir=guard) as tmp:
        if not dry:
            withdraw(state)
        if check == DNS:
            return observe_dns(connection, state, scope, dry)
        play = play_for(check)
        before = play.read_bytes()
        cmd, env = preflight(Path(tmp), host, connection, check)
        ensure(before == play.read_bytes(), "Playbook changed during preflight")
        ensure(scope_info(state)[0] == scope, "Conflicting protected scope")
        if dry:
            print("Preflight passed. No observation attempted.")
            return 0
        token = prepare(state, selected=scope)
        ensure(token.check == check and token.expected == (scope[host]["id"],), "Execution scope changed")
        env["ABBEY_HEALTH_SYSTEM"] = system
        env["ABBEY_HEALTH_CHECK"] = check
        env["ABBEY_HEALTH_RUN"] = token.run
        rc, _, _ = invoke(cmd, env, Path(tmp))
        if rc < 0:
            raise KeyboardInterrupt
        return summary(consume(state, token, execution_rc=rc), rc, check, host == CONTROLLER)


def main():
    host, dry, check = arguments(sys.argv[1:])
    os.umask(0o077)
    try:
        return observe(host, dry, check)
    except Rejected as exc:
        print(str(exc), file=sys.stderr)
    except BlockingIOError:
        print("Observation active or evidence locked", file=sys.stderr)
    except (KeyboardInterrupt, subprocess.TimeoutExpired):
        print("Observation interrupted or timed out", file=sys.stderr)
        return 130
    except Exception:
        print("Configuration, storage or evidence failure", file=sys.stderr)
    return 1


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    signal.signal(signal.SIGHUP, signal.default_int_handler)
    sys.exit(main())
