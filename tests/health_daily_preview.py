"""Development fixtures only. Use the command documented in HEALTH_SNAPSHOT.md."""
import argparse
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import yaml

from scripts import health_consumer, health_daily, health_evidence as store, health_verified
from scripts.health_snapshot import DIRECTORY
from scripts.health_units import SOURCE


@contextmanager
def fixture_store(keys):
    """Use a temporary enrollment file with fictional aliases and no connection data."""
    with TemporaryDirectory() as temp:
        base = Path(temp)
        root = base/"private"
        root.mkdir(mode=0o700)
        config = base/"fixture.yml"
        config.write_text(yaml.safe_dump({f"fixture-{key}": dict(id=key, zone="UTC") for key in keys}))
        with patch.object(store, "ENROLLMENT", config):
            yield root


def attempt(root, key, issued, value, rc=0):
    """Synthetic callback result through the normal claim, verifier and private writer."""
    state = store.slot(root, key)
    state.mkdir(mode=0o700, exist_ok=True)
    guard = state/"observe"
    guard.mkdir(mode=0o700, exist_ok=True)
    with store.locked(root), store.locked(guard), patch.object(store, "now_ms", return_value=issued), \
            patch.object(health_consumer, "now_ms", return_value=issued+30):
        health_verified.withdraw(state)
        token = store.prepare(state)
        with store.locked(state):
            store.claim(state, token.run, issued+1)
            marker = dict(schema=1, run=token.run, started=issued+1, expected=[key])
            store.publish(state, dict(marker, status="collecting"), "run.json")
            row = dict(status="observed", at=issued+2, received=issued+10, clock="target_wall", value=value)
            store.publish(state, dict(marker, source=SOURCE, check="units", generated=issued+20,
                                      complete=True, status="completed", records={key: row}))
        return health_consumer.consume(state, token, execution_rc=rc)


def fictional(key, issued, value, now, rc=0):
    with fixture_store([key]) as root, patch.object(health_verified, "now_ms", return_value=now):
        attempt(root, key, issued, value, rc)
        return health_verified.retained(root, [key])[0]


def example(case, now):
    keys = list(health_daily.roster()[0])
    counts = {"empty": [], "zero": [0], "problem": [3], "failed": [0], "stale": [0],
              "mixed": [0, 3, 0], "partial": [0, 2, None, 0, None, 0, None], "complete": [0]*7}[case]
    with fixture_store(keys) as root, patch.object(health_verified, "now_ms", return_value=now):
        for index, count in enumerate(counts):
            if count is None:
                continue
            stale = case == "stale" or (case == "mixed" and index == 2) or (case == "partial" and index == 3)
            age = store.FRESH_MS if stale else (index+5)*60000
            attempt(root, keys[index], now-age, count, int(case == "failed"))
        results = health_verified.retained(root, keys)
    return health_daily._assemble(results, now, development=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a fictional seven-system development preview")
    parser.add_argument("--example", required=True,
                        choices=["empty", "zero", "problem", "mixed", "partial", "failed", "stale"])
    DIRECTORY.mkdir(mode=0o700, parents=True, exist_ok=True)
    store.publish(DIRECTORY, example(parser.parse_args().example, store.now_ms()), "seven.json")
