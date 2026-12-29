---
title: "Abbey Health Phase 3H — Verified observation handoff"
description: "Preserve one verified failed-unit count for later private report assembly."
date: 2026-12-28
status: complete
reviewed: false
session: health-verified
journal: "content/journal/2026/2026-12-28-health-verified.md"
tags:
  - Abbey Root
---

# Abbey Health Phase 3H — Verified observation handoff

## Objective

Carry a verified failed-unit measurement beyond the lifetime of its independent execution expectation.

## Definition of Done

- Preserve only complete, successful observations. Demonstrate expiry, failure and recovery through a fictional development report.

## Summary

Phase 3G measured zero failed systemd units on one development server on December 28 at 19:12:36.128 CST. That historical result stayed on Rocky. We neither imported it nor repeated the observation.

## Accomplishments

- Added the [private handoff and reader](../architecture/HEALTH_SNAPSHOT.md#verified-observation-handoff-phase-3h) to the supported observation workflow. The consumer publishes under its existing lock while the caller still holds the execution expectation.
- Exercised the Glass Onion v2 parser and summarizer directly with a fictional system and original check timestamps. The production application and simulation schema stayed unchanged.

## Impact

A later assembler can read a bounded, current count under the controller account. A new attempt withdraws the previous handoff. Failed publication prevents CLI success. No new schedules, live collection or delivery.

## Validation

- Ubuntu Dev with Core 2.18.19 and Node 24.18.0 passed 43 Abbey Health tests without skips. Cases included zero and three units, failed execution, missing or partial results, stale or conflicting identities, scope drift, unsafe storage, interrupted replacement and recovery.
- All 26 Glass Onion health tests passed. Lint and the production build with TypeScript passed. The isolated bundle excluded the development endpoint, fixture identifiers and private filename.
- Abbey validation, backlog consistency, session metadata, journal linkage, privacy and whitespace checks passed for the change.

## Lessons Learned

Three failed units produced a degraded check. A fresh zero restored that check while the overall report remained unknown. The preview ages checks from measurement time. A live report also needs the earlier execution deadline.

## Next Steps

Review the household roster and required coverage, then test a daily assembler offline against the proposed live contract, including expired and withdrawn results. Commission restricted authenticated delivery separately.

## Notes

The development checkout contains unrelated Clyde work. Rocky’s Phase 3G records were left in place. No Doctor scan, deployment or publication.
