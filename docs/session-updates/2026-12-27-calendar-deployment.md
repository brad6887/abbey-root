---
title: "Glass Onion Calendar production installation"
description: "Install the private reader while preserving the scheduled traffic observation."
date: 2026-12-27
status: pending
reviewed: false
session: calendar-deployment
journal: "content/journal/2026/2026-12-27-calendar-deployment.md"
tags:
  - Abbey Root
---

# Glass Onion Calendar production installation

## Objective

Deploy the accepted Calendar release under explicit approval before Monday’s observation.

## Definition of Done

- Verify read-only acquisition, privacy, recovery and presentation without changing traffic or display behavior.

## Summary

Brad accepted Calendar on the production kiosk on December 27, 2026.
The dashboard and [reader](../runbooks/glass-onion-calendar.md) run
Glass Onion `2c7ff16` with Abbey Root deployment automation `bdc3e15`.
The reader polls one Google Calendar every 15 minutes with read-only
access. Browser navigation reads the private snapshot independently.

## Accomplishments

- Verified the two source digests for 2c7ff16907880ade32817acc069c69f8036262d0 against the release allowlist. Installed a locked identity, isolated dependencies and units. Delivered only the two explicitly approved files individually through strict encrypted streams to a new root-only generation. Sharing the existing reader key couples future rotation across hosts.

## Impact

Baseline dashboard and rollback target f6d0b12e4fe1c46d22c026704d967f25f841cf9a. Prior nginx SHA-256 ca51410f87b644c34ffff5eb5aa0734d09b559da501e34fd082e91ff26b50264 matches the parent of 1d154a2. Retain this configuration for validated rollback. Commute 480cf0c771617a22db855cd588dffce22cb18128 stayed active. The one-time December 28 observer remained scheduled from 05:55 to 07:50 Central.

## Validation

- Initial status and check mode passed. Native nginx -t under the serving identity accepted candidate SHA-256 3adfe7cfc785404ac084188737d5c1e98be1bb96cae9a4ac64d6114ee7d60c06 without promotion. Repeated provision and deploy changed nothing. Baseline available memory 4,997 MiB and free disk 209 GiB. Python 3.14.4, dependencies, unit definitions and existing nginx syntax checked. The protected offline generation check passed under isolated Python. The first Ansible configure attempt failed before selection. Subsequent checks confirmed unchanged ledger counters and stable nginx, NWS, traffic, Firefox and GDM processes with no failed units.

## Release checks

The approved correction 454c1d443899a19bb035626fefa332fe925f08d8
isolates both operator commands. Four infrastructure tests passed, Rocky
fast-forwarded and offline validation selected the protected generation.
Repeat configuration changed nothing. Startup preview selected only the
reader and socket.

The isolated application build passed type checking, lint, 183 application
cases and 180 browser cases. Four optional demand and voice cases skipped.
The original release validator rejected the lazy Calendar pair because
the HTML references only the entry bundle. No switch occurred at this gate.

## Production activation

Brad explicitly authorized deployment ahead of the traffic observation.
The shared verifier correction bdc3e1598402b859145e39612e963e5a68ba737e
on Ubuntu Dev, GitHub and Rocky validates the fingerprinted pair against
the entry import and dependency map. Eleven portal tests passed, including
malformed asset rejection. All three previous archives still passed.
The full isolated build repeated successfully with identical test counts.
Archive SHA-256 094901380776ba79c14a8d7201b67a3d91c061ce23824ce0ea64df36b2b97a81
matched the independent package and Rocky verified retrieval.

Only manifest validation changed in the helper shared with NWS. Rocky
installed that helper separately after check mode and comparison of the Python syntax trees for
the unaffected code. A new provision preview excluded the relay restart.
Native nginx validation passed. Only dedicated nginx restarted. The
dashboard switched atomically to 2c7ff16. Operator validation, reader
startup and proxy activation succeeded. The initial snapshot was ready
at 13:02:22 Central with 72 occurrences. Consecutive reads matched.
POST, query, cross-site and missing marker checks returned 405, 400, 403
and 403 respectively. Reader peak 23.9 MiB of 160 MiB, no restarts.
Proxy peak 2.5 MiB. Approximately 5,002 MiB remained available.

Portal provisioning, dashboard deployment, reader startup and status all
repeated with zero changes. The dashboard and passive commute API returned
200. NWS remained verified, with hardware and target brightness both 65.
No new TCP listeners or failed units. NWS, traffic, Firefox, supervisor
and GDM retained their PIDs. Ledger integrity passed with requests and
units unchanged at 11 daily and 49 monthly. Calendar deployment consumed
no additional HERE requests. The December 28 observation remained scheduled
with the new dashboard and unchanged commute runtime.

The [recovery procedure](../runbooks/glass-onion-calendar.md#health-and-recovery)
can stop Calendar independently. The validated previous dashboard remains
selectable. Rehearsed the actual archives in isolation through upgrade,
rollback and reactivation. Synthetic reader failures recovered offline.
Avoided disrupting the live dashboard or forcing an upstream outage.
Rollback of HTML alone does not withdraw the Calendar endpoint.

## Physical acceptance

Brad enabled Calendar through the production kiosk settings on December 27
and confirmed the Google Calendar label, recent timestamp, correct events
and live weather on the physical display. Six-view navigation, month
timing and tap-through were covered by the browser suite. Individual
physical timing observations were not recorded. A later passive check
reported the same healthy reader PID, zero restarts and unchanged accounting.

## Lessons Learned

The operator filename shadows the Python standard library module when launched with its own directory on the import path. An offline cold import reproduced the collision. Check mode skipped the validation command. Test the exact interpreter flags as well as the helper functions.

## Next Steps

- Review the December 28 observation and monitor sustained memory use.
- Coordinate credential rotation across both hosts until separate keys are in place.
- Test reboot recovery and disruptive live rollback during a separately authorized maintenance window. Both remain outstanding.

## Notes

No event titles, keys, private identifiers or household configuration belong in this record. Preserve rollback releases.
