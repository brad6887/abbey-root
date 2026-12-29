# Scoped Abbey Health observation

Use the Abbey Root toolkit on the approved Rocky controller. This command
performs one scoped read-only observation. It does not schedule checks,
publish household data or authorize a live trial. Phase 3F validation used
fictional inputs only. Phase 3G completed one separately authorized trial.
The earlier Phase 3E operator trial used a manual launcher.

## Local preflight

From the reviewed Abbey Root checkout, use the following command.

```sh
abbey health observe --host ubuntu-dev01 --check failed-units --preflight-only
```

Preflight may create owner-only controller state directories and temporary
configuration. It never prepares an intent or starts a managed task.
It cannot verify SSH reachability, host keys, target clocks or live results.

- Require a trusted, stable checkout and operator account on rocky-ansible01.
  The hostname check limits placement. It does not authenticate an operator.
  Do not change the checkout or run another writer during observation.
- Use the controller Python with PyYAML, zone information and ansible-core.
  The loader accepts Core 2.16 and 2.18 families. Tests used 2.16.16 on Rocky
  and 2.18.19 on Ubuntu Dev. Use the normal operator SSH agent or default
  keys, with a previously verified inventory address in known_hosts.
- [Enrollment](../../config/health.yml) supplies the approved opaque ID and
  source clock zone. The [inventory](../../ansible/inventory/hosts.yml)
  remains authoritative for address and login. Only a single explicit
  enrolled alias with one unambiguous connection definition is supported.
  Reject patterns, groups and duplicate options. Never infer a fleet.
- Only the enrolled controller may use an explicit local connection.
  Its short hostname and non-root effective account must match inventory.
  The isolated local target uses the same interpreter, task and evidence
  checks. All other targets require the strict SSH path.
- A private temporary one-host inventory and isolated Ansible configuration
  exclude unrelated group variables and Vault. SSH is noninteractive with
  strict host-key checking, no host-key updates, no multiplexing and no
  connection retries. The scoped workflow uses the existing Python path on
  the target, pipelining and no privilege escalation.
- Before collection the command checks the callback implementation, exact
  registered task, unmodified playbook and effective host and task listings.
  It uses an explicit limit, the selected health_failed_units or
  health_availability tag and --skip-tags always to exclude fact gathering. The default lab workflow remains independent.

## Availability selection

For a separately approved availability trial, preflight that exact check.

~~~sh
abbey health observe --host HOST --check availability --preflight-only
~~~

Use the same enrollment, identity, trust and clock checks. The dedicated
play contains one registered built-in ping task. Each Ansible subprocess
has a 60-second deadline. For an authorized live invocation omit only the
preflight flag. Do not run the play directly. Require fresh authorization
for any retry. Existing failed-unit evidence remains independent.

