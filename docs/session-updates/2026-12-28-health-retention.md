---
title: "Abbey Health — Multi-system verified evidence retention"
description: "Isolate verified failed-unit evidence and its execution state for each enrolled identity."
date: 2026-12-28
status: complete
reviewed: false
session: health-retention
journal: "content/journal/2026/2026-12-28-health-retention.md"
tags:
  - Abbey Root
---

# Abbey Health — Multi-system verified evidence retention

## Objective

Let the [seven-system report](2026-12-28-health-daily.md) use independent observations without allowing one attempt to replace another system’s evidence.

## Definition of Done

- Verify isolated publication, withdrawal, provenance and expiry with fictional inputs through the existing consumer and Glass Onion transformer.

## Summary

Fast-forwarded Abbey Root through ed590c7 and e45d89e and Glass Onion through 7792e87. Verified both GitHub tips. Brad accepted the multi-system retention implementation on December 28, 2026. The closeout separated the fictional single-enrollment test from the current enrollment list.

## Accomplishments

- Scoped the entire [execution and retention lifecycle](../architecture/HEALTH_SNAPSHOT.md#multi-system-verified-retention) to an opaque ID and failed-units. The original expectation stays in memory and only the existing verifier can promote the current result.
- Withdrew the selected claim before removing its count. Preserved the other records byte for byte. Retained old root-level files for diagnosis without importing them into the report.
- Updated assembly to read enrolled identities independently. The four-hour limit follows each original issuance and measurement time. Expired counts disappear.

## Impact

At retention acceptance, Ubuntu Dev was the sole enrollment. The report layout, controller checkout and managed systems are unchanged. No live collection, schedule, new production feed or deployment.

## Validation

- All 60 Abbey Health tests passed offline, including two fictional launcher targets, duplicate and conflicting identities, replay, lock contention, interruption during withdrawal and publication, recovery and independent expiry.
- The fictional partial report showed three current checks, one stale and three missing. Two passing checks left those systems Unknown. Two failed units on the AI Worker fixture made the incomplete report Degraded.
- All 46 Glass Onion health and integration tests passed. TypeScript, lint and an isolated production build passed with development fixtures excluded.
- Both repositories passed Abbey validation, review, backlog and whitespace checks. All 34 documentation tests passed. Checked session linkage, private output, unchanged enrollment and SHA-256 checksums for unrelated work.

## Lessons Learned

Keeping separate result files alone would still leave a shared execution intent. Each result needs its own claim and original clock evidence for a later reader to trust it.

## Next Steps

Review the next proposed enrollment, including ID, inventory binding, target zone, clock trust and SSH host key. Obtain separate approval before controller synchronization or any scoped live trial. Independent availability, service and backup evidence, compatible history and authenticated delivery remain outstanding.

## Notes

The accepted seven individual cards and the original four-system simulation are unchanged. The multi-system example uses temporary fictional enrollment only.
