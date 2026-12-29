"""Verify scoped evidence against a caller-held expectation after execution."""
from scripts.health_evidence import Expectation, FRESH_MS, locked, now_ms, read_private
from scripts.health_evidence import AVAIL, CHECK, DNS, DNS_SOURCE, PING_SOURCE, check_of, result_file
from scripts.health_snapshot import normalize, require
from scripts.health_units import SOURCE
from scripts.health_verified import preserve


def timestamp(value):
    require(type(value) is int and 0 < value < 2**53)
    return value


def validate_record(row, start, generated):
    require(type(row) is dict)
    status = row.get("status")
    fields = {"status"}
    if status in ("absent", "missing_result"):
        require(row.keys() == fields)
        return
    require(status in ("observed", "skipped", "unreachable", "command_failed"))
    fields.add("received")
    received = timestamp(row.get("received"))
    require(start <= received <= generated)
    if status == "observed":
        fields.add("value")
        require(type(row.get("value")) is int and 0 <= row["value"] <= 9999)
        require("at" in row)
    if "at" in row:
        require(status in ("observed", "command_failed"))
        fields.update(("at", "clock"))
        require(timestamp(row["at"]) <= received and row.get("clock") == "target_wall")
        if row["at"] < start:
            fields.add("before_start")
            require(row.get("before_start") is True)
    require(row.keys() == fields)


def validate_ping(row, start, generated):
    require(type(row) is dict)
    if row.get("status") in ("absent", "missing_result"):
        require(row.keys() == {"status"})
        return
    received = timestamp(row.get("received"))
    require(start <= received <= generated)
    if row.get("status") == "observed":
        require(timestamp(row.get("at")) == received and row.get("value") == "pong")
        require(row.keys() == {"status", "at", "received", "value"})
    else:
        require(row.get("status") in ("unreachable", "collection_failed", "skipped"))
        require(row.keys() == {"status", "received"})


def validate_report(report, token, start, now, exchange=None):
    require(type(report) is dict and report.keys() == {
        "schema", "source", "check", "run", "started", "generated",
        "expected", "records", "complete", "status"})
    require(type(report["schema"]) is int and report["schema"] == 1)
    ping = token.check == AVAIL
    source, check = (PING_SOURCE, AVAIL) if ping else (SOURCE, "units")
    if token.check == DNS:
        source, check = DNS_SOURCE, DNS
    require(report["source"] == source and report["check"] == check)
    require(report["run"] == token.run and timestamp(report["started"]) == start)
    require(report["expected"] == list(token.expected))
    generated = timestamp(report["generated"])
    require(start <= generated <= now)
    rows = report["records"]
    require(type(rows) is dict and sorted(rows) == list(token.expected))
    for row in rows.values():
        if token.check == DNS:
            from scripts.health_dns import project
            require(type(row) is dict and row == project(exchange, token))
            require(start <= timestamp(row.get("received")) <= generated)
            if row.get("status") == "observed":
                require(timestamp(row.get("at")) == row["received"])
        else:
            (validate_ping if ping else validate_record)(row, start, generated)
    complete = all(r["status"] == "observed" for r in rows.values())
    uncertain = any(r.get("before_start") for r in rows.values())
    status = "partial" if not complete else "clock_uncertain" if uncertain else "completed"
    require(report["complete"] is complete and report["status"] == status)
    if any(now - r["at"] >= FRESH_MS for r in rows.values() if "at" in r):
        return {"status": "stale"}
    if not complete or uncertain:
        return {"status": status, "checks": {
            key: "clock_uncertain" if row.get("before_start") else row["status"]
            for key, row in rows.items()}}
    return {"status": "verified", "records": rows}


def consume(directory, token, *, execution_rc=None, exchange=None):
    """Read-only by default. Only the launcher supplies its actual child exit status."""
    if not isinstance(token, Expectation):
        return {"status": "missing"}
    try:
        with locked(directory):
            require(check_of(directory) == token.check)
            now = now_ms()
            require(timestamp(token.issued) <= now)
            if now - token.issued >= FRESH_MS:
                return {"status": "stale"}
            intent = read_private(directory, "intent.json")
            require(type(intent) is dict and type(intent.get("schema")) is int)
            timestamp(intent.get("issued"))
            if intent == token.intent("pending"):
                return {"status": "missing"}
            if intent != token.intent("claimed"):
                return {"status": "superseded"}
            marker = read_private(directory, "run.json")
            require(type(marker) is dict)
            if marker.get("run") != token.run:
                return {"status": "interrupted"}
            start = timestamp(marker.get("started"))
            require(token.issued <= start <= now)
            require(type(marker.get("schema")) is int and marker == dict(
                schema=1, run=token.run, started=start, expected=list(token.expected),
                status="collecting"))
            report = read_private(directory, result_file(token.check))
            require(marker == read_private(directory, "run.json"))
            require(intent == read_private(directory, "intent.json"))
            if type(report) is dict and report.get("run") != token.run:
                return {"status": "interrupted"}
            result = validate_report(report, token, start, now, exchange)
            expected_rc = 0
            if token.check in (AVAIL, DNS) and result["status"] == "partial" and execution_rc is not None:
                # Only accept terminal, matching outcomes for negative evidence.
                outcome, = result["checks"].values()
                expected_rc = {"unreachable": 4, "collection_failed": 2}.get(outcome)
                if expected_rc is None:
                    return result
                result = {"status": "diagnostic", "records": report["records"]}
            if result["status"] in ("verified", "diagnostic") and execution_rc is not None:
                if type(execution_rc) is not int or execution_rc != expected_rc:
                    return {"status": "execution_failed"}
                verified = now_ms()
                require(verified >= now)
                if verified - token.issued >= FRESH_MS:
                    return {"status": "stale"}
                preserve(directory, token, result, intent, verified)
            return result
    except FileNotFoundError:
        return {"status": "interrupted"}
    except BlockingIOError:
        return {"status": "busy"}
    except (OSError, ValueError, RecursionError, OverflowError):
        return {"status": "invalid"}


def synthetic_day(directory, token, mapping):
    """Fixture-only v2 projection. Never fill in host, service or backup health."""
    result = consume(directory, token)
    observations = []
    if result["status"] == "verified" and token.check == CHECK:
        require(sorted(mapping) == list(token.expected))
        observations = [dict(system=mapping[key], check="units", at=row["at"], value=row["value"])
                        for key, row in result["records"].items()]
    return normalize(now_ms(), observations)
