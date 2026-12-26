---
title: "Glass Onion — Intelligent Display Management Deployment"
description: "Provisioned display controls, resolved shared weather acquisition and verified overnight operation."
date: 2026-12-25
status: pending
reviewed: false
session: glass-onion-display-deployment
journal: "content/journal/2026/2026-12-25-glass-onion-display-deployment.md"
tags:
  - Abbey Root
---

# Glass Onion — Intelligent Display Management Deployment

## Objective

Stage 1 prepares the hardware access policy and controller without activating
the timer, changing display power or brightness, or switching sessions.

## Definition of Done

- Verify the approved revision and baseline, provision only Glass Onion,
  check repeat convergence and preserve administrative recovery.
- Separate installed files from effective denial and later physical tests.

## Summary

Rocky used Abbey Root c93d2293a6bfd5fe64e3a46924537a1d3686bb3f with strict
host keys and an explicit glass-onion limit. The sole enrolled target matched
inventory and the approved LG hardware. Independent SSH remained open.
See the [operations and recovery guide](../runbooks/glass-onion-display.md).

## Accomplishments

- Recognized ddcutil 2.2.5-1 without upgrades. Created locked abbey-ddc
  with nologin, no home created and only its private group.
- Installed root-owned runtime and policy, 72-abbey-display.rules and the
  service and timer definitions. Refreshed systemd definitions only.
- Verified the four modules, both units and rule against repository SHA-256.
  Policy validation passed. The directory is 0755 and files 0644. The
  kiosk cannot write the managed paths or their ancestors.

## Impact

Seat0 session 1 remained active under glass-kiosk on Wayland. The session
leader, browser supervisor, GDM and both production service PIDs were
unchanged. HTTP returned 200, both listeners remained on loopback and
systemd reported zero failed units. About 5.1 GiB memory and 209 GiB disk
were available. No scheduler gate exists. Timer disabled and inactive,
service static and inactive.

## Validation

Status changed zero tasks. First provision check predicted four changes
and skipped absent-parent runtime files. Actual provision changed seven
tasks with no failures.

Before provisioning all eight nodes were root:i2c 0660. Nodes 0–2 had no
desktop grant. Nodes 3–7 granted glass-kiosk read/write with effective rw
mask. The administrator had no unprivileged access on any node. The
corrected probe detected all five grants. The current connector was
card1-HDMI-A-1 and its DDC link resolved to i2c-6. These indices are
observations only. Vendor rule 60 assigns uaccess before seat processing
at 73. The new rule at 72 removes the graphics I2C tag on initialization.

Repeat provision returned 17 OK, zero changed and zero failed. Fresh Rocky
SSH, ping and root escalation passed. Installed udev syntax verified.
Session, adapter mapping, ACLs and both users' access matched baseline.
The probe again returned 1 for the same five grants, as expected. No
enable action was attempted.

### Stage 2 — Post-reboot permission acceptance

Brad initiated the supervised reboot. Boot time was 14:53:34 Central on
December 25. At two minutes uptime, 5,286 MiB was available with zero swap
used. GDM automatically logged glass-kiosk into the active Wayland seat0
session. Firefox and its supervisor were running. Both production services
were active on loopback and the dashboard returned HTTP 200. Fresh Rocky
SSH, Ansible ping and root escalation passed. Zero failed system units.

All eight adapters retained root:i2c 0660. No named ACLs remained. Effective
read and write checks under both desktop identities denied every adapter.
For nodes 3–7, TAGS retained uaccess but CURRENT_TAGS showed only seat,
consistent with rules 60, 72 and 73. The helper remained locked with nologin
and only its private group. LG identity validation passed on card1-HDMI-A-1
linked to i2c-6. Managed read and administrative VCP 10 query both gave 65/100.

Rocky status returned 8 OK, zero changes, solar target 65 and next boundary
16:28. Strict single-host enable check mode returned 12 OK, two predicted
changes (gate and timer), zero failures. Policy, active kiosk and ACL guard
passed. Final gate absent, timer disabled and inactive, service inactive.

### Stage 3 — Activation stopped before physical testing

Rocky used the approved revision with strict host checking and an explicit
glass-onion limit. Independent administrative SSH remained available.
Active Wayland kiosk, production services, dashboard HTTP 200, denial on
all eight adapters for both users and managed LG readback 65 passed.
The relay initially returned 429. After retry, the verified point feed had
zero alerts. The solar target was 65 with the next boundary at 16:28 Central.

Status changed zero tasks. Enable preview and actual enable passed the
guard and predicted/applied two changes. Repeat enable changed zero.
At 15:02:09 and 15:03:09 Central systemd reported success but controller
state showed Mutter unavailable, hardware null and provider unverified.
Runs lasted 267 and 268 ms, using 240 and 243 ms CPU and approximately
13.7 and 13.6 MiB peak memory. ProtectHome=yes hides /run/user including
the kiosk bus required by hardware.py. The administrative read outside
the sandbox succeeded. Neither unverified observation establishes an
all-clear. The precise relay result for those ticks was not logged.

