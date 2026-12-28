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

## Offline failed-unit evidence (Phase 3A)

The [Phase 3 inventory](../session-updates/2026-12-27-health-evidence.md)
identifies the [existing task](../../ansible/playbooks/lab-check.yml)
named Read failed systemd units. Its command result is registered as
`failed_systemd_units`. The task deliberately suppresses play failure.
Neither a successful play nor an empty diagnostic summary proves a zero.

The [optional converter](../../scripts/health_units.py) reads one private
JSON batch from standard input. From the repository root, run this synthetic
example. It neither launches Ansible nor writes the preview file.

```sh
python3 -B -m scripts.health_units <<'JSON'
{"expected":{"fixture":{"id":"h0001","zone":"UTC"}},"results":[
  {"host":"fixture","failed_systemd_units":{
    "cmd":["systemctl","--failed","--no-legend","--plain"],
    "end":"2026-12-27 13:00:00.123456","rc":0,
    "stdout":"","stdout_lines":[],"stderr":""}}]}
JSON
```

The batch belongs to one invocation. Supply the expected cohort independently
of responses. Each private key maps to a unique, stable opaque ID (h and four
digits) and the target process time zone from trusted configuration. Keep IDs
stable across renames and never recycle them. Accept 1–64 expected members and
at most 256 KiB input. Each row pairs one expected host with its registered
result or an explicit absence. The optional adapter has no automatic capture
hook. Never persist or forward the raw batch.

Output is sorted compact JSON with fixed source `lab-check/failed_systemd_units`,
check `units`, a records map keyed by opaque ID and a complete flag.
Complete means every expected member was measured, even when problems exist.

| Record status | Interpretation |
| --- | --- |
| observed | Exact command, integer zero exit, no error output and consistent failed-unit rows. Only this state has a value, the count from 0 to 9999. |
| command_failed | Failure flag or nonzero exit. Preserve command end when supplied. Never infer a count. |
| unreachable | Target unavailable to the collector. No inference about power or failed units. |
| skipped | Task did not measure anything. |
| missing_result | Host row exists without the registered result. |
| absent | Expected member has no row. |

Reject malformed successful results, duplicate keys or rows, unknown hosts,
ambiguous membership and invalid timestamps. Reject the batch without partial
output or exception details. A rejected batch is an export failure. Retain
the previous evidence only under its original freshness deadline.

Require a trustworthy timestamp captured at command completion. Phase 3A
validates the supplied Ansible `end` field as target-local wall time.
It cannot authenticate the clock or establish controller provenance.
Phase 3B must verify how Rocky binds completion time to the task and host.
Record controller receipt separately from measurement time. Convert to Unix
milliseconds in `at`, truncating sub-millisecond precision. Reject ambiguous
or nonexistent local times. Never assign export time. Confirm zone and clock
accuracy before live use. The snapshot boundary rejects future measurements.
Compare adjacent days only with identical expected identities, mapping and
check semantics and usable evidence on both days. Suppress comparison across
membership changes even if totals match.

### Consumer boundary

The [offline tests](../../tests/test_health_units.py) project a fictional
observed count through the existing v2 normalizer. Only a separately approved
mapping may translate IDs to household aliases. Missing evidence must stay
absent from v2 checks. Preserve reasons privately. Do not treat an observed
count as proof of host or service health. No live identities enter the
simulation contract. Keep per-run membership, provenance and times for
future checks, validating each check with its own success criteria.

Before commissioning, verify the actual registered shape and systemctl
output across supported systems, trusted run membership and clocks, protected
capture on Rocky, stale handling and authenticated publication. Normal lab
output, collection schedule and browser access remain unchanged.

## Optional controller handoff (Phase 3B)

The [aggregate callback](../../scripts/health_callbacks/abbey_units.py)
is outside Ansible discovery by default. The existing lab command, playbook,
console callback and exit status are unchanged. No task runs on behalf of
the exporter. This is a controller-local interface, with no deployment or
remote transfer. Only synthetic events have been exercised.

### Inputs and scope

For a future authorized single execution, the trusted controller process
would need the checkout root on PYTHONPATH, scripts/health_callbacks on
ANSIBLE_CALLBACK_PLUGINS and abbey_units in ANSIBLE_CALLBACKS_ENABLED.
Keep these process-local. Do not enable globally. Validate the checkout
and plugin search path before any operational use.

At playbook start the callback recognizes only this checkout's lab-check.yml
and reads the expected mapping once, before gathering facts. The invoking
account must supply a trusted private home and 0700 directory
`~/.local/state/abbey-health`. Its expected.json is a single-link regular
0600 file owned by that account, no symlink, up to 16 KiB. Its entire
contents are the Phase 3A expected object, for example
`{"fixture":{"id":"h0001","zone":"UTC"}}`. Reconcile membership with the
authorized inventory and effective limits independently before a run.
The callback cannot detect an omission from both the map and the play.

