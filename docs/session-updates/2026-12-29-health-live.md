---
title: "Abbey Health — Supervised production commissioning"
description: "Fifteen verified observations reached the production reader through one restricted publication."
date: 2026-12-29
status: pending
reviewed: false
session: health-live
journal: "content/journal/2026/2026-12-29-health-live.md"
tags:
  - Abbey Root
---

# Abbey Health — Supervised production commissioning

## Objective

Commission one supervised production report under the [health contract](../architecture/HEALTH_SNAPSHOT.md).

## Definition of Done

Validate authenticated installation, the loopback endpoint, seven cards and withdrawal. Brad subsequently confirmed that the physical kiosk displays Abbey Health correctly and that expired measurements appear as Stale.

## Summary

Rocky advanced to Abbey Root 74d30842dac8738d2795736b1ab26eaa5bd47f2d. Glass Onion validated and activated 45cd8f38e41224fee02c8d8a9f5439a3606e6218 from a clean export built with Node 24.18. The release SHA-256 was `b5287ec3d7b909ae654880ef1bd380fefa3bec7d4af4ee8566cffb4db4e8adda`. No schedule was created.

## Accomplishments

- Installed the signed Ubuntu Node 22.22.1+dfsg+~cs22.19.15-1ubuntu1 runtime and matched the compiled validators to the application source. The dependency transaction added 18 packages with no upgrades or removals.
- Scoped Ansible plays provisioned locked identities. Rocky's health-out owns a private Ed25519 credential and uses a root-controlled host pin. Verified the LAN source at the receiver. The root-controlled grant limits health-in to the fixed receiver and excludes forwarding. Wrong key, wrong pin, shell, command, file access and forwarding checks confirmed the restrictions.
- Initialized empty state explicitly. The protected file is health-in:health-read 0640 under 0750. The www-data socket is 0600. The dynamic reader has health-read membership, a private network and a pinned receiver UID. Missing publication returned empty 503. The disabled portal returned 404 and Settings alone started no acquisition.
- All fifteen preflights passed. Each invocation ran once and independently verified with complete coverage and a distinct execution ID. After each observation the other fourteen protected record hashes matched. The records retain full execution and verification times.

All times are December 29 CST, with measurement followed by expiry. Six remote availability results were Reachable. Rocky passed locally. Every failed-unit count was zero.

| System | Availability | Failed units |
|---|---|---|
| Ubuntu Dev | 00:00:13.349 → 04:00:12.689 | 00:01:03.081 → 04:01:02.216 |
| AI Worker | 00:00:20.160 → 04:00:19.462 | 00:01:09.103 → 04:01:08.143 |
| Rocky Ansible | 00:00:28.170 → 04:00:27.717 | 00:01:16.967 → 04:01:16.492 |
| Edge | 00:00:34.825 → 04:00:34.138 | 00:01:24.225 → 04:01:23.532 |
| Sensor | 00:00:44.083 → 04:00:40.589 | 00:01:33.297 → 04:01:29.946 |
| Sites | 00:00:49.605 → 04:00:48.919 | 00:01:39.492 → 04:01:38.800 |
| Glass Onion | 00:00:56.619 → 04:00:55.324 | 00:01:46.682 → 04:01:45.513 |

Edge DNS was Healthy at 00:01:51.949, expiring at 04:01:51.930. The controller assembled schema 3, definition 3, cohort 1 at 00:02:12.264. The first and only publication installed revision 1798524132264 at 00:02:13.063. Envelope and projection hashes matched independently. All fifteen record hashes survived delivery. The report expires December 30 at midnight CST. Each observation expires earlier.

## Impact

The gate opened after private reader validation. The portal remains on loopback. Production Firefox testing used an isolated profile over a private socket to the appliance. All seven cards, fifteen timestamps, individual results, navigation and scrolling matched. Overall health remains Unknown. The kiosk Firefox process stayed active throughout the deployment. The desktop denied the remote screenshot request and Firefox was absent from the accessibility tree. The private Firefox screenshots for revision 1798524132264 document the deployed app in a separate profile.

## Validation

- 84 health tests, 11 portal tests, two fictional syntax checks, 204 application tests, type checking, lint and release checks. Chromium and Firefox ran 214 tests with 12 skipped. The isolated restricted SSH rehearsal passed receiver idempotence, rejection, recovery and 10 focused browser tests.
- nginx syntax passed. The 1471-byte no-store GET matched the expected projection. POST and HEAD returned 405, wrong origin metadata or missing selector 403, query string 400. The disposable browser clock showed Stale and withdrew current claims at four hours and at day expiry with auto-home disabled. Production clocks and state stayed intact.
- Traffic's protected configuration and runtime links matched. Calendar and commute returned 200. Weather rendered. The additional test browser received NWS 429 during a cached response gap. Relay logs confirmed later browser acquisition 200. NWS, Calendar, portal and commute PIDs stayed unchanged. Display path and kiosk remained active. Stocks and alert interruption were covered by app regressions. No Clyde changes or audio tests on the appliance.
- Both Abbey validations, backlog checks, review, metadata, journal linkage, privacy and whitespace checks passed. All 34 documentation tests passed. The historical September 3 metadata warning remains.

## Lessons Learned

Waiting until after midnight avoided expiring the report during commissioning. An additional test browser shares the existing alert relay rate limit.

## Next Steps

Physical kiosk acceptance is complete. Review cadence and daily publication separately, including how the four-hour limit relates to the morning rotation. Services and backups remain incomplete.

## Notes

Close the gate first through the health_receiver gate tasks and confirm 404. Stop the reader and revoke only its publisher grant if required. Preserve revision history. The [portal runbook](../runbooks/glass-onion.md) governs release rollback to 42e71dd7e2b45b33e703afe53053ac3ddd29684a with the verified matching nginx backup from December 28 at 23:51:43. Keep Traffic paired, restoring matching protected configuration before runtime only if needed. No rollback was performed.
