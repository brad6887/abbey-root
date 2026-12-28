"""Optional offline failed-unit export. Read one private JSON batch on stdin."""
from datetime import datetime, timezone
import json
import re
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from scripts.health_snapshot import require

COMMAND = ["systemctl", "--failed", "--no-legend", "--plain"]
SOURCE = "lab-check/failed_systemd_units"
MAX_BYTES = 262144


def measured(end, zone):
    """Ansible command end is target wall time without an offset."""
    require(type(end) is str and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?", end))
    wall = datetime.fromisoformat(end)
    local = wall.replace(tzinfo=zone)
    # Reject both the repeated and nonexistent local hour.
    require(local.utcoffset() == local.replace(fold=1).utcoffset())
    delta = local.astimezone(timezone.utc) - datetime(1970, 1, 1, tzinfo=timezone.utc)
    stamp = (delta.days * 86400 + delta.seconds) * 1000 + delta.microseconds // 1000
    require(stamp > 0)
    return stamp


def classify(result, zone):
    if result is None:
        return {"status": "missing_result"}
    require(type(result) is dict)
    for flag in ("unreachable", "skipped", "failed", "failed_when_result"):
        require(type(result.get(flag, False)) is bool)
    require(not (result.get("skipped") and result.get("unreachable")))
    if result.get("unreachable"):
        return {"status": "unreachable"}
    if result.get("skipped"):
        return {"status": "skipped"}
    failed = result.get("failed") or result.get("failed_when_result")
    require(failed or type(result.get("rc")) is int)
    if failed or result["rc"] != 0:
        failure = {"status": "command_failed"}
        if result.get("end") is not None:
            failure["at"] = measured(result["end"], zone)
        return failure
    require(result.get("cmd") == COMMAND)
    at = measured(result.get("end"), zone)
    lines = result.get("stdout_lines")
    require(type(lines) is list and len(lines) <= 9999)
    require(type(result.get("stdout")) is str and result["stdout"].splitlines() == lines)
    require(result.get("stderr") == "" and result.get("stderr_lines", []) == [])
    units = set()
    for line in lines:
        columns = line.split()
        require(len(columns) >= 4 and "." in columns[0] and columns[2] == "failed")
        require(columns[0] not in units)
        units.add(columns[0])
    return {"status": "observed", "at": at, "value": len(units)}


def export(batch):
    """Map expected private inventory keys to preassigned opaque evidence IDs."""
    require(type(batch) is dict and batch.keys() == {"expected", "results"})
    expected, rows = batch["expected"], batch["results"]
    require(type(expected) is dict and 1 <= len(expected) <= 64)
    require(type(rows) is list and len(rows) <= len(expected))
    records, zones = {}, {}
    for host, spec in expected.items():
        require(type(host) is str and 0 < len(host) <= 255)
        require(type(spec) is dict and spec.keys() == {"id", "zone"})
        key, zone = spec["id"], spec["zone"]
        require(type(key) is str and re.fullmatch(r"h[0-9]{4}", key) and key not in records)
        require(type(zone) is str and re.fullmatch(r"[A-Za-z0-9_+-]+(/[A-Za-z0-9_+-]+)*", zone))
        zones[host] = ZoneInfo(zone)
        records[key] = {"status": "absent"}
    for row in rows:
        require(type(row) is dict and set(row) in ({"host"}, {"host", "failed_systemd_units"}))
        host = row["host"]
        require(type(host) is str and host in expected)
        key = expected[host]["id"]
        require(records[key]["status"] == "absent")
        records[key] = classify(row.get("failed_systemd_units"), zones[host])
    return {"source": SOURCE, "check": "units", "records": records,
            "complete": all(r["status"] == "observed" for r in records.values())}


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def invalid_number(_):
    raise ValueError("Invalid JSON number")


def convert(raw):
    require(len(raw) <= MAX_BYTES)
    batch = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid_number)
    return json.dumps(export(batch), sort_keys=True, separators=(",", ":"))


if __name__ == "__main__":
    try:
        print(convert(sys.stdin.buffer.read(MAX_BYTES + 1)))
    except (ValueError, OverflowError, RecursionError, ZoneInfoNotFoundError, OSError):
        sys.exit("Invalid failed-unit evidence")