Rocky disable removed the gate and disabled/stopped the timer (two changes).
Service inactive, no failed units, same Firefox process, supervisor and
production services active, HTTP 200, access restrictions intact and fresh
readback 65. No overrides, hardware writes, sleep, wake or transient timer.
No visual acceptance claimed.

### Stage 3 investigation — implementation only

Kept the production gate absent and timer disabled. Original transient
sandbox hid the kiosk bus and reproduced the busctl failure. With tmpfs
home isolation and only the discovered kiosk bus bound read-only, seat0
session 1 returned PowerSaveMode 0, LG discovery on bus 6 and restricted
brightness 65. Home was empty. No writes or persistent unit changes.
Ubuntu Dev also ran the rendered sandbox properties against a real user
socket and checked that no sibling runtime or home contents were visible.

Both physical probes validated the relay peer and received marked HTTP
429 responses with 17 and 16 seconds remaining. A later isolated probe
validated a collection about 64 seconds old with no qualifying warning.
This proves a repeatable failure path, not the exact HTTP results of the
original two ticks. No production relay or application changes. Added
bounded status reasons and hardware health independent of process success.

Isolated tests covered shared cache reuse, expired cache inside the gate,
ACL denial, controller hardware failures, recovery, role rendering and
idempotency, kiosk, portal and enrollment. Optional GNOME schema fixture
was unavailable on the development host. No corrected production files
were deployed. See the operations guide for supervised retry gates.

### Stage 3 reactivation — ten scheduled evaluations

December 25, 2026, CST. Ubuntu Dev, GitHub and Rocky matched
84a393efab855befc9690eeb0e870d5929c45fd6. Reprovisioned runtime hashes
and rendered service matched. Kiosk bus isolation, awake state, readback
65 and all eight adapters passed preflight. Initial warning verification
was unavailable. The independent observer excluded the old 15:03:09 state.
Rocky status and enable preview passed. Enable changed gate and timer only.
Repeat enable changed zero. No manual ticks, overrides or extra weather
queries during observation. The journal confirmed all ten start/finish pairs.

Every sample had scheduled, target and hardware brightness 65, hardware_ok
true, awake control and successful execution. Every provider observation
was unverified (HTTP 429 rate limited). Critical was false throughout,
which does not establish absence of warnings.

| CST | Retry seconds | Elapsed ms | CPU ms | Peak MiB |
| --- | ---: | ---: | ---: | ---: |
| 15:34:25 | 42 | 718.12 | 285.71 | 14.40 |
| 15:35:25 | 42 | 747.94 | 310.72 | 14.40 |
| 15:36:26 | 42 | 720.31 | 292.89 | 14.15 |
| 15:37:27 | 41 | 801.69 | 374.86 | 14.36 |
| 15:38:28 | 41 | 759.02 | 325.22 | 14.54 |
| 15:39:29 | 41 | 752.62 | 326.12 | 14.60 |
| 15:40:30 | 40 | 756.85 | 329.96 | 14.58 |
| 15:41:31 | 40 | 742.49 | 313.45 | 14.24 |
| 15:42:32 | 39 | 738.83 | 309.92 | 14.67 |
| 15:43:33 | 39 | 746.66 | 321.21 | 14.31 |

Mean duration 748.45 ms, CPU 319.01 ms and maximum peak 14.67 MiB.
Zero of ten verified. Retry intervals fell slowly from 42 to 39 seconds,
consistent with repeated unfavorable timing against a shared gate.
Neither browser request times nor upstream status were independently
observed. No automatic weather recovery occurred during the sample.

Rocky disabled scheduling after the tenth evaluation. Timer disabled and
inactive, service inactive, gate absent, no manual override, readback 65.
Next calculated anchor 16:28 CST. Same Firefox process, active kiosk,
both production services active, dashboard HTTP 200, zero failed system
units. Administrative access and hardware restrictions remained intact.
The observer exited and the independent recovery shell was closed.

### Shared acquisition investigation

The previous relay serialized requests but gave the next acquisition
to the first caller after a persisted deadline. With no reusable response
it returned an empty local 429. An upstream 429 and its cached error used
the same status. The observer omitted response Age and origin. The
application sends no browser headers through nginx and the running relay
did not log request paths or response cache policy. Historical upstream
headers and browser timing cannot be reconstructed. No diagnostic request
was sent to the live weather endpoint.

The observed 39–42 seconds remaining correspond to 18–21 seconds elapsed
if the gate lasted exactly 60 seconds. A newly acquired 30-second lifetime
with zero initial age would still allow reuse then. A shorter lifetime,
prior age, non-reusable directives or a cached upstream limit can explain
the misses. A 30-second lifetime at second 43 is a different scenario.

