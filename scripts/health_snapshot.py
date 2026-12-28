"""Offline preview export. No inventory, diagnostics, credentials or network."""
import argparse
import json
import os
from pathlib import Path
import stat
import tempfile
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

CENTRAL = ZoneInfo("America/Chicago")
DIRECTORY = Path.home() / ".local/state/glass-onion-health"
# Version 2 is a fixed synthetic cohort, never inventory names.
SCOPE = {"screen": ("web", "release"), "library": ("index",),
         "files": ("sync",), "vault": ("copy",)}
SERVICE = ("ok", "degraded", "failed")
STATES = {"host": ("online", "offline"),
          "copy": ("verified", "overdue", "missing", "unverified", "failed"),
          "release": ("current", "concern")}


def require(condition):
    if not condition:
        raise ValueError("Invalid observation")


def normalize(created, observations):
    """Preserve the original clock for each system/check pair."""
    require(type(created) is int and 0 < created < 2**53)
    systems = {}
    for item in observations:
        require(type(item) is dict and item.keys() == {"system", "check", "at", "value"})
        system, key, at, value = (item[k] for k in ("system", "check", "at", "value"))
        require(type(system) is str and system in SCOPE)
        require(key in ("host", "units", *SCOPE[system]))
        checks = systems.setdefault(system, {})
        require(key not in checks and type(at) is int and 0 < at <= created)
        if key == "units":
            require(type(value) is int and 0 <= value <= 9999)
        else:
            require(value in STATES.get(key, SERVICE))
        checks[key] = {"at": at, "value": value}
    return {"created": created, "systems": systems}


def example(now, case):
    yesterday = int((datetime.fromtimestamp(now/1000, CENTRAL) - timedelta(days=1)).timestamp()*1000)

    def sample(at, scenario):
        observations = []
        for i, (system, keys) in enumerate(SCOPE.items()):
            if scenario == "empty" or (scenario == "incomplete" and system == "library"):
                continue
            for j, key in enumerate(("host", "units", *keys)):
                value = dict(host="online", units=0, release="current", copy="verified").get(key,"ok")
                if scenario in ("degraded","multiple") and key == "sync":
                    value = "degraded"
                if scenario in ("failed","multiple") and key == "index":
                    value = "failed"
                if key == "copy":
                    value = {"backup":"unverified", "multiple":"overdue", "missing":"missing"}.get(scenario,value)
                age = 18000000 if scenario == "stale" and key == "web" else (i+j+1)*60000
                observations.append(dict(system=system,check=key,at=at-age,value=value))
        return normalize(at,observations)

    return dict(schema=2, source="simulation", today=sample(now, case),
                yesterday=sample(yesterday, "failed" if case == "recovered" else "healthy"))


def publish(directory, snapshot):
    directory.mkdir(mode=0o700, exist_ok=True, parents=True)
    info = directory.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700)
    data = json.dumps(snapshot, separators=(",", ":"), sort_keys=True).encode()
    require(len(data) <= 4096)
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as out:
        path = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.replace(path, directory / "preview.json")
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", required=True, choices=[
        "healthy", "degraded", "failed", "backup", "incomplete", "stale", "recovered", "empty", "multiple", "missing"])
    args = parser.parse_args()
    publish(DIRECTORY, example(time.time_ns()//1000000, args.example))
    print("Synthetic snapshot published locally.")
