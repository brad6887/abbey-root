"""Development fixtures only. Use the command documented in HEALTH_SNAPSHOT.md."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import health_consumer, health_daily, health_evidence as store, health_verified
from scripts.health_snapshot import DIRECTORY
from scripts.health_units import SOURCE


def fictional(key, issued, value, now, rc=0):
    """Exercise the full private consumer on an isolated fictional callback result."""
    with TemporaryDirectory() as temp, patch.object(store, "now_ms", return_value=issued), \
            patch.object(health_consumer, "now_ms", return_value=issued+30), \
            patch.object(health_verified, "now_ms", return_value=now):
        root = Path(temp)
        (root/"observe").mkdir(mode=0o700)
        store.publish(root, {"fixture": dict(id=key, zone="UTC")}, "expected.json")
        token = store.prepare(root)
        with store.locked(root):
            store.claim(root, token.run, issued+1)
            marker = dict(schema=1, run=token.run, started=issued+1, expected=[key])
            store.publish(root, dict(marker, status="collecting"), "run.json")
            row = dict(status="observed", at=issued+2, received=issued+10, clock="target_wall", value=value)
            store.publish(root, dict(marker, source=SOURCE, check="units", generated=issued+20,
                                     complete=True, status="completed", records={key: row}))
        health_consumer.consume(root, token, execution_rc=rc)
        return health_verified.current(root, include_expired=True)


def example(case, now):
    keys = list(health_daily.roster()[0])
    counts = {"empty": [], "zero": [0], "problem": [3], "failed": [0], "stale": [0],
              "mixed": [0, 3, 0], "complete": [0]*7}[case]
    results = []
    for index, count in enumerate(counts):
        stale = case == "stale" or (case == "mixed" and index == 2)
        age = store.FRESH_MS if stale else (index+5)*60000
        results.append(fictional(keys[index], now-age, count, now, int(case == "failed")))
    return health_daily._assemble(results, now, development=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a fictional seven-system development preview")
    parser.add_argument("--example", required=True, choices=["empty", "zero", "problem", "mixed", "failed", "stale"])
    DIRECTORY.mkdir(mode=0o700, parents=True, exist_ok=True)
    store.publish(DIRECTORY, example(parser.parse_args().example, store.now_ms()), "seven.json")
