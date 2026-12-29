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
   The v2 preview accepts simulation only. Production accepts only the installed schema 3 projection.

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
Also supply the independent run identifier described below. Keep these process-local. Do not enable globally. Validate the checkout
and plugin search path before any operational use.

In the original single-directory workflow the callback recognizes only this checkout’s lab-check.yml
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

### Marker and result

Phase 3C introduced run.json and units.json. The marker records collection
start and the sorted opaque membership. The final statistics callback
atomically replaces the result file. The marker stays unchanged at completion.
Phase 3D moves identity assignment ahead of producer startup. Never use
a historical pair alone, even if the two files agree.

The target clock label target_wall identifies converted command end.
A completion before started retains its original at and sets before_start.
A completion after receipt, receipt before start, reversed publication time
or ambiguous target wall time rejects publication. The generated value is
sampled when final statistics trigger export, before the file rename.
Ordering alone cannot prove clock accuracy. Validate remote time zones,
clock offsets, run binding and evidence age independently before live use.


## Independent execution verification (Phase 3D)

The [caller contract](../../scripts/health_evidence.py) and
[consumer](../../scripts/health_consumer.py) are local Python interfaces.
The [controller fixture](../../tests/test_health_controller.py) exercises
the launch sequence without managed hosts. The [scoped launcher](../runbooks/health-observe.md) arrived in Phase 3F.

### Before each attempt

1. Clear the caller's previous expectation and any cached projection **before**
   trying to prepare. Call prepare(directory) with a trusted controller state
   directory. On any error, abort that launch and report unavailable. Even a
   matching old intent, marker and result cannot prove a new attempt.
2. Keep the returned immutable expectation in memory. It binds a fresh UUID4,
   issuance time, exact sorted opaque IDs and a private digest of the full
   validated expected mapping, including target zones. The digest detects scope
   drift and is never exported to the household. No UUID supplied by a producer
   or discovered on disk may substitute for this handle.
3. Pass its run string via ABBEY_HEALTH_RUN in the opt-in callback
   process environment. The callback verifies the pending intent and mapping,
   claims it once, then publishes the collecting marker. A missing handle on
   consumer restart requires a new attempt. Do not recover intent from disk.

### Publication and reading

Preparing, claiming, final publication and reading take short nonblocking
exclusive advisory locks on the same private Linux directory. Collection
itself releases this short lock. The scoped launcher retains its guards. A newer preparation supersedes earlier attempts.
Before replacing units.json a callback must still own the claimed intent
and marker. A late writer fails closed. Contention never licenses reuse.
Use a single trusted account on local storage with stable parent directories.
Locks require cooperating writers. Neither UUIDs nor digests authenticate a
hostile writer with the same privileges.

After the attempt exits, call consume(directory, expectation). It verifies
the independently held identity, reads the marker and result and rechecks
the marker and intent under lock. Reads require single-link regular files
at mode 0600 under an owner-only 0700 directory, with 16 KiB per file.
Duplicate keys, inconsistent record sets, unexpected fields or values,
invalid order and mismatched status cannot yield verified observations.

| Outcome | Consumer behavior |
| --- | --- |
| missing, superseded, interrupted | No caller handle, no claim, displaced intent or no matching final publication. Withhold counts. |
| busy, invalid | No safe read. Withhold counts and investigate contention or malformed evidence. |
| partial, clock_uncertain | Retain per-ID classifications only. No positive projection from this batch. |
| stale | Issuance or an original measurement is at least four hours old. A later export cannot reset age. |
| verified | All expected counts are usable at read time. Nonzero counts still indicate problems. |

Times must satisfy issuance ≤ start ≤ receipt ≤ generation ≤ read time.
The target completion must be no later than receipt. Completions before
start must carry an uncertainty flag. Recheck on consumption and withdraw
expired results. No report timestamp can certify target clock accuracy.

The fixture-only synthetic_day adapter passes just approved fictional
system aliases, units counts and original at times through v2 normalize.
Unverified input yields an empty systems map. No host availability or
other checks are inferred. Real inventory approval, controller launch
ownership, trusted clocks, authenticated delivery and any live collection
require separate commissioning.

## Verified observation handoff (Phase 3H)

