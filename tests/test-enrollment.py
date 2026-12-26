"""Run on an Ansible controller. Only isolated local fixtures execute tasks."""
import base64
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
ANSIBLE = ROOT / "ansible"
LINUX = set("ubuntu-dev01 rocky-ansible01 ai-worker01 edge01 sensor01 sites01".split())
ORDER = "sensor01 sites01 ai-worker01 ubuntu-dev01 edge01".split()
SSH = "ssh_trust_members"
GIT = "git_sync_targets"


def run(directory, *args, reject=None):
    result = subprocess.run(
        ["ansible-playbook", *args], cwd=directory, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        env=dict(os.environ, ANSIBLE_CONFIG=str(directory / "ansible.cfg")),
    )
    if reject:
        assert result.returncode and reject in result.stdout, (args, reject, result.stdout[-650:])
    else:
        assert result.returncode == 0, (args, result.returncode)
    return result.stdout


def targets(tmp):
    # Use real playbooks with inventory names only. No connection or Vault needed.
    data = yaml.safe_load((ANSIBLE / "inventory/hosts.yml").read_text())
    groups = data["all"]["children"]
    assert list(groups["patch_targets"]["hosts"]) == ORDER
    patch = (ROOT / "tools/abbey-ansible-patch").read_text()
    assert patch.split("PATCH_HOSTS=(", 1)[1].split(")", 1)[0].split() == ORDER
    assert set(groups["portals"]["hosts"]) == {"glass-onion"}
    groups["new_devices"] = {"hosts": {"future-device": {}}}
    inventory = tmp / "scope.yml"
    inventory.write_text(yaml.safe_dump(data))
    visible = LINUX | {"glass-onion", "future-device"}
    docker = {"ubuntu-dev01", "ai-worker01"}
    app = {"ubuntu-dev01"}
    git = LINUX | {"mac-workstation"}
    local = {"localhost"}
    expected = {
        "site": [LINUX, docker, app, app, app, {"sites01"}],
        "common": [LINUX], "docker": [docker], "sensors": [{"sensor01"}],
        "portal": [{"glass-onion"}],
        "commute": [{"glass-onion"}],
        "kiosk": [{"glass-onion"}],
        "display": [{"glass-onion"}],
        "static-sites": [{"sites01"}], "umami": [app],
        "ssh-sync": [local, LINUX, LINUX], "ssh-audit": [local, LINUX, LINUX],
        "git-sync": [local, git], "git-audit": [local, git],
        "patch-preflight": [set(ORDER)], "facts": [visible],
        "lab-check": [visible] * 3, "system-sleep": [visible],
        # Legacy exception pending retirement. Only portals are excluded.
        "update": [LINUX | {"future-device"}],
    }
    for name, plays in expected.items():
        args = ["-i", str(inventory)]
        if name.startswith("git-"):
            args += ["-i", str(ANSIBLE / "inventory/workstations.yml")]
        output = run(ANSIBLE, *args, f"playbooks/{name}.yml", "--list-hosts")
        blocks = re.findall(r"hosts \(\d+\):\n((?:      \S+\n)+)", output)
        assert [set(block.split()) for block in blocks] == plays, name
    sleep = yaml.safe_load((ANSIBLE / "playbooks/system-sleep.yml").read_text())
    assert sleep[0]["tasks"][0]["when"] == "disable_system_sleep | default(false) | bool"
    assert yaml.safe_load((ANSIBLE / "inventory/host_vars/glass-onion/main.yml").read_text())["disable_system_sleep"]
    print("PASS enrollment, visibility, platform plays, patch order and sleep opt-in")


