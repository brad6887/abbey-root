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


def connection(root, key, issued, outcome):
    """Fictional terminal events through the real callback and independent consumer."""
    import os
    from scripts.health_callbacks import abbey_units as plugin

    state = store.slot(root, key, store.AVAIL)
    state.mkdir(mode=0o700, exist_ok=True)
    guard = state/"observe"
    guard.mkdir(mode=0o700, exist_ok=True)
    with store.locked(root), store.locked(guard), patch.object(store, "now_ms", return_value=issued), \
            patch.object(plugin, "now_ms", return_value=issued+1), \
            patch.object(health_consumer, "now_ms", return_value=issued+30):
        health_verified.withdraw(state)
        token = store.prepare(state)
        with patch.dict(os.environ, ABBEY_HEALTH_RUN=token.run):
            batch = plugin.Handoff(state)
            raw = dict(ping="pong", changed=False) if outcome == "ok" else {}
            batch.accept(f"fixture-{key}", outcome, raw, issued+10)
            batch.finish(issued+20)
        rc = {"ok": 0, "unreachable": 4, "failed": 2}[outcome]
        return health_consumer.consume(state, token, execution_rc=rc)


def fictional_dns(root, issued):
    """Fictional authoritative reply. No network or live configuration."""
    from scripts import health_dns as dns
    from scripts.health_callbacks import abbey_units as plugin

    key = store.EDGE
    state = store.slot(root, key, store.DNS)
    state.mkdir(mode=0o700)
    guard = state/"observe"
    guard.mkdir(mode=0o700)
    with patch.object(dns, "HOST", f"fixture-{key}"), patch.object(dns, "endpoint", return_value=("192.0.2.1", 53)), \
            store.locked(root), store.locked(guard), patch.object(store, "now_ms", return_value=issued), \
            patch.object(plugin, "now_ms", return_value=issued+1), \
            patch.object(health_consumer, "now_ms", return_value=issued+30):
        token = store.prepare(state)
        batch = plugin.Handoff(state, run=token.run)
        ident = dns.transaction(token)
        packet = ident.to_bytes(2, "big") + bytes.fromhex("84000001000100000000") + dns.QUESTION
        packet += bytes.fromhex("c00c000100010000003c0004c0000201")
        event = dns.Exchange(token.run, ident, dns.endpoint(), packet, issued+10, 0.01)
        batch.accept_dns(event, token)
        batch.finish(issued+20)
        health_consumer.consume(state, token, execution_rc=0, exchange=event)
    with patch.object(dns, "HOST", f"fixture-{key}"), patch.object(dns, "endpoint", return_value=event.peer):
        return health_verified.current(state, include_expired=True)


def fictional(key, issued, value, now, rc=0):
    with fixture_store([key]) as root, patch.object(health_verified, "now_ms", return_value=now):
        attempt(root, key, issued, value, rc)
        return health_verified.retained(root, [key])[0]


def example(case, now):
    keys = list(health_daily.roster()[0])
    counts = {"dns": [0, 0, 0, 0, None, 2, 0], "availability": [0, 0, 0, None, None, 2, 0], "empty": [], "zero": [0], "problem": [3], "failed": [0], "stale": [0],
              "mixed": [0, 3, 0], "partial": [0, 2, None, 0, None, 0, None], "complete": [0]*7}[case]
    with fixture_store(keys) as root, patch.object(health_verified, "now_ms", return_value=now):
        for index, count in enumerate(counts):
            if count is None:
                continue
            stale = case == "stale" or (case == "mixed" and index == 2) or (case == "partial" and index == 3)
            age = store.FRESH_MS if stale else (index+5)*60000
            attempt(root, keys[index], now-age, count, int(case == "failed"))
        results = health_verified.retained(root, keys)
        availability = None
        if case in ("availability", "dns"):
            for index, key in enumerate(keys):
                if index == 4:
                    continue
                age = store.FRESH_MS if index == 6 else (index+1)*60000
                connection(root, key, now-age, "unreachable" if index == 3 and case != "dns" else "ok")
            availability = health_verified.retained(root, keys, store.AVAIL)
        dns = fictional_dns(root, now-30000) if case == "dns" else None
    return health_daily._assemble(results, now, development=True, availability=availability, dns=dns)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a fictional seven-system development preview")
    parser.add_argument("--example", required=True,
                        choices=["dns", "availability", "empty", "zero", "problem", "mixed", "partial", "failed", "stale"])
    DIRECTORY.mkdir(mode=0o700, parents=True, exist_ok=True)
    store.publish(DIRECTORY, example(parser.parse_args().example, store.now_ms()), "seven.json")