The [operator](../../scripts/health_observe.py) supplies the completed Ansible
child's exit status to the Phase 3D consumer. Default reads remain read-only.
Only exit zero and a verified single-member result allow a positive claim inside
the same evidence lock, before the original expectation is discarded.
The trusted controller account owns the evidence. The callback cannot
authorize a report by writing a successful result alone.

### Private schema 1

The [handoff](../../scripts/health_verified.py) is one compact JSON object in
`verified.json` under the [selected key](#multi-system-verified-retention).
These are the only fields.

| Field | Required value |
| --- | --- |
| schema | Integer 1 |
| run | Canonical lowercase UUID4 of the independent attempt |
| system | Enrolled opaque ID, h followed by four ASCII digits |
| check | failed-units |
| issued | Original independent expectation time |
| at | Original target command completion time |
| verified | Controller time immediately after successful verification |
| value | Integer failed-unit count, 0 through 9999 |
| complete | Boolean true for this single system and check only |

Times are positive integer Unix milliseconds below 2^53. Require
issued ≤ at ≤ verified ≤ read time. Both issued and at expire at age
four hours, including the boundary. Retain both clocks for downstream
expiry. Generation, verification and display never extend either lifetime.

The launcher holds the observe guard, withdraws the old handoff before
collection preflight, then follows the normal intent and callback protocol.
Dry preflight, rejected selection and guard contention do not start attempts.
Publication uses a private synced temporary file and atomic replacement.
Failure before replacement leaves no committed observation for the attempt.
A successful replacement is the commit point, independent of terminal output.
No automatic retry. Raw producer artifacts may outlive a failed attempt.

Each key is read through `health_verified.current(directory)` under the same
trusted account. It takes the guard and evidence lock in launch order,
requires 0700 directories and single-link 0600 regular files, refuses
symlinks and duplicate keys, and limits each read to 16 KiB. It checks
the exact schema, claimed intent identity, original issue time and frozen
scope against the private mapping. It never recreates the caller handle
or converts callback files. Only verified returns an observation. Missing,
invalid, busy and stale withhold values. Never fall back to a cached success.
This assumes trusted parent directories, local storage and cooperating
writers. A hostile owner or wholesale rollback of private state is outside
this trust boundary. A copied file has no independent authenticity.

### Independent availability

The [single ping play](../../ansible/playbooks/health-availability.yml)
requires the registered built-in module, default arguments and an unchanged
pong response. A remote success establishes authenticated module execution
through strict SSH at that instant. Rocky uses its approved local account
and hostname. Neither establishes service health, power state or uptime.

The availability scope digest prefixes the canonical scope bytes with ASCII
availability and a NUL byte. The caller holds the selected check in memory.
The callback claims its intent once. The consumer requires source
health-availability/abbey_availability, check availability, matching execution
and system, ordered controller times and the actual child exit code.

| Callback and exit | Protected value | Interpretation |
| --- | --- | --- |
| OK, unchanged pong, 0 | pong | Reachable or local check passed |
| Unreachable, 4 | unreachable | Communication did not complete |
| Failed module, 2 | collection_failed | Collection failure |
| Skipped, malformed, missing, interrupted or inconsistent | No handoff | Unknown |

Both negative results are verified attempts. The CLI exits nonzero.
Stock SSH events lack a trustworthy authentication subtype here. Refusal,
timeout, credential rejection and host-key mismatch can all yield unreachable.
Never interpret diagnostic strings. Reserve authentication_failed for a
reviewed structured source. A local transport failure displays as collection failure.

Availability verified.json uses private schema 2 with the fields in schema 1
plus received. Check is availability. Value is the closed outcome above.
Only pong has complete true and at equal to received. Ping has no target
completion timestamp, so first controller receipt dates the measurement.
Diagnostics have complete false and null at. Their received time dates the
attempt. Require issued ≤ started ≤ received ≤ generated ≤ verified. Expire
at issued plus four hours. The reader returns a verified observation or a
separate diagnostic attempt, then only stale metadata.

### Authoritative Edge DNS

Only the enrolled Edge alias and its reserved ID may select dns. Rocky
sends one nonrecursive UDP IN A question for edge01.home.arpa. to port 53
of the inventory IPv4 address. The inventory address must agree with the
primary IP in the Edge host variables. This is the expected answer too.
See [network identity](../runbooks/network-identity-onboarding.md).
The controller queries the numeric endpoint directly without OS resolution,
search domains, fallback, retries or a remote task. The timeout is three
seconds. This tests the designated LAN endpoint. It does not authenticate
the DNS server software or prove external recursion.

The [probe](../../scripts/health_dns.py) binds the question, endpoint,
port and enrollment into the scope digest. The transaction uses the first
16 random bits of the run UUID. The connected socket restricts the sender.
The existing callback claims the intent and writes only the typed projection
to dns.json. The independent consumer checks the original in-memory exchange
against that result, the expectation, source controller/authoritative-a,
timestamps and completion. A stored projection alone cannot certify a run.

- Healthy requires a timely matching peer, transaction, response opcode,
  question, authoritative flag, no truncation, NOERROR and one matching
  IN A answer. The narrow accepted wire format allows a literal owner or
  pointer to the question and no auxiliary records. Other answer shapes
  cannot pass. The packet limit is 512 bytes.
- A verified negative answer (including NXDOMAIN, SERVFAIL, missing,
  non-authoritative or incorrect address) carries failed. A timeout or
  refused datagram yields an unreachable diagnostic. Neither proves power
  state. A malformed or mismatched exchange cannot supply a positive result.
  Collection or verification failure leaves the selected claim unavailable.
- Private schema 2 uses check dns and values healthy, failed or unreachable.
  The first two are complete measurements at controller receipt. Unreachable
  has complete false and null at. Expiration is four hours from intent
  issuance. Never store packets, names, addresses or response text in the
  report. The run identifier remains private.

### Multi-system verified retention

The controller root is `~/.local/state/abbey-health`. Each approved pair
has one directory named `v1-<system>-<check>`, for example
`v1-h0001-failed-units`. The path version and record schema are independent.
The allowlist contains failed-units, availability and Edge-only dns. The [storage helpers](../../scripts/health_evidence.py)
derive paths from validated opaque IDs and the selected check. Report membership
cannot authorize a launch.

- The operator locks the root to serialize launches, then locks the selected
  directory’s observe guard. Readers take that guard and the short evidence
  lock for each key independently. A busy key withholds its own value.
  The assembled report is a set of individually timed reads.
- Each directory owns intent.json, run.json, verified.json and one result
  file (units.json, availability.json or dns.json).
  The launcher passes the opaque ID to the callback via ABBEY_HEALTH_SYSTEM.
  Selection, preparation, callback claim, promotion and later reads use the
  same single enrollment entry from [health.yml](../../config/health.yml).
  Reject duplicate aliases and IDs. Recompute the private mapping digest
  in memory, including the alias and zone. Never store the alias in the
  keyed evidence. A changed binding invalidates the earlier claim.
- Under the key lock, withdrawal removes the old intent before the old
  verified file. Even an interruption between those operations prevents
  reuse. Only the existing consumer with the original in-memory expectation
  and matching child exit can promote a replacement. Other keys remain
  untouched. Empty, partial and interrupted attempts cannot supply a count.
- `health_verified.retained(root, systems, check)` visits explicitly selected
  enrollment IDs, never directory listings. It delegates every decision to
  the existing protected reader. Stale results expose only the system ID
  and original measurement time. Recheck expiry at assembly and display.
  No history is maintained.

**Legacy policy.** Leave the original root-level expected, intent, marker,
result and verified files in place for diagnosis. The assembler never imports
or falls back to them. The original single-directory reader also withholds
the old count once the matching keyed directory exists. Do not copy records
between layouts or reconstruct an execution expectation. A separately
authorized successful observation is required to populate each new key.

The [retention tests](../../tests/test_health_retention.py) exercise one
fictional store across replacement, failure, interruption, expiry and recovery.

### Development compatibility

The [contract test](../../tests/test_health_verified.py) projects a fictional
verified result through normalize and Glass Onion's parseSnapshot and
summarize in memory. Only the fixture maps to the fictional library alias.
Run the health suite with ansible-core, Node 24, ABBEY_SYNTHETIC_CONTROLLER=1
and GLASS_ONION_SNAPSHOT set to the sibling app/src/health/snapshot.ts.
No preview file, browser feed or production adapter is needed. V2 remains
simulation-only. It ages individual items from at and lacks the earlier
intent expiry, so it cannot enforce the full live lifetime.

### Authenticated delivery rehearsal

Production stays disabled. From Abbey Root on the development machine run
`bash tests/health_delivery.sh` with the local contributor image, Node 24,
contributor Python and the sibling dashboard dependencies and browsers.
The rehearsal uses disposable accounts and keys in a network-disabled
container. Its only SSH route is loopback. The application reads a temporary
group-readable mount. All measurements are fictional, including the
verified-handoff transport fixture. Never point the development server at
private operational data.

#### Publication contract

The protected evidence owner runs `python3 -B -m scripts.health_daily` with
stdout connected only to a private pipe. It reads retained evidence once
per check. The separate publisher runs `python3 -IB /opt/abbey-health/health_publish.py`
with that pipe on stdin. Restrict both ends to these identities. Never
log the pipe. Use `--withdraw` on the assembler for an explicit all-missing
publication that leaves the controller evidence intact.

The compact ASCII JSON envelope allows exactly these fields.

| Field | Rule |
| --- | --- |
| version | Integer 1 |
| publisher | Fixed abbey-health marker bound to the restricted key |
| revision | UTC epoch milliseconds equal to report.today.created, strictly increasing |
| expires | At most the next Central midnight or assembly plus 24 hours, whichever is earlier |
| report | Today-only schema 3, verified-handoff, cohort 1, definition 3 as specified below |

Bound the body to 4096 bytes and envelope to 6144. Reject duplicate keys,
noncanonical JSON, future or expired publications, assembly age of 60 seconds
or more and current rows already expired at receipt. Require synchronized clocks.
The receiver runs [the delivery validator](../../scripts/health_validate.mjs)
with the same Glass Onion daily.ts and snapshot.ts used by the app. No separate
list of allowed checks or aliases. SSH authenticates the publisher. Provenance
depends on the trusted assembler and protected pipe. The receiver cannot repeat
the original invocation verification. Execution IDs and verification times
stay in private controller evidence. Each original measurement or diagnostic
receipt and its issuance-based four-hour limit survive transport.

[The receiver](../../scripts/health_receive.py) holds a nonblocking directory
lock across validation and installation. One 12288-byte maximum installed
object contains publication, receiver time (delivered) and per-check history.
Reject older measurements or changes at equal measurement time, including a
longer lifetime. Missing or stale rows retain a withdrawal marker. Require
newer measurements to restore those claims. Sync a same-directory temporary
file, atomically replace and sync the directory. Failure before replacement
preserves the prior file. After a lost acknowledgement inspect the accepted
revision before proceeding. Never restore an older file or reset history.
The reader validates at delivery time and recomputes status at display time.
Delivery, assembly and display never renew a check. Publication expiry withdraws
claims even during an outage. Missing stays Unknown. No overall Healthy claim
or daily comparison follows from this partial coverage.

#### Commissioning prerequisites

1. Review, commit and synchronize both sources separately. Verify Rocky's
   evidence owner, report scope, clock and interpreter. Provision an isolated
   health-out publisher without sudo or access to raw observations. Give it
   only the Ed25519 private key (0600) under root-controlled /etc/abbey-health
   and an independently confirmed Glass Onion host key in pinned. Use the
   [fixed publisher](../../scripts/health_publish.py) with a five-second
   input limit and ten-second SSH timeout. No agent, forwarding or retries.
2. On the appliance prepare health-in with a dedicated reader group as primary
   group and no writable startup files. Give only the local application group
   read access. Use the Ubuntu Node runtime and system Python as described below.
   Restrict sshd for this account to the root-owned allowed file, public keys
   only, no interactive shell, user environment, user RC, TTY or forwarding.
   Test effective restrictions and recovery access before enabling the key.
3. The [unattached role](../../ansible/roles/health_receiver/tasks/main.yml)
   takes health_source (approved publisher IPv4), health_keys (one or two
   bare Ed25519 public keys), health_reader_group and health_bundle (reviewed
   receiver, reader, validator and matching compiled modules). The forced command
   accepts only abbey-health-v1. Before permitting access initialize
   /var/lib/abbey-health/installed.json exactly once with the four bytes
   null, receiver-owned 0640 under 0750. Missing state fails closed.
   On loss disable ingress and reconcile the latest revision from trusted
   records before recovery. Never initialize again as a rollback.
4. Rotate by overlapping two restricted keys, validating the new credential,
   removing the old key and confirming rejection. For compromise disable
   access immediately, terminate active receiver sessions, withdraw the
   local display and review history before reprovisioning. Verify changed
   host keys independently before changing pins.
5. Separately authorize one controlled verified report, a read-only production
   route, expiry, outage and rollback acceptance. Disable the route on doubt.
   Recover with a newer authorized assembly retaining original deadlines.
   Plan recurring collection and publication only after separate approval.

### Production reader and activation

The production route defaults off. The only operator gate is the root-owned
`/opt/glass-onion/abbey-health.enabled` include. The portal listens on its
existing loopback port. Without the file the ordinary /api fallback returns
404. With it nginx advertises X-Abbey-Health installed on release metadata
and matches only a marked same-origin GET to /api/abbey-health, without
arguments, body, forwarded credentials or caching. Calendar, commutes and
NWS retain their existing locations. The reader receives only /summary on
a private systemd socket owned by the nginx worker account.

The sandboxed reader has a dynamic identity with supplementary health-read
membership. It checks the pinned receiver UID, directory and single-link
regular file modes before reading the fixed installation. It reuses the
publication parser, drops expired values and projects at most 4096 bytes
containing schema, installed source, today and publication expiry.
Unavailable or invalid state returns an empty 503. Neither the revision
ledger nor controller records are served. No request initiates collection.

#### Preparing the runtime

Build on Ubuntu Dev using the pinned application source and Node 24.
Use an empty staging directory and run
`node scripts/health_contract.mjs ../glass-onion/app/src/health "$bundle"`.
Include the resulting daily.mjs and snapshot.mjs with health_receive.py,
health_reader.mjs and health_validate.mjs. Record and verify the bundle
digests alongside the application release. Do not edit generated modules.
Ubuntu's Node package lacks native TypeScript support. The build strips
types and rewrites only the module extension. Node 24 is a build dependency.

On the approved amd64 Ubuntu 26.04 appliance, use the health_receiver
role's explicit runtime task with health_node_version pinned to a reviewed
signed archive candidate. The rehearsal exercised 22.22.1+dfsg+~cs22.19.15-1ubuntu1
at /usr/bin/node. Inspect apt simulation and dependencies before any
commissioning. Keep the previous signed packages and dependency versions
available. Rehearse updates with the same contract, recheck the runtime
import and exercise a private read before activation. On a regression,
close the gate, stop the reader socket and block receipt before restoring
the last validated package set and matching bundle under separate review.
Do not downgrade shared dependencies or reset installed history.

#### Supervised activation and rollback

Use the [portal release procedure](../runbooks/glass-onion.md) with an
approved artifact and the optional include in the base nginx configuration.
Keep the gate absent while provisioning. Use health-in with primary group
health-read. After explicit initialization and an accepted publication,
run the reader tasks separately and verify the private projection. Only
then invoke health_receiver tasks_from gate with health_reader_enabled true.
The gate checks nginx syntax and reloads the running portal. Reload the
dashboard or toggle its Health setting to rediscover the source.
Confirm a no-store seven-card response and unrelated integrations.

For withdrawal set health_reader_enabled false and invoke the same gate.
Confirm 404, no advertisement and no current claims after refresh. Stop
the private socket when retiring the reader. Application rollback alone
does not close nginx. Preserve the protected receiver history and use
the existing release rollback contract. Treat failed reloads as unresolved
until the actual served route has been checked.

For offline production acceptance set HEALTH_RUNTIME_ROOT to a disposable
directory with the reviewed Ubuntu amd64 nodejs, nginx, nginx-common and
dependencies extracted from authenticated packages. Run
`bash tests/health_delivery.sh` with the development prerequisites above.
The harness relocates paths and loopback port, supplies the socket as fd 3
and runs the receiver in an isolated container. It does not install host
units. Without the variable the same command exercises the development path.

## Seven-system daily report

[Report membership](../../scripts/health_daily.py) binds the seven approved
inventory aliases to stable opaque IDs and public aliases. Validate against
the distinct connection entries in [inventory](../../ansible/inventory/hosts.yml)
and check existing IDs against [enrollment](../../config/health.yml).
Only entries in [health.yml](../../config/health.yml) are enrolled.
Reserving a report ID grants no collection rights. Review membership changes and advance the cohort version
before comparing days. Glass Onion owns the fixed household names.

| Public alias | Display name | Role |
| --- | --- | --- |
| dev | Ubuntu Dev | Development and infrastructure services |
| ai | AI Worker | Ollama and AI services |
| automation | Rocky Ansible | Automation controller |
| edge | Edge | DNS and infrastructure services |
| sensor | Sensor | Lab sensor host |
| sites | Sites | Website hosting |
| display | Glass Onion | Household dashboard |

### Schema 3 and evidence boundaries

Call `health_daily.assemble(directory)` locally under the controller account.
It reads the enrolled subset through `health_verified.retained()`.
Opting into expired metadata retains only the opaque ID and measurement
time for stale results. Missing, busy or invalid reads contribute no values.
Reassemble after withdrawal. Discard any previous report on error.
Execution identity and verification time stay in private evidence. Reject
duplicate system/check pairs, repeated execution IDs and out-of-scope measurements.

Compact JSON is limited to 4096 bytes. Schema 3 distinguishes the local
`verified-handoff` source from `development`. The preview rejects controller
data. A source label never authenticates a file. The v2 simulation is separate.

- `today` contains created (Unix ms), cohort 1, definition and systems.
  Definition 1 covers failed systemd units only. Every public alias occurs
  exactly once. A missing row carries only status. A stale row adds at.
  A verified row adds at, value (0–9999) and expires from the Phase 3H
  deadline. Never use report creation time as measurement time.
- Definition 2 keeps those systems rows and adds availability keyed by the
  same seven aliases. Missing and stale use the same shapes. Verified values
  are reachable or local (automation only). Diagnostic rows carry status
  diagnostic, value, at (attempt receipt time) and expires. They never count
  as connections. Withhold expired values independently. Definition 2
  comparisons stay disabled pending compatible two-check history.
- Definition 3 retains definition 2 and adds edgeDns for Edge only. Missing
  and stale use the same shapes. Verified rows carry healthy or failed,
  diagnostics carry unreachable. Timed rows preserve at and expires. A failed
  answer degrades the card. A passing answer leaves overall health unknown.
  Comparisons stay disabled until compatible history is available.
- Withdraw counts at expiry or Central day rollover. A fresh zero passes
  only the unit check. A positive count degrades the system. Service,
  application and backup evidence are still missing. No seven-system
  report can establish overall health with this check alone.
- The assembler emits today only. The development reader can compare an
  optional independent yesterday of identical shape. Require consecutive
  Central dates, unchanged aliases and versions, and all seven unit checks
  measured on their respective days and fresh at the earlier cutoff and
  current read respectively. Comparisons describe failed units only.
  Suppress differences on incomplete or incompatible days. Never synthesize
  a previous day. History retention and production activation remain gated
  by the [delivery prerequisites](#authenticated-delivery-rehearsal).

### Development review

On Ubuntu Dev from Abbey Root, use the following offline fixture command.

```sh
PYTHONPATH=. python3 -B tests/health_daily_preview.py --example zero
```

For both checks use an offline Ansible Core environment with PyYAML and
replace zero with availability. Use dns for the three-check Edge example. The fixture uses synthetic callbacks and
isolated storage without launching a play. Other cases are empty, problem,
mixed, partial, failed and stale. The partial
case exercises three current measurements, one expired measurement and
three gaps. Each example uses the verification path in a shared temporary
store with fictional enrollment and results. Only the sanitized development report reaches the owner-private
`~/.local/state/glass-onion-health/seven.json`. It leaves v2 preview.json
alone. No historical observations are inputs.

Enable Abbey Health in Glass Onion development settings. Press Shift+D,
select **Seven systems** under **Abbey Health simulation**, close the panel
and open Abbey Health from the menu. The file is read once per minute.
Regenerate the fixture after expiry for a fresh simulation. For the
file-backed browser tests, use the zero or availability fixture and a current v2 recovered
example, with ABBEY_SEVEN_PREVIEW=1 and ABBEY_HEALTH_PREVIEW=1.