def trust(tmp):
    # Redirect every node home to the fixture. No real credentials or user files.
    plays = tmp / "playbooks"
    shutil.copytree(ANSIBLE / "playbooks", plays)
    for file in plays.rglob("*.yml"):
        file.write_text(file.read_text().replace("/home/{{ admin_user }}", "{{ fixture_home }}"))
    (tmp / "ansible.cfg").write_text("[defaults]\ninventory=fixture.yml\nroles_path=roles\nretry_files_enabled=False\n")
    role = tmp / "roles/git_config/tasks"
    role.mkdir(parents=True)
    (role / "main.yml").write_text(
        "- assert:\n    that: inventory_hostname in groups.git_sync_targets\n"
    )
    members = {"one": {}, "two": {}}
    groups = {SSH: {"hosts": members}, GIT: {"hosts": members}}
    inventory = {"all": {"vars": {"ansible_connection": "local", "abbey_git_repositories": [],
                                   "fixture_home": str(tmp) + "/{{ inventory_hostname }}"},
                         "hosts": {"glass-onion": {}, "future-device": {}}, "children": groups}}

    def save():
        (tmp / "fixture.yml").write_text(yaml.safe_dump(inventory))

    save()
    run(tmp, "playbooks/git-sync.yml", "-e", "abbey_git_targets=one")
    run(tmp, "playbooks/git-sync.yml")
    keys = []
    for i, host in enumerate(members):
        directory = tmp / host / ".ssh"
        directory.mkdir(parents=True)
        blob = b"\x00\x00\x00\x0bssh-ed25519\x00\x00\x00 " + bytes([i]) * 32
        keys.append("ssh-ed25519 " + base64.b64encode(blob).decode() + " " + host)
        (directory / "id_ed25519.pub").write_text(keys[-1] + "\n")
    auth = tmp / "one/.ssh/authorized_keys"
    auth.write_text("# unmanaged\n")
    sync = "playbooks/ssh-sync.yml"
    limit = ["-e", "abbey_ssh_targets=one"]
    run(tmp, sync, *limit)
    original = auth.read_text()
    assert original.startswith("# unmanaged\n") and all(k in original for k in keys)
    assert not (tmp / "two/.ssh/authorized_keys").exists()
    repeat = run(tmp, sync, *limit)
    assert re.search(r"one\s+: ok=\d+\s+changed=0", repeat)
    assert auth.read_text() == original
    run(tmp, "playbooks/ssh-audit.yml", *limit)
    run(tmp, sync)
    assert (tmp / "two/.ssh/authorized_keys").read_text() == original.split("\n", 1)[1]
    assert auth.read_text() == original
    for kind, group in [("git", GIT), ("ssh", SSH)]:
        for dest in ["glass-onion", "future-device", "all", "unknown"]:
            run(tmp, f"playbooks/{kind}-sync.yml", "-e", f"abbey_{kind}_targets={dest}",
                reject="entirely enrolled in " + group)
        run(tmp, f"playbooks/{kind}-sync.yml", "-e", f"abbey_{kind}_targets=glass-onion",
            "--limit", "glass-onion", reject="All destinations must belong")
    run(tmp, sync, "--limit", "one", reject="Missing validated SSH key")
    key = tmp / "two/.ssh/id_ed25519.pub"
    for invalid in ["", "invalid", "\n".join(keys)]:
        key.write_text(invalid)
        run(tmp, sync, *limit, reject="Expected one ED25519")
    key.unlink()
    run(tmp, sync, *limit, reject="file not found")
    groups[SSH] = {"hosts": {"unprovisioned": {}}}
    save()
    run(tmp, sync, *limit, reject="entirely enrolled in " + SSH)
    for invalid_group in [{"hosts": {}}, None]:
        if invalid_group is None:
            del groups[SSH]
        else:
            groups[SSH] = invalid_group
        save()
        run(tmp, sync, reject="entirely enrolled in " + SSH)
    assert auth.read_text() == original
    assert not (tmp / "glass-onion").exists() and not (tmp / "future-device").exists()
    print("PASS limited trust, unmanaged entries, rejected destinations and incomplete keys")


with tempfile.TemporaryDirectory() as root:
    targets(Path(root))
    trust(Path(root))
