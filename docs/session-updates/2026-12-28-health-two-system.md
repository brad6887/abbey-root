---
title: "Abbey Health — Two-system live retention acceptance"
description: "Verify two independent failed-unit measurements on the controller and check the seven-system report."
date: 2026-12-28
status: complete
reviewed: false
session: health-two-system
journal: "content/journal/2026/2026-12-28-health-two-system.md"
tags:
  - Abbey Root
---

# Abbey Health — Two-system live retention acceptance

## Objective

Test [independent retention](2026-12-28-health-retention.md) with one authorized read-only failed-unit observation each on Ubuntu Dev and AI Worker.

## Definition of Done

Keep both verified results intact with separate deadlines and preserve the other five gaps in the local report.

## Summary

Brad accepted the December 28 results and evidence preservation for this session.

Brad accepted the retention implementation. GitHub and Rocky advanced by fast-forward to the reviewed retention (410b4db) and AI Worker enrollment (7043202) commits. Ubuntu Dev kept its original assignment. Only those two systems are enrolled.

## Accomplishments

Both supported preflights selected one inventory host and one registered task each. Strict host trust, non-root access, interpreter, synchronized clocks, callback, converter, private storage and exclusive access passed before collection. Each command ran once without facts, escalation or retries.

Times are Central standard time on December 28, 2026. Deadlines fall on December 29.

| System | Failed units | Issued | Measured | Verified | Evidence deadline |
| --- | ---: | --- | --- | --- | --- |
| Ubuntu Dev | 0 | 20:55:13.842 | 20:55:14.504 | 20:55:14.562 | 00:55:13.842 |
| AI Worker | 0 | 20:55:44.633 | 20:55:45.348 | 20:55:45.403 | 00:55:44.633 |

## Impact

The local schema 3 report preserved both counts, measurement times and deadlines. Rocky Ansible, Edge, Sensor, Sites and Glass Onion had no observations. Overall health remained Unknown for every system. No live report left the controller.

## Validation

- Both commands exited successfully. Each independent consumer verified complete single-target coverage. Distinct execution identities matched their own intents, registered results and protected records. Receipt and generation times followed each measurement.
- Ubuntu Dev's verified file and combined four-file SHA-256 checksums matched before and after AI Worker. Both protected reads passed. Legacy evidence remained unchanged.
- All 60 health tests passed before and after enrollment, including fictional replay, failure isolation and expiration cases. Ansible syntax, Abbey validation, backlog, documentation, privacy and whitespace checks passed.
- A fictional Glass Onion transformation showed two Healthy checks and five missing results with incomplete overall coverage.

## Lessons Learned

The second write preserved the first measurement byte for byte. The four-hour limits run independently, and the daily view also requires a same-day reading.

## Next Steps

Review the next target's identity, clock and trust before separately approved enrollment. Availability, service and backup checks, compatible history and authenticated publication remain open.

## Notes

See the [technical contract](../architecture/HEALTH_SNAPSHOT.md). No recurring collection or dashboard changes were enabled.