Only the first lab play contributes evidence. The task name, action and
register must match. The controller receives an Ansible TaskResult copy,
not a second query. Core 2.18.19 clean_copy can remove failed and skipped
flags. Use the runner event kind as well as the command exit code.
Project only command, end, exit code, standard streams and their lines,
failure and execution flags into the Phase 3A converter in memory. Each
projected single-host envelope counts against a shared 256 KiB budget.
Never serialize the whole callback event. Discard streams after validation.

### Evidence and clocks

The private units.json schema 1 envelope extends the internal Phase 3A
source, check, complete and records fields with generated and per-event
received. It is separate from household snapshot v2. All times are Unix
milliseconds. The three clocks serve different purposes.

- at comes from command end on the target with its configured time zone.
  The command module records local wall time after execution. This is a
  supplied completion time, not independently verified controller time.
  A missing or ambiguous successful end invalidates the batch.
- received is controller wall time on callback entry, after possible
  transport and queue delay. Unreachable and skipped observations can
  have receipt but no measurement. Never substitute receipt for completion.
- generated is controller time at final statistics. Reject reversed order.
  The check does not establish clock synchronization or freshness.

Seen hosts without the registered task get missing_result. Unseen members
remain absent. Neither has an invented receipt. Earlier unreachable events
retain their own receipt. Invalid batches, duplicates or unexpected hosts
suppress publication. Partial coverage is published explicitly incomplete.
Do not infer a successful export from Ansible's exit status.

### Local recovery and limits

Only counts, statuses, opaque IDs, times and fixed metadata reach the
16 KiB artifact. Write a private temporary file in the same directory,
flush, sync and replace atomically. Exceptions emit a fixed warning.
Interrupted or rejected runs may leave the previous file unchanged.
Never treat its presence as evidence of a new run. Use one writer and
require a matching run identity and window before downstream use. Hard interruption
can leave a private temporary file. No reader should consume it.

The [offline tests](../../tests/test_health_handoff.py) use Ansible
TaskResult.clean_copy with fictional events and disposable directories.
Run with the repository validation environment containing ansible-core
2.18.19. Require the handoff suite to run without skips. Validate Rocky's
actual callback API, task identity, target clocks, inventory binding and
failure visibility before authorizing any collection. Protected remote
delivery, approved household mapping and production publication remain gated.


## Isolated controller execution identity (Phase 3C)

The [controller test](../../tests/test_health_controller.py) uses an isolated
copy of the callback, a temporary home, explicit configuration, fictional
local inventory and an action that returns fixture data without running a
command. Run only in a disposable test environment with ansible-playbook
on PATH and ABBEY_SYNTHETIC_CONTROLLER=1. The real lab play is never the
test target. See the [controller session](../session-updates/2026-12-27-health-controller.md)
for versions and evidence.

### Matching the two private files

Use one writer. The callback assigns a new UUID per recognized playbook
invocation. Before reading the private mapping it atomically replaces
run.json with run, started (controller Unix milliseconds) and status
started. After validating the mapping it replaces this marker with status
collecting and sorted expected opaque IDs. The marker describes the start
of the attempt. It deliberately stays unchanged at completion.

Final statistics publish units.json atomically. This is the commit point
for that attempt. Both files use the same ownership, mode and size limits.
No changes to the Phase 3A input or household v2 contract are required.

1. Require a newly observed collecting marker for the intended invocation.
   If activation or the initial marker write fails, an old pair could still
   match. Absence of a new identity means no evidence for this invocation.
2. Require identical run, started and expected fields in marker and result,
   and exactly those record IDs. Check the marker again after reading.
   Reject legacy, malformed or changed pairs. A UUID correlates files and
   does not authenticate their origin.
3. Without a matching final result the run is pending while in progress.
   After exit classify it as interrupted or unpublished. A hard stop cannot
   reliably record its cause. Never relabel the retained result as current.
4. A matching partial result has incomplete coverage. A clock_uncertain
   result has coverage but at least one completion before start. Only
   completed indicates full coverage without detected clock reversal.
   It can still contain failed units. Do not infer health from complete.

The target clock label target_wall identifies converted command end.
A completion before started retains its original at and sets before_start.
A completion after receipt, receipt before start, reversed publication time
or ambiguous target wall time rejects publication. The generated value is
sampled when final statistics trigger export, before the file rename.
Ordering alone cannot prove clock accuracy. Validate remote time zones,
clock offsets, run binding and evidence age independently before live use.
