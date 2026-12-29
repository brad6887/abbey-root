"""Run only inside the disposable network-less contributor test container."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import health_publish as publisher
import health_receive as receiver


def run(*args, **opts):
    return subprocess.run(args, check=True, timeout=10, **opts)


def wire(obj):
    return json.dumps(obj, separators=(",", ":")).encode()


def send(raw, accepted=False, command=publisher.COMMAND):
    before = installed.read_bytes() if installed.exists() else None
    prefix = ["runuser", "-u", "health-out", "--"]
    if accepted:
        result = run(*prefix, "python3", "-IB", "/fixture/health_publish.py", input=raw)
        assert result.returncode == 0 and json.loads(installed.read_bytes())["publication"] == json.loads(raw)
    else:
        proc = subprocess.run([*prefix, *publisher.SSH, command], input=raw, capture_output=True, timeout=10)
        assert proc.returncode != 0 and installed.read_bytes() == before


def stage(name):
    ipc = Path("/ipc")
    if not ipc.is_dir():
        return
    (ipc/name).touch()
    for _ in range(400):
        if (ipc/(name+".done")).exists():
            return
        time.sleep(.1)
    raise TimeoutError(name)


def start_reader(gid):
    import socket
    listener = socket.socket(socket.AF_UNIX)
    assert listener.fileno() == 3
    listener.bind("/ipc/report.sock")
    listener.listen(8)
    os.chown("/ipc/report.sock", int(sys.argv[2]), gid)
    os.chmod("/ipc/report.sock", 0o600)
    process = subprocess.Popen(["/usr/bin/node", "health_reader.mjs"], user=31003, group=gid,
                               extra_groups=[], pass_fds=(3,), env={"RECEIVER_UID": "31001"})
    listener.close()
    return process


def assemble_now(envelope):
    # A new fictional publication keeps every original row and operational deadline.
    revision = time.time_ns()//1000000
    envelope["revision"] = revision
    envelope["report"]["today"]["created"] = revision
    return envelope


def exercise(first, fresh, withdrawn):
    deadline = first["expires"]
    assemble_now(first)
    if Path("/ipc").is_dir():
        first["expires"] = min(first["expires"], time.time_ns()//1000000+45000)
    # Exercise the exact shared schema before transport and independently on receipt.
    run("/usr/bin/node", "health_validate.mjs", input=wire(["null",wire(first).decode()]),
        stdout=subprocess.DEVNULL)
    send(wire(first), True)
    print("Restricted publisher, SSH and first atomic install passed", flush=True)
    stage("accepted")
    send(wire(first))
    conflict = copy.deepcopy(first)
    conflict["report"]["today"]["systems"]["dev"]["value"] = 3
    send(wire(conflict))
    newer = copy.deepcopy(first)
    newer["expires"] = deadline
    assemble_now(newer)
    valid = wire(newer)
    send(valid, command="other")
    send(valid[:-9])
    send(b"x"*6145)
    send(b'{"version":1,'+valid[1:])
    for path, value in [
        ("publisher", "other"), ("report.source", "development"), ("report.schema", 2),
        ("report.today.cohort", 2), ("report.today.definition", 4),
        ("report.today.systems.other", {}), ("report.today.systems.dev.value", 3),
        ("report.today.edgeDns.value", "free text"), ("report.today.extra", {}),
        ("report.today.edgeDns.at", newer["revision"]+1),
        ("report.today.edgeDns.expires", newer["revision"]+1),
        ("expires", newer["revision"]), ("expires", newer["revision"]+86400001),
    ]:
        bad = copy.deepcopy(newer)
        fields = path.split(".")
        target = bad
        for part in fields[:-1]:
            target = target[part]
        target[fields[-1]] = value
        send(wire(bad))
    for file in [keys/"publisher", keys/"pinned", keys/"allowed"]:
        original = file.read_bytes()
        try:
            file.write_bytes((keys/"other").read_bytes() if file.name=="publisher" else
                             b"glass-onion "+(keys/"other.pub").read_bytes() if file.name=="pinned" else b"")
            send(valid)
        finally:
            file.write_bytes(original)
    print("Wrong key, pin, revocation, command, replay, conflict, malformed and stale input rejected", flush=True)
    stage("rejected")
    if Path("/ipc").is_dir():
        saved = installed.with_suffix(".saved")
        installed.rename(saved)
        stage("missing")
        installed.write_bytes(b"{}")
        os.chown(installed, 31001, int(sys.argv[1]))
        installed.chmod(0o640)
        stage("invalid")
        saved.replace(installed)
    send(wire(assemble_now(newer)), True)
    send(wire(first))
    # A short publication lifetime exercises withdrawal without changing any machine clock.
    assemble_now(newer)
    newer["expires"] = time.time_ns()//1000000+2000
    send(wire(newer), True)
    time.sleep(2.1)
    stage("expired")
    run("/usr/bin/node", "--input-type=module", "-e", """
      import {installed,summarizeDaily} from './daily.mjs'
      import {readFileSync} from 'node:fs'
      const data=installed(JSON.parse(readFileSync('/var/lib/abbey-health/installed.json')),Date.now())
      if(summarizeDaily(data,Date.now()).status!=='Stale')process.exit(1)
    """)
    restored = copy.deepcopy(first)
    restored["expires"] = deadline
    # Explicit withdrawal uses an all-missing assembly with a higher revision.
    send(wire(assemble_now(withdrawn)), True)
    stage("withdrawn")
    assemble_now(restored)
    send(wire(restored))
    send(wire(assemble_now(fresh)), True)
    stage("restored")
    print("Replacement, expiration, withdrawal and recovery passed", flush=True)


if __name__ == "__main__":
    if not Path("/.dockerenv").exists() or set(os.listdir("/sys/class/net")) != {"lo"}:
        sys.exit("Requires disposable isolated Docker network")
    os.chdir("/fixture")
    gid = int(sys.argv[1])
    keys = Path("/etc/abbey-health")
    keys.mkdir()
    installed = receiver.DEST/"installed.json"
    run("useradd", "-u", "31001", "-g", str(gid), "-p", "*", "-s", "/bin/sh", "health-in")
    run("useradd", "-u", "31002", "health-out")
    for name in ["publisher", "host", "other"]:
        run("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", keys/name)
    os.chown(keys/"publisher", 31002, -1)
    (keys/"pinned").write_bytes(b"glass-onion "+(keys/"host.pub").read_bytes())
    import grp
    public = " ".join((keys/"publisher.pub").read_text().split()[:2])
    play = Path("/tmp/receiver.json")
    play.write_text(json.dumps([dict(hosts="localhost", connection="local", gather_facts=False,
                                     roles=["health_receiver"], vars=dict(
                                         health_keys=[public], health_source="127.0.0.1",
                                         health_reader_group=grp.getgrgid(gid).gr_name,
                                         health_bundle="/fixture"))]))
    os.environ["ANSIBLE_ROLES_PATH"] = "/fixture"
    for args in [["--syntax-check"], [], []]:
        result = subprocess.run(["ansible-playbook", *args, play], timeout=45, capture_output=True)
        if result.returncode:
            sys.exit(result.stdout.decode()[-800:])
    assert b"changed=0" in result.stdout
    print("Receiver role syntax, installation and idempotence passed", flush=True)
    os.chdir("/opt/abbey-health")
    # Explicit first commissioning, never repeated by the role or receiver.
    with installed.open("xb") as state:
        state.write(b"null")
    os.chown(installed, 31001, gid)
    installed.chmod(0o640)
    config = keys/"sshd"
    config.write_text("""ListenAddress 127.0.0.1
HostKey /etc/abbey-health/host
AuthorizedKeysFile /etc/abbey-health/allowed
AllowUsers health-in
AuthenticationMethods publickey
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
PermitTTY no
PermitUserRC no
DisableForwarding yes
MaxSessions 1
LoginGraceTime 5
LogLevel ERROR
""")
    run("/usr/sbin/sshd", "-t", "-f", config)
    reader = start_reader(gid) if Path("/ipc").is_dir() else None
    server = subprocess.Popen(["/usr/sbin/sshd", "-D", "-e", "-f", config])
    try:
        time.sleep(.3)
        exercise(*json.load(sys.stdin))
    finally:
        if reader:
            reader.terminate()
            reader.wait(timeout=5)
        server.terminate()
        server.wait(timeout=5)
    candidate = json.loads(installed.read_bytes())["publication"]
    candidate["revision"] += 1
    candidate["report"]["today"]["created"] = candidate["revision"]
    send(wire(candidate))
    print("Receiver offline preserved installation", flush=True)
