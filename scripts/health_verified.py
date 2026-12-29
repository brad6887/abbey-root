"""Private, independently retained observations. No launch or reconstruction of an expectation."""
import re
import uuid
from zoneinfo import ZoneInfoNotFoundError

from scripts.health_evidence import (CHECK, FRESH_MS, check_directory, locked, now_ms,
                                     publish, read_private, scope_info, slot)
from scripts.health_evidence import AVAIL, DNS, check_of
from scripts.health_snapshot import require

FILE = "verified.json"


def withdraw(directory):
    """Called under the observation guard before a new collection attempt."""
    with locked(directory):
        # Revoke the old claim first. An interruption between unlinks cannot revive it.
        (directory / "intent.json").unlink(missing_ok=True)
        (directory / FILE).unlink(missing_ok=True)


def _validate(item, intent, now, check=CHECK):
    fields = {"schema", "run", "system", "check", "issued", "at", "verified", "value", "complete"}
    if check in (AVAIL, DNS):
        fields.add("received")
    require(type(item) is dict and item.keys() == fields and item["check"] == check)
    require(type(item["schema"]) is int and item["schema"] == (2 if check in (AVAIL, DNS) else 1))
    require(type(item["system"]) is str and re.fullmatch(r"h[0-9]{4}", item["system"]))
    require(type(item["run"]) is str and str(uuid.UUID(item["run"], version=4)) == item["run"])
    if check in (AVAIL, DNS):
        measured = ("healthy", "failed") if check == DNS else ("pong",)
        diagnostics = ("unreachable",) if check == DNS else ("unreachable", "collection_failed")
        require(item["value"] in measured + diagnostics)
        success = item["value"] in measured
        require(item["complete"] is success)
        require(type(item["received"]) is int)
        if success:
            require(type(item["at"]) is int and item["at"] == item["received"])
        else:
            require(item["at"] is None)
        event = item["received"]
    else:
        require(item["complete"] is True)
        require(type(item["value"]) is int and 0 <= item["value"] <= 9999)
        event = item["at"]
    for stamp in (item["issued"], event, item["verified"]):
        require(type(stamp) is int and 0 < stamp < 2**53)
    require(item["issued"] <= event <= item["verified"] <= now)
    require(item["verified"] - item["issued"] < FRESH_MS)
    require(type(intent) is dict and intent.keys() == {
        "schema", "run", "issued", "expected", "scope", "state"})
    require(type(intent.get("schema")) is int and
            type(intent.get("issued")) is int and intent.get("schema") == 1 and
            intent.get("state") == "claimed" and intent.get("run") == item["run"] and
            intent.get("issued") == item["issued"] and intent.get("expected") == [item["system"]])


def preserve(directory, token, result, intent, verified):
    """Consumer only, under its evidence lock after successful execution and verification."""
    require(len(token.expected) == 1 and token.check == check_of(directory))
    diagnostic = result["status"] == "diagnostic"
    require((diagnostic and token.check in (AVAIL, DNS)) or result["status"] == "verified")
    system, = token.expected
    require(list(result["records"]) == [system])
    row = result["records"][system]
    item = dict(schema=1, run=token.run, system=system, check=token.check,
                issued=token.issued, at=row.get("at"), verified=verified,
                value=row["status"] if diagnostic else row["value"], complete=not diagnostic)
    if token.check in (AVAIL, DNS):
        item.update(schema=2, received=row["received"])
    _validate(item, intent, verified, token.check)
    require(scope_info(directory)[2] == token.scope)
    # One publication per attempt. Never refresh an existing verification.
    try:
        (directory / FILE).lstat()
    except FileNotFoundError:
        publish(directory, item, FILE)
    else:
        raise ValueError("Existing observation")


def retained(root, systems, check=CHECK):
    """Read only caller-selected roster slots, never the legacy root artifact."""
    keys = tuple(systems)
    require(len(keys) <= 64 and len(set(keys)) == len(keys))
    try:
        check_directory(root)
    except FileNotFoundError:
        return []
    except (OSError, ValueError):
        return [{"status": "invalid"}]
    return [current(slot(root, key, check), include_expired=True) for key in keys]


def current(directory, *, include_expired=False):
    """Read only the committed handoff. Never derive success from callback files."""
    try:
        check_directory(directory)
        with locked(directory / "observe"), locked(directory):
            item = read_private(directory, FILE)
            intent = read_private(directory, "intent.json")
            now = now_ms()
            check = check_of(directory)
            _validate(item, intent, now, check)
            _, report, digest = scope_info(directory)
            require(intent.get("scope") == digest and list(report["records"]) == [item["system"]])
            # Legacy diagnostic reads must not bypass a newer keyed withdrawal.
            if not directory.name.startswith("v1-"):
                try:
                    slot(directory, item["system"]).lstat()
                except FileNotFoundError:
                    pass
                else:
                    return {"status": "missing"}
            event = item.get("received", item["at"])
            if now - item["issued"] >= FRESH_MS or now - event >= FRESH_MS:
                if include_expired:
                    expired = {"system": item["system"], "at": event}
                    if check in (AVAIL, DNS):
                        expired["check"] = check
                    return {"status": "stale", "expired": expired}
                return {"status": "stale"}
            if not item["complete"]:
                return {"status": "diagnostic", "attempt": item}
            return {"status": "verified", "observation": item}
    except FileNotFoundError:
        return {"status": "missing"}
    except BlockingIOError:
        return {"status": "busy"}
    except (OSError, ValueError, RecursionError, OverflowError, ZoneInfoNotFoundError):
        return {"status": "invalid"}