### Isolated timing results and review boundary

Under the committed implementation a zero-age 10-second lifetime or
no-store reproduced exactly 42, 42, 42, 41, 41, 41, 40, 40, 39, 39 seconds
remaining and zero display successes for ten browser acquisitions.
A 30-second lifetime gave ten successes for each reader on the same ten
acquisitions. The equivalent 120-second case needed five acquisitions.

A provisional relay-only experiment supplied distinct reader labels in
memory. With browser backoff and a 10-second lifetime the draft produced
three successes per reader in six upstream requests. Browser successes
were 245 seconds apart. That approach was rejected. The follow-up authorization permitted
consumer and regression fixture changes. Aligning the simulated clock
with the collection timestamp resolved all three previous portal failures.

### Shared decision implementation — isolated only

The relay now runs complete public CAP validation during acquisition and
produces local event deadlines. Only reusable HTTP responses can serve
another browser request. Display decisions preserve their acquisition,
age origin, update and wake cutoff. An empty path notification asks the
armed controller to recheck on event changes and recovery. See the
[design](../architecture/GLASS_ONION_HOSTING.md#shared-alert-acquisition-review)
and [deployment gates](../runbooks/glass-onion.md#shared-alert-acquisition-acceptance).
No application or hardware changes.

The following deterministic fixtures count successes out of attempted
reads. Gaps are maximum seconds between successful reads per consumer,
not a guarantee of new provider data. D is the regular display poll.
Additional simulated path reads are identified separately.

| Scenario | Upstream | Browser | D | Max gap B / D (s) |
| --- | ---: | ---: | ---: | --- |
| Matched ten retries, 10 s or no-store, new decision | 10 | 10/10 | 10/10 | 60 / 61 |
| 1 h, 10 s, 30 s, no-cache or no-store, aligned or 18 s offset | 60 | 60/60 | 60/60 | 60 / 60 |
| Same, display drifts one second per poll | 60 | 60/60 | 59/59 or 60/60 | 60 / 61 |
| 1 h, 120 s, aligned or drifting | 30 | 30/30 | 59/59 or 60/60 | 120 / 60 or 61 |
| 1 h concurrent calls, 10 s | 60 | 60/60 | 60/60 | 60 / 60 |
| Display first, browser restart at +59, no-store | 60 | 59/60 | 60/60 | 60 / 60 after first miss |
| 6 min, relay restart at +10 | 6 | 6/6 | 5/6 | 60 / 60 after restart |
| 6 min, upstream 429 with 140 s delay | 5 | 4/5 | 3/6 | 200 / 240 |
| 6 min, one upstream 503 | 6 | 5/6 | 5/6 | 120 / 120 |
| Creation, update, cancellation and expiry | 5 | 5/5 | 7/7 including notices | 60 / 60 |

Display first with no-store can delay the browser until its next attempt.
Relay restart keeps the deadline but loses in-memory decisions. No
automatic recovery claim applies to a provider that stays unavailable.
A fixture with a warning issued 0.01 s after refresh reached the sleeping
controller model at second 61 including a modeled one-second dispatch.
A separate Ubuntu Dev transient path test took 20 and 21 ms to deliver
two harmless file events. Neither measured physical monitor wake latency.
A missed cancellation notice following an outage was found and fixed
with a pending recheck on the next successful acquisition.

Tested the unchanged release behind disposable nginx in Chromium and
Firefox with mock weather and sequential browsers. Both showed no active
alerts for a valid empty feed and unavailable after relay shutdown.
Rocky isolated role checks covered syntax, explicit limits, idempotency,
rollback and recovery. Ubuntu Dev exercised the ACL and service sandbox
fixtures. The optional GNOME schema fixture was absent.

### Mixed CAP collections during final review

An isolated Actual Tornado Warning returned HTTP 200 to both consumers.
Adding a Test or Exercise feature produced two 502 responses and no wake
notice. The relay was rejecting the whole collection before the browser
could filter it. No live incident was inferred from these fixtures.

The corrected reducer validates all three classifications before ignoring
excluded messages. Mixed collections now preserve actual deadlines in
either order and send a notice. Test-only collections produce no wake.
Only actual public updates and cancellations change referenced warnings.
Unknown or malformed classifications produce an unavailable result and
preserve a previously delivered warning until its verified deadline.
All 17 shared acquisition tests passed in isolation. Production verification
remains pending.

### Shared acquisition reprovisioning preflight — stopped before changes

Ubuntu Dev, GitHub and Rocky matched 99a9c90 with clean initial trees.
Rocky confirmed the single target, Wi-Fi identity, independent SSH access,
Ansible ping and root escalation. The 094ab66 dashboard returned HTTP 200.
Wayland, the kiosk supervisor, Firefox and both loopback services were active.
No units failed. The kiosk ACL guard confirmed read and write denial across
eight adapters. The timer was disabled, service inactive, path not installed
and gate absent. Preflight memory was 5,203 MiB available with zero swap
used. Hosting and relay memory readings were 4,018,176 and 14,569,472 bytes.

Portal check mode returned six OK, zero changed and 19 skipped. It skips
the installation block. Installed relay bytes matched 84a393e. The parser
was absent as expected. Updating the tools restarts both the relay and
dedicated nginx. A separate mode discrepancy stopped provisioning.
The role enforces 0750 on /run/glass-onion, but the live directory and
the systemd RuntimeDirectoryMode are 0755 with RuntimeDirectoryPreserve=no.
A restart could recreate the mismatch and make the next run report changes.
Review aligning the nginx unit with the role before resuming. No changes
were applied. Repeat convergence, notification ownership, shared decisions
and acquisition timing remain untested in production. The recovery SSH
connection was closed after a fresh privilege check and final health checks.

### Portal convergence correction — isolated only

Added RuntimeDirectoryMode=0750 and separated relay and hosting restart
inputs. Existing managed installs now preview file and permission drift
and identify restart decisions. First-install preview remains preflight only.
The Rocky fixture passed initial creation, 0755 reconciliation, isolated
and combined restart decisions, failed candidate protection and zero-change
repeats. Package and systemd actions were substituted in this fixture.

On Ubuntu Dev an extracted nginx 1.24 binary ran as www-data in a transient
unit on an ephemeral loopback port. Startup and restart both produced
www-data:www-data mode 0750, matching PID files, an unprivileged worker and
successful fixture HTTP. A sentinel disappeared across restart, proving
recreation. Chromium and Firefox passed the separate packaged release test.
No production changes or reboot occurred. The next production pass needs
both dedicated restarts approved, followed by repeat provisioning with
stable PIDs and a later supervised reboot check.

### Supervised shared acquisition reprovisioning — December 25, 2026

Ubuntu Dev, GitHub and Rocky matched f3f1ee1 with clean starting trees.
Rocky used strict host keys, inventory escalation and a single glass-onion
limit. Independent SSH recovery remained open. Before changes the relay,
nginx unit, display reader and timer hashes matched 84a393e. The previous
revision and release archive remain available for authorized rollback
using the [hosting runbook](../runbooks/glass-onion.md#shared-alert-acquisition-acceptance).
Preserve the acquisition deadline and keep the display disarmed throughout
rollback. Reverting the application symlink alone cannot undo this change.

| Role | Preview changed | Applied changed | Repeat preview | Repeat live |
| --- | ---: | ---: | ---: | ---: |
| Portal | 3 | 3 | 0 | 0 |
| Display | 2 | 2 | 0 | 0 |

Counts are Ansible tasks. Both passes matched their previews. Portal
installed the parser, relay and dedicated nginx unit and reconciled
www-data:www-data from 0755 to 0750. Relay PID 1037 became 64565 at
16:51:35 CST and nginx PID 1151 became 64824 at 16:51:38. The PID file
matched the master. Worker 64826 and the master ran as www-data. Both
service PIDs remained stable across repeat provisioning.

Display installed warnings_feed.py, the timer and static path definition.
Installed hashes matched the approved sources including the dynamically
rendered bus bind. The service retained tmpfs home isolation, strict
filesystem protection and NoNewPrivileges. The path is pulled in by the
timer and gated by the absent enabled file. No activation or display
operation was requested. Wrong-point and extra-argument probes returned
400. No synthetic warnings or forced upstream acquisitions were used.

### Production shared decisions while disarmed

Five natural browser cycles were sampled in Central time through the
installed warning reader. Read only after the persisted gate advanced
and while it still prohibited upstream acquisition. No controller tick,
local refresh loop or independent upstream poll ran. Peer socket ownership,
relay marker and configured release point checks applied. The notice file
was empty, mode 0644 and owned by the dynamic relay identity inside its
mount namespace (nobody:nogroup on the host).

| Gate opens next | Sample CST | Acquired CST | Source | HTTP | Age or retry | Result |
| --- | --- | --- | --- | ---: | --- | --- |
| 16:55:44.129 | 16:55:02 | unavailable | cached-error | 502 | retry 42 s | unverified |
| 16:57:44.754 | 16:57:03 | 16:56:45.480 | decision | 200 | age 20 s | verified, zero active events |
| 16:58:45.494 | 16:58:04 | 16:57:45.806 | decision | 200 | age 20 s | verified, zero active events |
| 16:59:45.813 | 16:59:05 | 16:58:46.194 | decision | 200 | age 20 s | verified, zero active events |
| 17:00:46.200 | 17:00:05 | unavailable | cached-error | 502 | retry 42 s | unverified |

The sampled deadlines advanced by 120.625, 60.740, 60.319 and 60.387
seconds, consistent with the 60-second floor. The journal recorded browser
acquisition at 16:51:43, invalid-response at 16:53:44, recovery at 16:56:45
and another invalid-response at 16:59:46. No local-gate or upstream-limit
429 was observed. The 502s are unavailable, never an all-clear. Raw upstream
directives and the exact validation failure are not exposed. All successes
had collection time 16:56:09. An unchanged timestamp at 16:59:46 would
exceed the 180-second limit, but the rejected timestamp is unknown.
Keep freshness checks intact. Investigate before scheduler acceptance.

Final checks confirmed the original 094ab66 release, HTTP 200, both
dedicated services enabled and active on loopback, masked vendor nginx,
unchanged Wayland session, Firefox and supervisor, fresh SSH and Ansible
root access, unchanged I2C ACL digest and effective kiosk denial. No failed
units. Timer disabled, path static and inactive, service inactive without
a start timestamp and gate absent. nginx and relay peak memory measured
2.87 and 26.01 MiB with 0.077 and 1.599 CPU seconds respectively.
Independent recovery SSH closed after access verification.

### Collection clock investigation — isolated correction only

The [NWS schema](https://api.weather.gov/openapi.json) 3.15.0 identifies
updated as the last change to the active collection. It promises no
three-minute update cadence. The dashboard already accepts repeated
timestamps. The relay parser rejected older collections, relay decisions
expired at updated plus 180 seconds and the display independently rejected
older changes. The following deterministic reconstruction kept HTTP
responses fresh, with a fixed change at 16:56:09 CST and reads 18 seconds
after acquisition. Each cell gives browser and display HTTP status codes.

| Seconds since change | f3f1ee1 | Working tree |
| ---: | --- | --- |
| 36 | 200 / 200 | 200 / 200 |
| 96 | 200 / 200 | 200 / 200 |
| 157 | 200 / 200 | 200 / 200 |
| 217 | 502 / 502 | 200 / 200 |

This proves the defect can explain the sequence. Neither rejected
collection nor its HTTP metadata was retained in production, so the
specific historical reason remains unknown. No live probes were added.
The candidate now separates ordering from representation age, preserves
the origin and wake bounds and reports fixed failure categories with
sanitized acquisition metrics. The deployed revision still uses the old rule.

Concurrent simulated readers both succeeded for empty and active feeds
over one hour and 24 hours with respectively 60 and 1,440 upstream
acquisitions per scenario. The original CAP, failure and fairness cases
still pass. Both sequential browsers accepted a day-old change timestamp
on a fresh empty response and showed unavailable with the mock relay down.

### Timestamp correction — production observation, December 25, 2026

Ubuntu Dev, GitHub and Rocky matched b365afc. Both checkouts were clean
before provisioning. Validation included 65 passing Python tests, one
optional GNOME schema skip, sequential browser checks and isolated Rocky
lifecycle tests. The pre-change parser, relay and reader matched f3f1ee1.
Keep that revision and the persisted acquisition deadline for rollback
under the hosting runbook. No frontend release change was required.

Rocky used strict host keys and an explicit glass-onion limit. Portal
preview and live each changed two tasks (parser and relay copy, then
relay restart at 17:20:30 CST, PID 64565 to 73062). Display preview and
live each changed one task (warnings_feed.py). All three installed hashes
matched b365afc. Both repeat previews and both repeat live runs changed
zero tasks. nginx PID 64824 and the new relay PID stayed stable.

The installed reader sampled only inside closed gate windows following
natural browser acquisitions. All 18 consecutive samples were HTTP 200
decision results, verified, zero active events, no qualifying warning
and no error category. Times are CST. Lag is measured at original receipt.
Age is the HTTP age at observation. The last column is the next permitted
acquisition deadline. The smallest deadline increment was 60.112 seconds.
Response completion times vary with transit and are not request starts.

| Observed | Acquired | Collection changed | Lag s | Age s | Gate opens |
| --- | --- | --- | ---: | ---: | --- |
| 17:22:12 | 17:21:54.040 | 17:21:18 | 36.040 | 20 | 17:22:53.721 |
| 17:23:13 | 17:22:54.390 | 17:22:14 | 40.391 | 20 | 17:23:54.049 |
| 17:24:14 | 17:23:55.503 | 17:22:14 | 101.504 | 21 | 17:24:54.398 |
| 17:25:13 | 17:24:55.022 | 17:22:14 | 161.022 | 20 | 17:25:54.510 |
| 17:26:13 | 17:25:55.311 | 17:25:41 | 14.311 | 19 | 17:26:55.025 |
| 17:27:14 | 17:26:55.830 | 17:26:49 | 6.831 | 20 | 17:27:55.318 |
| 17:28:14 | 17:27:56.176 | 17:26:49 | 67.176 | 19 | 17:28:55.838 |
| 17:29:16 | 17:28:57.790 | 17:26:49 | 128.791 | 21 | 17:29:56.185 |
| 17:30:15 | 17:29:57.424 | 17:29:41 | 16.424 | 20 | 17:30:56.800 |
| 17:31:15 | 17:30:57.736 | 17:29:41 | 76.736 | 19 | 17:31:57.432 |
| 17:32:16 | 17:31:58.427 | 17:31:14 | 44.427 | 20 | 17:32:57.742 |
| 17:33:17 | 17:32:58.721 | 17:31:14 | 104.721 | 20 | 17:33:58.433 |
| 17:34:17 | 17:33:59.051 | 17:33:38 | 21.052 | 19 | 17:34:58.729 |
| 17:35:18 | 17:34:59.336 | 17:33:38 | 81.336 | 20 | 17:35:59.057 |
| 17:36:18 | 17:35:59.686 | 17:35:48 | 11.686 | 20 | 17:36:59.344 |
| 17:37:18 | 17:37:00.085 | 17:35:48 | 72.086 | 19 | 17:37:59.693 |
| 17:38:19 | 17:38:01.234 | 17:35:48 | 133.235 | 20 | 17:39:00.092 |
| 17:39:19 | 17:39:00.564 | 17:35:48 | 192.564 | 20 | 17:40:00.242 |

The extended observation confirmed an unchanged collection beyond 180 s.
Sampled relay logs for rows 1, 15 and 16 showed ttl_s=5, policy=none
and header reuse budgets of 3, 4 and 4 seconds. Other rows did not expose
cache directives. No 429, 502 or genuine provider outage was observed.
Outage retention and late-wake rejection were tested in isolation only.
No independent upstream request, synthetic alert or scheduler tick was used.

Final checks confirmed HTTP 200 on 094ab66, both services active and
enabled on unchanged loopback listeners, masked vendor nginx, runtime
www-data:www-data mode 0750, Wayland session 1, Firefox 2340, supervisor
2306 and GDM 1382 unchanged. No failed units. Relay peak memory 26.23 MiB
and cumulative CPU 3.43 s. Raw I2C denial and ACL digest unchanged.
Timer disabled, path static, both inactive, no service start and no gate.
Fresh SSH, Ansible ping and root escalation passed before recovery SSH closed.

### Activation preflight only — December 25, 2026

At b365afc, Rocky confirmed one display target, strict SSH access, root
escalation, the expected runtime hashes and effective kiosk I2C denial.
The active Wayland seat and LG display were identified dynamically.
At 17:45:53 CST the monitor was awake at 65, with solar target 39.
A gated preflight decision returned HTTP 200, age four seconds and
no qualifying warning. This was a read-only sample outside the scheduler.

Status changed nothing. Enable check mode passed the guards and predicted
two changes (gate and timer). Automatic approval review blocked the live
command before execution. Brad then explicitly chose to leave scheduling
disarmed at 65. The observer had no new scheduled evaluation to measure.
No live idempotency, scheduled warning delivery, brightness transition or
resource acceptance is claimed. The earlier 18 reader samples are separate.

At 17:48:54 CST the restricted reader still measured 65 with Mutter mode 0.
The inactive policy calculated 38 with the next anchor at 18:28 (25).
The 22:00 display shutdown cannot run while disarmed. No hardware write
or recovery action was necessary. The timer was disabled, path static,
service inactive and gate absent. No timer trigger or service start was
recorded. Dashboard HTTP 200, both hosting services, Firefox, supervisor
and administrative access remained healthy with no failed units.

### Supervised activation retry — evening preflight

Brad reauthorized activation and confirmed a visible live dashboard.
At 20:09 CST Ubuntu Dev, GitHub and Rocky matched b365afc and the explicit
display limit selected only glass-onion. Both Linux hosts resolved the
expected IPv4 address but failed neighbor resolution. Rocky SSH and Ansible
reported no route to host, and direct workstation SSH timed out. A local
dashboard can continue to run offline. The cause was not established.
No activation was attempted without verified administration and recovery.
The offline policy calculation at 20:11 was 18 with shutdown at 22:00.
This calculation gives no evidence of actual monitor state.

### Incident review after Brad's manual reboot — December 25, Central time

Brad reported a dashboard frozen around 18:40. The previous boot began
at 14:53:35. Between 18:00 and the last entry there were six Wi-Fi
beacon losses (last 18:33:53), but no recorded disconnect. The browser
relay logged a connection failure at 18:00:17 and HTTP 200 at 18:16:25
and 18:31:31. At 18:39:18 perf reduced its sampling rate after a slow
interrupt. Both the journal and sysstat end at 18:40:04 after successful
accounting. The last interval averaged 82.55% CPU idle and 0.04% I/O
wait. About 5.09 GiB was available with zero swap used or blocked tasks.

No corresponding OOM kill, hung task, GPU reset, storage error, suspend,
resume, desktop failure, Firefox crash, supervisor restart or production
service stop was recorded. There is no orderly shutdown sequence. At
20:16:03 a new boot began. Journald replaced a corrupt or unclean journal.
Relay and hosting started at 20:16:08–09, kiosk supervision at 20:16:13,
Wi-Fi activated at 20:16:15 and the browser acquired HTTP 200 at 20:16:17.

The missing ten-minute samples alongside the frozen local clock and failed
remote access favor a host-wide stall over Wi-Fi or browser failure alone.
The gap cannot establish the trigger or exact failure time. The scheduler
was disarmed during the incident. No corrective action taken in this review.

### Supervised activation — December 25, 2026 CST

After verifying access, the hardware guard and a fresh decision, started
read-only observation before enabling b365afc from Rocky for glass-onion
alone. Check and apply each reported two changes (gate and timer). Status,
repeat check and repeat enable reported zero. Timer and dependent path
active from 20:19:58. Preflight brightness 65. No manual overrides.

All 22 journal completions matched timer triggers. Every row had hardware_ok
true, awake control, Mutter 0, verified decision HTTP 200, no diagnostic
error and no critical warning. No notice modification or path-triggered run.
At 20:21:22 the extra timer trigger followed a snapd-requested systemd
reload by three seconds. Other gaps were 60–61 seconds. NeedDaemonReload
reported yes despite matching loaded timing and sandbox properties. No
manual reload. Check unit drift separately. Successive relay gate deadlines
advanced 60.27–60.99 seconds. No additional upstream polling. Mean elapsed
829 ms, CPU 288 ms, maximum peak 14.91 MiB. Lag measured at acquisition.

| Evaluation | Scheduled/target/read | Acquired | Collection lag s | HTTP age s | Wall ms | CPU ms | MiB |
|---|---|---|---:|---:|---:|---:|---:|
| 20:20:02 | 18/18/18 | 20:19:19.599 | 74 | 44 | 1767 | 467 | 14.63 |
| 20:21:03 | 18/18/18 | 20:20:19.906 | 134 | 45 | 693 | 271 | 14.41 |
| 20:21:22 | 18/18/18 | 20:21:20.302 | 194 | 3 | 651 | 207 | 14.64 |
| 20:22:23 | 18/18/18 | 20:22:21.636 | 256 | 3 | 680 | 259 | 14.86 |
| 20:23:24 | 17/17/17 | 20:23:21.029 | 49 | 5 | 1745 | 453 | 14.88 |
| 20:24:24 | 17/17/17 | 20:24:21.365 | 109 | 4 | 649 | 234 | 14.56 |
| 20:25:25 | 17/17/17 | 20:25:22.124 | 25 | 5 | 719 | 290 | 14.43 |
| 20:26:26 | 17/17/17 | 20:26:22.706 | 5 | 5 | 695 | 278 | 14.45 |
| 20:27:27 | 17/17/17 | 20:27:23.060 | 65 | 5 | 678 | 262 | 14.59 |
| 20:28:28 | 17/17/17 | 20:28:23.344 | 35 | 6 | 690 | 264 | 14.59 |
| 20:29:29 | 17/17/17 | 20:29:23.658 | 96 | 7 | 688 | 267 | 14.55 |
| 20:30:30 | 17/17/17 | 20:30:24.170 | 24 | 7 | 686 | 265 | 14.64 |
| 20:31:31 | 17/17/17 | 20:31:24.921 | 7 | 8 | 691 | 265 | 14.41 |
| 20:32:32 | 17/17/17 | 20:32:25.193 | 43 | 8 | 682 | 264 | 14.46 |
| 20:33:33 | 17/17/17 | 20:33:25.465 | 103 | 9 | 679 | 263 | 14.68 |
| 20:34:34 | 17/17/17 | 20:34:26.039 | 47 | 10 | 687 | 263 | 14.66 |
| 20:35:35 | 17/17/17 | 20:35:26.449 | 59 | 10 | 672 | 256 | 14.91 |
| 20:36:36 | 17/17/17 | 20:36:26.806 | 34 | 11 | 688 | 263 | 14.52 |
| 20:37:37 | 17/17/17 | 20:37:27.185 | 94 | 11 | 695 | 276 | 14.36 |
| 20:38:38 | 16/16/16 | 20:38:27.463 | 3 | 12 | 1736 | 442 | 14.64 |
| 20:39:39 | 16/16/16 | 20:39:28.449 | 60 | 12 | 676 | 261 | 14.71 |
| 20:40:40 | 16/16/16 | 20:40:29.053 | 56 | 12 | 684 | 262 | 14.71 |

Independent readback at 20:40:50 confirmed 16, awake. Next anchor 21:00
at 15, off at 22:00. SSH and Ansible elevation worked, eight adapter ACLs
unchanged, dashboard HTTP 200, no failed units. Wayland session, supervisor,
Firefox, GDM, nginx and relay retained their post-reboot identities.

### Supervised monitor sleep and recovery — December 25, Central time

Brad accepted the earlier gradual evening transitions. Before sleep the
LG panel read 15, Mutter reported 0 and weather was verified without a
critical warning. Confirmed a separate 95-second transient system timer
waiting to restore automatic control during the scheduled awake period.

At 20:56:38 the controller applied a temporary sleep override. Mutter
reported 3 at 0, 15, 30, 45 and 59 seconds. The scheduler ran successfully
at 20:56:56. Weather stayed verified with critical priority intact. At
20:57:38 the managed auto command cleared the override and requested wake.
By 20:57:43 Mutter reported 0, monitor discovery succeeded and restricted
DDC readback matched the scheduled 15. HDMI reported connected. Stopped
the unused fallback timer at 20:57:53 and verified no transient units
remained. The 20:57:57 scheduled evaluation confirmed 15 and verified
weather HTTP 200 without a manual override.

The same Wayland session, Firefox, supervisor, hosting and relay processes
remained active. Dashboard HTTP 200, no failed units. Timer and path remain
active for the overnight schedule. Brad confirmed the monitor went
completely dark without a no-signal warning and returned to the dashboard
in the correct portrait orientation. The supervised test passed physical review.

### Overnight acceptance — December 25–26, 2026, America/Chicago

**Physical acceptance.** Brad confirmed automatic shutdown and morning wake
on the mounted display. He had already accepted gradual evening dimming and
the controlled 60-second test. He preferred 12 to 16 and also compared 10
with higher brightness. The temporary trials ended in automatic mode.
No new evening level has been selected or installed.

**Read-only evidence.** Rocky inspected 21:00 through 06:49:30 CST.
The same boot began at 20:16:03, following the previous boot's last
record at 18:40:04. No further boot, suspend, OOM kill, GPU reset, storage
error or comparable stall appeared. The controller finished 586 of 586
starts with a maximum start gap of 61.005 seconds and mean elapsed time of
607 ms. Of those, 417 finished between 22:00 and 05:00. Sleep started at
22:00:10 and logged sleep requested verified at 22:00:13. Wake started at
05:00:14 and logged awake verified at 05:00:21.

The controller record at 06:49:08 showed verified HTTP 200, age one
second, no critical warning, no override and hardware 35 matching target.
HDMI was connected. At 06:51:24 the restricted read confirmed the LG at 35
with Mutter 0. Replaying the installed solar policy gives 20 at 05:00,
24 at 05:30, 28 at 06:00, 32 at 06:30 and 35 at 06:49, then 40 at 07:30
and 65 at 08:30. These are calculated values, not archived DDC samples.

The relay recorded 41 display decision successes and three errors, plus
41 browser acquisitions and two errors. At 21:39 the browser rejected an
eight-second-old response with a five-second lifetime. The display received
the cached 502 at 21:39:37. Both recovered at 21:40:02. At 06:00:44 a
connection failure returned 503 to both. A local 429 at 06:01:38 requested
one second of backoff. Both succeeded at 06:01:45. Failures leave weather
unverified. No all-clear inferred. Relay logging coalesces identical outcomes
for 900 seconds. The controller compares provider state after acquisition
and overwrites the last snapshot. Exact per-tick verification totals cannot
be reconstructed. The two short gaps (25 and 7 seconds) coincide with
recovery, consistent with path activation. The notice mtime was 06:01:45.
No trigger identity audit or evidence of a critical weather wake.

Hosting, relay, GDM, supervisor and Firefox retained their evening PIDs.
Seat 0 remained in the same kiosk Wayland session. Dashboard HTTP 200,
no failed units, no service restarts observed. Uptime 10 h 33 min. Latest
evaluation CPU 449 ms, peak 14.49 MiB. Host available memory 5123 MiB,
swap unused. Sysstat averaged 93.23% idle before midnight and 95.11% after.
The display timer, service and path still reported NeedDaemonReload=yes.

Review 93 beacon-loss events, a Realtek power-mode warning at 01:38:42
and reauthentication at 03:18:23–24 without a logged disconnect. Intel
hotplug workqueue warnings occurred overnight and near wake. ACPI reported
an unresolved firmware symbol at 05:00:16. One i915 pipe A atomic update
failed at 06:20:53. These observations do not establish the cause of the
earlier freeze. No remediation, hardware writes or extra provider polling. A follow-up at
06:53:37 confirmed verified weather, scheduled and measured 35 and zero
failed units.

## Lessons Learned

Installation does not revoke active seat ACLs. The controller must keep
the timer disarmed until effective denial is independently established.

## Next Steps

Review controlled critical weather wake, evening brightness, cold starts,
outage recovery, the previous freeze, watchdog options and the reload indication.

## Notes

Automatic scheduling remains enabled. Temporary brightness comparisons
and the sleep override ended without permanent schedule changes.
