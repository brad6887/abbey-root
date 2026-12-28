---
title: "Export failed-unit observations offline"
description: "Validate failed-unit evidence without collecting live data."
date: 2026-12-27
status: complete
reviewed: true
session: health-units
journal: "content/journal/2026/2026-12-27-health-units.md"
tags:
  - Abbey Root
---

# Export failed-unit observations offline

## Objective

Test the first export proposed by the [evidence inventory](2026-12-27-health-evidence.md), committed locally as d723f21.

## Definition of Done

- Distinguish verified counts from collection gaps and preserve measurement times without changing lab diagnostics.

## Summary

Brad approved Phase 3A on December 27, 2026. Final offline review accepted the [optional offline converter](../architecture/HEALTH_SNAPSHOT.md#offline-failed-unit-evidence-phase-3a) for synthetic registered task results. No collector or dashboard changes.

## Accomplishments

- Validated expected membership, the successful command shape, unit counts and supplied completion timestamps.
- Exercised a fictional mapping through the existing v2 normalizer without publishing data.

## Impact

Only explicit conversion emits evidence. No raw task text or inventory names appear in output.

## Validation

- Nine offline health tests cover conversion, incomplete cohorts, privacy, time and existing snapshot behavior.
- Lab play syntax passed with an isolated configuration and fictional inventory. No play executed.

## Lessons Learned

Successful collection and healthy systems are independent facts. Command end requires the original time zone.

## Next Steps

**Abbey Health Phase 3B — Controller Result Handoff**

Start with synthetic Rocky Ansible events. Freeze expected membership before
collection and use the existing task results without rerunning checks.
Establish controller timestamp provenance and distinguish receipt from
command completion. Test unreachable and skipped hosts separately, preserve
operator diagnostics and validate protected evidence transfer before live use.

## Notes

Controller handoff is unimplemented and actual timestamp provenance remains
unverified. Household alias mapping and production publication are pending.
No live collection occurred and no scheduling or monitoring was activated.
Doctor-dependent closeout was excluded to avoid operational probes.
