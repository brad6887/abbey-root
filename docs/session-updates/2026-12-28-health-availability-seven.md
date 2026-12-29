---
title: "Abbey Health — Seven-system availability acceptance"
description: "Verify one local and five remote availability responses while preserving all earlier evidence."
date: 2026-12-28
status: complete
reviewed: false
session: health-availability-seven
journal: "content/journal/2026/2026-12-28-health-availability-seven.md"
tags:
  - Abbey Root
---

# Abbey Health — Seven-system availability acceptance

## Objective

Complete availability acceptance after the [Ubuntu Dev trial](2026-12-28-health-availability-live.md) using Abbey Root 068c2bd and the Glass Onion 61acfe9 report contract.

## Definition of Done

Verify one authorized response for each remaining target. Preserve the original Ubuntu Dev response and all failed-unit evidence.

## Summary

Brad accepted this availability session and its recorded evidence.

All six preflights passed before collection. Rocky matched its explicit local account and controller identity. Five remote targets passed strict SSH trust, identity, non-root administrator access, interpreter and synchronized clock checks. Administrative group membership was checked without escalation. Each invocation selected one registered Ansible ping task with no facts, retries or privilege escalation.

## Accomplishments

Each new execution returned pong and passed complete single-system verification against its own intent. The first row is retained from the earlier session. Times are CST, with controller receipt and verification on December 28 and deadlines on December 29.

| System | Outcome | Receipt | Verified | Deadline | Execution |
| --- | --- | --- | --- | --- | --- |
| Ubuntu Dev (prior) | Reachable | 22:05:52.574 | 22:05:52.617 | 02:05:51.931 | af4cfeb7-b998-41ff-9ac7-3c134a67312d |
| Rocky Ansible | Local check passed | 22:20:05.968 | 22:20:06.009 | 02:20:05.519 | 5c06472a-b14c-4cff-9d9e-4c2bf141609e |
| AI Worker | Reachable | 22:20:13.280 | 22:20:13.322 | 02:20:12.338 | d61a2afc-c054-470c-9f19-4b8242e97e28 |
| Edge | Reachable | 22:20:21.282 | 22:20:21.323 | 02:20:20.610 | df346768-b401-4a50-8037-5dfa60d216cc |
| Sensor | Reachable | 22:20:31.624 | 22:20:31.682 | 02:20:28.109 | 775f5ae1-c955-41ab-91b1-6917746c426d |
| Sites | Reachable | 22:20:38.718 | 22:20:38.759 | 02:20:38.052 | b82bb94b-dc8d-49ab-83d6-e72c99d8ec83 |
| Glass Onion | Reachable | 22:20:46.904 | 22:20:46.956 | 02:20:45.748 | 1bb327a7-17b1-4207-9e39-e0299aff0335 |

## Impact

At 22:21:02.041 CST, Rocky’s local schema 3 definition 2 report retained seven current availability results and seven independently timed failed-unit results. Overall health remains Unknown. No report was delivered to the appliance.

## Validation

- All 71 offline health tests and both fictional Ansible syntax checks passed. No live failure simulations or additional checks ran.
- Compared SHA-256 checksums after each invocation for 32, 36, 40, 44, 48 and 52 earlier files respectively. All matched. The original 32 and the final 56 files also matched after assembly. Legacy evidence remained intact.
- Protected readers confirmed distinct execution identities and original four-hour deadlines. No target was blocked.

## Lessons Learned

The freshness windows overlapped at assembly. The measurements were independent. Each remote reply establishes authenticated execution at receipt. Rocky’s local result establishes only local execution.

## Next Steps

Review functional checks for development services, model serving and the web interface, controller readiness, DNS answers, recent sensor data, website content and dashboard data freshness. Define backup verification, compatible history, cadence and authenticated delivery with expiry and withdrawal separately.

## Notes

See the [availability contract](../architecture/HEALTH_SNAPSHOT.md#independent-availability). Enrollment, schedules, application code and production configuration were unchanged.