Reachable confirms a strict SSH module response. Local check passed applies
only to Rocky. An unreachable result leaves network, authentication and
power state unresolved. A collection failure provides no successful response.
Both exit nonzero. See [availability evidence](../architecture/HEALTH_SNAPSHOT.md#independent-availability).

## Edge DNS selection

On Rocky, verify the reviewed checkout, trusted clock, unprivileged account,
enrollment and inventory agreement. Record existing evidence checksums.
Use this preflight without a separate resolver test.

~~~sh
abbey health observe --host edge01 --check dns --preflight-only
~~~

The [DNS contract](../architecture/HEALTH_SNAPSHOT.md#authoritative-edge-dns)
uses a local socket capability check without sending a packet. It bypasses
remote task execution and uses the existing callback and protected consumer.
After separate approval and successful preflight, run exactly once.

~~~sh
abbey health observe --host edge01 --check dns
~~~

Only Healthy exits zero for a live DNS observation. A verified failed answer
is useful functional evidence. An unreachable diagnostic supplies no answer.
On error inspect the selected protected slot without retrying. Confirm other
checksums and the independent deadline. Never alter records or restart DNS
as part of observation.

## Separately authorized operation

Only after explicit approval for one invocation and a successful preflight,
omit --preflight-only. This repeats the selection checks before execution.

```sh
abbey health observe --host ubuntu-dev01 --check failed-units
```

The [operator](../../scripts/health_observe.py) serializes launches on the
private root and holds the selected system/check guard through verification.
It derives the expected mapping from enrollment in memory. The callback
receives the fresh execution ID and selected opaque system ID.
No manual callback variables or marker preparation are required.

The local terminal displays the requested alias and a bounded summary.
Ansible streams stay private. No raw diagnostics are printed. A verified
count says nothing about unrelated services or overall host health.

| Exit | Meaning |
| --- | --- |
| 0 | Preflight succeeded, or the observation was verified (DNS must be healthy). A nonzero failed-unit count requires attention even with this exit. |
| 1 | Scope, configuration, lock, collection, publication or verification failure. Never infer zero. |
| 2 | Invalid command syntax, unsupported check or missing or repeated required options. |
| 130 | Operator interruption or a subprocess exceeding its 60-second limit. |

## Verified handoff

A real attempt withdraws only the selected system’s prior claim and
verified count before internal preflight. Standalone preflight leaves it
untouched. Exit zero for a live observation requires a successful private
handoff. Never treat a diagnostic or interrupted attempt as a successful measurement. Never promote
a prior count, copy callback data into the handoff or reconstruct a token.
Use the [protected reader and expiry rules](../architecture/HEALTH_SNAPSHOT.md#verified-observation-handoff-phase-3h)
for later assembly. Leave legacy root-level files in place. Never seed the
[keyed directories](../architecture/HEALTH_SNAPSHOT.md#multi-system-verified-retention)
from an older record. A missing count requires separate authorization for a
new observation.

## Evidence and recovery

The [execution contract](../architecture/HEALTH_SNAPSHOT.md#independent-execution-verification-phase-3d)
defines the four-hour age limit, original measurement timestamps, private
file checks and single-use identity. Keep controller evidence under
`~/.local/state/abbey-health` with directories 0700 and files 0600. Expiration withdraws evidence from use. It does not erase files.
The single observe command does not publish to the dashboard.

On contention, wait for the owner to finish. Do not remove locks or reuse
an old intent. Check protected scope ownership, enrollment, plugin paths
and effective selection locally if preflight fails. Investigate SSH trust
out of band without weakening host verification. Treat missing results,
unknown clocks, publication failures and expired evidence as unverified.
If interrupted, a remote command may already have run. Do not retry
automatically. Preserve previous evidence for diagnosis and obtain fresh
authorization before another observation.

## Scheduled rounds and Force Refresh

Rocky runs `abbey health round` through one system timer at **05:45 and
09:30 America/Chicago**. Local wall time follows CST and CDT. The first
round normally covers early morning and the second extends coverage through
about 13:30. A late start beyond two minutes is rejected. No missed run
is replayed. The private per-slot day marker under `rounds/` is committed
before any observation and survives interruption. Never clear it to retry.

The fixed [roster](../../scripts/health_daily.py) supplies seven availability
and seven failed-units checks. Edge alone also receives dns. No target
discovery or extra probes are allowed. Each round attempts each selection
once, then at most one restricted publication. The observer runs its
single-task preflight inside every invocation. A blocked or incomplete
check can leave other observations publishable. Missing evidence stays
unknown. A nonzero count is a valid measurement. A failed DNS answer
needs attention even when verified. The report cannot extend a check's
four-hour deadline or survive its Central day as current evidence.

Use Force Refresh only under explicit operator authorization on Rocky.
Prefer a single check. The second example refreshes all fifteen.

```sh
abbey health refresh --host edge01 --check dns
abbey health refresh --all
```

Both paths take the same nonblocking round lock. A busy request exits
without queueing. The command refuses a manual start from 23:49 until
midnight to leave room for completion. It runs a new observation for each
selection. The report includes all eligible retained checks with their
original times. The dashboard reads it on its next refresh. Opening the
dashboard cannot launch an observation. Avoid separate observation writers
during a round.

Read the per-check result and publication acknowledgement separately.
Exit 0 means all selected checks completed and delivery was acknowledged.
Exit 1 means attention is required despite acknowledged publication.
Exit 2 indicates rejection, an incomplete round or unconfirmed publication.
Exit 130 indicates interruption. Check installed revision before deciding
on further action. There is no automatic retry. Preserve existing evidence
and receiver history on failure.

### Controller lifecycle

Use the approved clean checkout on Rocky. The collection account owns
the 0700 evidence tree and uses existing noninteractive keys with strict
host checking. Confirm clocks, SSH trust without an agent, local controller
identity, receiver readiness and available time first. The system service
pins the reviewed commit and runs without elevation. The private 0600 Unix
socket starts a short-lived health-out worker running the commissioned
publisher. The collector never receives its key. No LAN listener is added.
The CLI deadline is 590 seconds and systemd allows 600 seconds.

From `ansible/` with the reviewed full SHA in `revision`, use
`ANSIBLE_HOST_KEY_CHECKING=True` and preview changes with `--check`.
For initial commissioning only, `health_action=stage` renders volatile
services without a timer. After explicit approval, start the publisher
socket, verify prerequisites, then create a root-owned 0600 empty
`/run/abbey-health-supervised` and start `abbey-health-round.service`
once within two minutes. Remove the permit immediately afterwards even on
failure. Require success, matching evidence, installed revision and
dashboard acceptance before persistence.

```bash
manage=(ansible-playbook playbooks/health-round.yml --limit rocky-ansible01 -e "health_revision=$revision")
"${manage[@]}" -e health_action=install
systemd-analyze verify /etc/systemd/system/abbey-health-*
"${manage[@]}" -e health_action=enable
systemctl list-timers abbey-health-round.timer
journalctl -u abbey-health-round.service -n 25
```

Revalidate and repin deliberately after a controller source change.
For rollback use `"${manage[@]}" -e health_action=disable`. Confirm the
timer is inactive and disabled. Only if necessary stop the active round
with `sudo systemctl stop abbey-health-round.service`. A transfer already
sent may complete. Disabling the timer preserves authorized manual refresh,
credentials, evidence, receiver history and the production reader.

### Future Clyde action boundary

An illustrative request is
`{"action":"health.refresh","target":"edge01","check":"dns"}`.
It grants no authority. A future adapter must authenticate the operator,
resolve approved aliases, confirm the exact scope explicitly (especially
all systems), rate-limit and audit each request. The execution layer must
revalidate the fixed selection and return separate sanitized observation
and delivery results. Never execute a transcript or generated shell string.
No voice integration or network action endpoint is installed.
