# Household health snapshot

Abbey Root owns collection, verification and delivery. Glass Onion owns
presentation. The December development exercise uses synthetic observations
only. No live publisher, task scheduler, credentials or remote access were
installed. No suitable complete machine-readable daily export was identified
in the reviewed repositories or local reports.

## Evidence inventory

| Source | What it establishes | Limits |
| --- | --- | --- |
| [Doctor reachability](../../tools/doctor/checks/05-hosts.sh) | Inventory targets responding to ping at check time | Text, includes identifiers. Silence is not proof a host is off. |
| [Doctor backup check](../../tools/doctor/checks/06-backups.sh) | Latest matching archive age on the backup host, 36-hour warning threshold | Skipped elsewhere. Does not establish scope, integrity or restorability. |
| [Local status](../../tools/status/checks/03-docker.sh) | Local daemon access and a container listing | Human-readable, may expose ports and names. |
| [Lab checks](../../ansible/playbooks/lab-check.yml) | Per-host registered results including failed units, selected AI service checks and unhealthy containers | Diagnostic output. Check command return codes, coverage and unreachable/skipped hosts before counting. Empty stdout alone cannot establish success. |
| [Patch gate](../../ansible/tasks/patch-health-gate.yml) | Point-in-time maintenance assertions | Scoped to patch operations. Never schedule patching to populate a report. |
| [Dashboard status](../../ansible/roles/portal/files/activate.py) | With an active release, validates its files and served content | Require a selected release. Not an end-to-end test of every integration. |
| [Calendar health](../../ansible/roles/portal_calendar/files/operator.py) and [commute status](../../ansible/roles/portal_commute/tasks/main.yml) | Calendar state and age, or local endpoint availability | Scope is individual services. Endpoint availability does not verify provider data. Never export private payloads. |

Doctor, status and lab commands are operator diagnostics. Do not scrape
terminal text, treat project planning health as telemetry or send raw
Ansible results to a browser. No managed host scans are needed to test this contract.

## Preview contract v2

Run from Abbey Root on Ubuntu Dev with Python 3 and system timezone data.

```sh
python3 -B scripts/health_snapshot.py --example recovered
python3 -B -m unittest discover -s tests -p test_health_snapshot.py
```

The [producer](../../scripts/health_snapshot.py) accepts an explicit synthetic
case only. Other choices are healthy, degraded, failed, backup (unverified),
missing, multiple, incomplete, empty and stale. Each invocation creates a new example with synthetic times. It
atomically replaces only the local preview file under
`~/.local/state/glass-onion-health/preview.json` (directory 0700, file
0600, current user). No report generation on browser access.

Compact JSON up to 4096 bytes, schema 2, source simulation, today and an
optional yesterday. Regenerate the synthetic file to replace a v1 export.
Never infer individual findings from old totals. Each day carries created
(Unix milliseconds) and systems, a map of up to four fixed aliases. Each
system maps check IDs to at (original milliseconds no later than generation)
and value. The producer rejects duplicate system/check pairs and unknown
keys. Omit absent evidence. The consumer knows the expected cohort, so
missing systems or checks cannot pass.

| System ID | Allowed checks in addition to host and units |
| --- | --- |
| screen | web, release |
| library | index |
| files | sync |
| vault | copy |

Host values are online or offline. Units counts failed units on that system
from 0 to 9999. Web, index and sync each accept ok, degraded or failed.
Release is current or concern. Copy represents the synthetic nightly file
backup and accepts verified, overdue, missing, unverified or failed. A
missing observation differs from a verified finding that a copy is missing.

Verification and timeliness must both pass for verified. Overdue is a
fresh finding about a late backup. Unverified cannot assert success. The
fixed synthetic cohort is the same across both days. No identities, free
text, check output, device paths, URLs, secrets or credentials are fields.

## Live commissioning gate

Phase 3 — Authoritative Observation Export starts with a desk review of
existing observation schedules and the [evidence inventory](#evidence-inventory).
Identify structured export points in `abbey doctor`, `abbey lab check`
and existing service checks. Validate the proposed four-hour operational
and 24-hour backup and release freshness limits against actual cadence.

1. Agree on inventory membership, critical service coverage, application
   checks and backup verification evidence. Define how coverage changes
   invalidate comparisons, even for equally sized cohorts.
2. Export typed results from existing authorized checks at observation time.
   Require successful execution and complete coverage for positive claims.
   Preserve original timestamps and distinguish missing, skipped and failed.
3. Assemble once daily before 08:00 Central with the existing operational
   scheduler after its owner and cadence are verified. Retain at most two
   compatible daily summaries. Do not refresh old evidence by rewriting it.
4. Separately approve a live schema and provenance, authenticated publication,
   restricted consumer identity, read-only delivery, expiry and rollback.
   Exercise interruption, clock skew, source failure and recovery offline.
   The preview accepts simulation only. No production endpoint exists.
