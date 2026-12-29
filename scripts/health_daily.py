"""Assemble private handoffs into a bounded report. No collection or delivery."""
import json
from pathlib import Path

import yaml

from scripts import health_verified
from scripts.health_evidence import AVAIL, CHECK, DNS, EDGE, FRESH_MS, enrollment, now_ms
from scripts.health_snapshot import require

ROOT = Path(__file__).resolve().parents[1]
# Inventory references, reserved report IDs and public aliases. Never enrollment.
ROSTER = (
    ("ubuntu-dev01", "h0001", "dev"),
    ("ai-worker01", "h0002", "ai"),
    ("rocky-ansible01", "h0003", "automation"),
    ("edge01", EDGE, "edge"),
    ("sensor01", "h0005", "sensor"),
    ("sites01", "h0006", "sites"),
    ("glass-onion", "h0007", "display"),
)


def roster():
    groups = yaml.safe_load((ROOT/"ansible/inventory/hosts.yml").read_text())["all"]["children"]
    enrolled = enrollment()
    hosts = {name for group in groups.values() for name, attrs in group.get("hosts", {}).items()
             if attrs and "ansible_host" in attrs}
    require(all(len(set(column)) == 7 for column in zip(*ROSTER)))
    mapping = {name: key for name, key, _ in ROSTER}
    require(mapping.keys() == hosts)
    require(all(mapping.get(name) == spec["id"] for name, spec in enrolled.items()))
    return {key: alias for _, key, alias in ROSTER}, {spec["id"] for spec in enrolled.values()}


def _assemble(results, created, *, development=False, availability=None, dns=None):
    aliases, allowed = roster()
    rows = {alias: {"status": "missing"} for alias in aliases.values()}
    runs, seen = set(), set()
    for result in results:
        status = result["status"]
        if status in ("missing", "invalid", "busy"):
            continue
        require(status in ("verified", "stale"))
        item = result["observation"] if status == "verified" else result["expired"]
        key = item["system"]
        require(key in aliases and (development or key in allowed) and key not in seen)
        seen.add(key)
        alias = aliases[key]
        at = item["at"]
        require(0 < at <= created)
        if status == "stale":
            rows[alias] = dict(status="stale", at=at)
            continue
        require(item["run"] not in runs and item["check"] == CHECK and item["complete"] is True)
        runs.add(item["run"])
        require(item["issued"] <= at <= item["verified"] <= created)
        expires = min(item["issued"], at) + FRESH_MS
        rows[alias] = (dict(status="verified", at=at, value=item["value"], expires=expires)
                       if created < expires else dict(status="stale", at=at))
    day = dict(created=created, cohort=1, definition=1, systems=rows)
    if availability is not None:
        day.update(definition=2, availability=_timed(availability, aliases, allowed, runs, created, AVAIL))
    if dns is not None:
        require(availability is not None and aliases[EDGE] == "edge")
        day.update(definition=3, edgeDns=_timed([dns], aliases, allowed, runs, created, DNS)["edge"])
    report = dict(schema=3, source="development" if development else "verified-handoff", today=day)
    require(len(json.dumps(report, separators=(",", ":")).encode()) <= 4096)
    return report


def _timed(results, aliases, allowed, runs, created, check):
    rows = {alias: {"status": "missing"} for alias in aliases.values()}
    for result in results:
        status = result["status"]
        if status in ("missing", "invalid", "busy"):
            continue
        fields = {"stale": "expired", "verified": "observation", "diagnostic": "attempt"}
        require(status in fields)
        item = result[fields[status]]
        key = item["system"]
        require(key in allowed and item["check"] == check and (check != DNS or key == EDGE))
        alias = aliases[key]
        require(rows[alias]["status"] == "missing")
        event = item["at"] if status == "stale" else item["received"]
        require(0 < event <= created)
        rows[alias] = dict(status="stale", at=event)
        if status == "stale":
            continue
        require(item["run"] not in runs and item["issued"] <= event <= item["verified"] <= created)
        runs.add(item["run"])
        if status == "verified":
            require(item["complete"] is True and item["at"] == event)
            if check == DNS:
                value = item["value"]
                require(value in ("healthy", "failed"))
            else:
                require(item["value"] == "pong")
                value = "local" if alias == "automation" else "reachable"
        else:
            require(item["complete"] is False and item["at"] is None)
            value = item["value"]
            require(value in ("unreachable", "collection_failed"))
            if check == DNS:
                require(value == "unreachable")
            if alias == "automation":
                value = "collection_failed"
        expires = item["issued"] + FRESH_MS
        if created < expires:
            rows[alias] = dict(status=status, at=event, expires=expires, value=value)
    return rows


def assemble(directory):
    """Read approved enrollments only. Never discover evidence by scanning files."""
    _, allowed = roster()
    results = health_verified.retained(directory, sorted(allowed))
    availability = health_verified.retained(directory, sorted(allowed), AVAIL)
    dns = {"status": "missing"}
    if EDGE in allowed:
        retained = health_verified.retained(directory, [EDGE], DNS)
        if retained:
            dns, = retained
    return _assemble(results, now_ms(), availability=availability, dns=dns)


def withdrawal(created):
    """A complete roster with no current claims. Never read or clear observation state."""
    return _assemble([], created, availability=[], dns={"status": "missing"})


if __name__ == "__main__":
    # Only the protected evidence owner assembles. Pass stdout to the restricted publisher.
    import sys
    from scripts.health_publish import encode

    if sys.argv[1:] not in ([], ["--withdraw"]) or sys.stdout.isatty():
        sys.exit("Expected a protected publication pipe")
    report = withdrawal(now_ms()) if sys.argv[1:] else assemble(Path.home()/".local/state/abbey-health")
    sys.stdout.buffer.write(encode(report))
