"""Assemble one private handoff into a bounded report. No collection or delivery."""
import json
from pathlib import Path

import yaml

from scripts import health_verified
from scripts.health_evidence import FRESH_MS, now_ms
from scripts.health_snapshot import require

ROOT = Path(__file__).resolve().parents[1]
# Inventory references, reserved report IDs and public aliases. Never enrollment.
ROSTER = (
    ("ubuntu-dev01", "h0001", "dev"),
    ("ai-worker01", "h0002", "ai"),
    ("rocky-ansible01", "h0003", "automation"),
    ("edge01", "h0004", "edge"),
    ("sensor01", "h0005", "sensor"),
    ("sites01", "h0006", "sites"),
    ("glass-onion", "h0007", "display"),
)


def roster():
    groups = yaml.safe_load((ROOT/"ansible/inventory/hosts.yml").read_text())["all"]["children"]
    enrolled = yaml.safe_load((ROOT/"config/health.yml").read_text())
    hosts = {name for group in groups.values() for name, attrs in group.get("hosts", {}).items()
             if attrs and "ansible_host" in attrs}
    require(all(len(set(column)) == 7 for column in zip(*ROSTER)))
    mapping = {name: key for name, key, _ in ROSTER}
    require(mapping.keys() == hosts)
    require(all(mapping.get(name) == spec["id"] for name, spec in enrolled.items()))
    return {key: alias for _, key, alias in ROSTER}, {spec["id"] for spec in enrolled.values()}


def _assemble(results, created, *, development=False):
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
        require(item["run"] not in runs and item["check"] == "failed-units" and item["complete"] is True)
        runs.add(item["run"])
        require(item["issued"] <= at <= item["verified"] <= created)
        expires = min(item["issued"], at) + FRESH_MS
        rows[alias] = (dict(status="verified", at=at, value=item["value"], expires=expires)
                       if created < expires else dict(status="stale", at=at))
    day = dict(created=created, cohort=1, definition=1, systems=rows)
    report = dict(schema=3, source="development" if development else "verified-handoff", today=day)
    require(len(json.dumps(report, separators=(",", ":")).encode()) <= 4096)
    return report


def assemble(directory):
    """Trusted local API. Only the controller's current single target is supported."""
    result = health_verified.current(directory, include_expired=True)
    return _assemble([result], now_ms())
