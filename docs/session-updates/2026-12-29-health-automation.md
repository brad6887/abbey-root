---
title: "Abbey Health — Morning collection and Force Refresh"
description: "Share a bounded collection and publication path between the operator and the controller timer."
date: 2026-12-29
status: pending
reviewed: false
session: health-automation
journal: "content/journal/2026/2026-12-29-health-automation.md"
tags:
  - Abbey Root
---

# Abbey Health — Morning collection and Force Refresh

## Objective

Automate the approved seven-system report with two morning windows and a targeted operator refresh.

## Definition of Done

Accept one supervised production round before enabling one timer. Preserve the commissioned dashboard and credentials.

## Summary

The [runbook](../runbooks/health-observe.md) defines scheduling, Force Refresh, the future restricted action boundary and rollback. Brad confirmed that the physical kiosk displays the commissioned report and shows expired checks as Stale.

## Accomplishments

- Approved scope covers availability and failed units on all seven enrolled systems plus Edge DNS. No discovery, automatic retry or catch-up.
- The collection account owns the evidence and runs a bounded oneshot. A 0600 local socket hands the assembled report to a short-lived health-out worker under systemd. SSH uses the original restricted key and strict pin without an agent. No new credentials.
- Both manual selections share the round lock, verifier, per-check four-hour limits and one publication attempt. The CLI separates measurement from delivery. No Clyde action or dashboard changes.

## Validation

- 100 Python health tests including 16 scheduler and refresh tests, 12 CLI context tests and 11 portal tests passed. Both observation playbooks and the lifecycle playbook passed syntax checks.
- Disposable systemd socket acknowledgement and isolated restricted SSH delivery passed, including replay rejection, expiry, withdrawal and recovery. All 10 focused browser tests passed.
- Calendar analysis preserved 05:45 and 09:30 local time across both 2027 Central DST transitions. No competing fixed job was identified.
- Both repository validations, backlog, metadata, privacy, whitespace and 34 documentation checks passed. A pre-existing September metadata warning remains.

## Impact

Abbey Root 232d418 introduced the workflow. Rocky denied direct execution of the home-directory launcher (203/EXEC) before any observation or publication. Brad approved the correction. Commit 924d03594f627a7a2f9de9bfd0ee077bc4a765c6 invokes the same CLI with system Bash. GitHub, development and Rocky match. No security policy was changed.

The supervised service ran once after all preflights passed. Fifteen distinct executions were verified, including six remote connections and one local controller check. All seven failed-unit counts were zero. Edge DNS was Healthy at 06:45:22.296 CST. There were no retries. Measurement times below are December 29 CST.

| System | Availability | Failed units |
|---|---|---|
| Ubuntu Dev | 06:44:55.809 | 06:45:09.668 |
| AI Worker | 06:44:57.283 | 06:45:11.249 |
| Rocky Ansible | 06:44:58.520 | 06:45:12.538 |
| Edge | 06:45:00.030 | 06:45:14.062 |
| Sensor | 06:45:04.324 | 06:45:18.275 |
| Sites | 06:45:05.847 | 06:45:19.921 |
| Glass Onion | 06:45:08.203 | 06:45:22.025 |

One publication advanced revision 1798524132264 to 1798548322355 at 06:45:23.444 CST. Receiver history retained 15 entries. Independent deadlines span 10:44:54.941 through 10:45:22.276. The Central-day publication expires December 30 at midnight. All 15 earlier rows were Stale before the run.

The no-store production GET matched the assembled checks including timestamps and deadlines. An isolated Firefox profile verified all seven deployed cards, 15 original timestamps and Unknown overall health, scrolling and navigation. The physical kiosk and display remained active with settings untouched. Traffic, Calendar, portal and NWS process IDs were unchanged. No HERE requests, Clyde changes or additional live refreshes were used.

The permanent timer is enabled and waiting. Both effective schedule entries were verified. Next at activation were December 29 at 09:30 and December 30 at 05:45 CST. No catch-up occurred. The non-restarting collection service exited 0 and is idle. The private publisher socket accepted one connection. Repeated Ansible checks reported zero changes. The protected evidence digest stayed unchanged after browser reads and timer enablement. The temporary permit was removed. No reboot was performed.

## Lessons Learned

Manual and scheduled rounds need the same exclusive lock. A durable day marker also prevents a restarted service repeating an interrupted slot.

## Next Steps

Verify the first unattended runs and review coverage separately.

## Notes

Disable only the collection timer through the runbook. Preserve receiver history, active reader, publisher credentials and original timestamps.
