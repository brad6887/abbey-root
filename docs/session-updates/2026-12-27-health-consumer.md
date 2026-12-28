---
title: "Abbey Health Phase 3D — Evidence Consumption and Execution Verification"
description: "Verify expected health evidence independently of retained controller files."
date: 2026-12-27
status: complete
reviewed: true
session: health-consumer
journal: "content/journal/2026/2026-12-27-health-consumer.md"
tags:
  - Abbey Root
---

# Abbey Health Phase 3D — Evidence Consumption and Execution Verification

## Objective

Prevent a retained historical result from satisfying a later collection attempt.

## Definition of Done

- Prove identity, time, membership, interruption and recovery behavior with fictional evidence and no operational collection.

## Summary

Brad accepted Phase 3D after offline validation. Final review confirmed that execution intent precedes launch and that only fresh, complete, matching evidence can supply counts.

Pushed the approved Phase 3C commit 3c273f1 and confirmed GitHub matched Ubuntu Dev.
Implemented [independent execution verification](../architecture/HEALTH_SNAPSHOT.md#independent-execution-verification-phase-3d) locally.

## Accomplishments

- Moved execution intent to the caller before callback activation. Added single-use claims and guarded publication.
- Verified failure before marker creation, loss of the caller handle and supersession of a delayed publisher.
- Exercised the existing v2 normalizer with fictional aliases and original measurements.

## Impact

Opt-in export now requires caller preparation. Normal diagnostics and the dashboard are unchanged.

## Validation

- Ubuntu Dev and Rocky each passed 26 offline health tests. The temporary Rocky copy used Core 2.16.16, fictional local events and an isolated configuration. The lab play passed syntax validation with fictional inventory. Rocky checkout synchronization was unnecessary.
- A completed successfully. B left both A files untouched but returned missing and projected no counts. C recovered with a new identity. Replaying a claim or finishing an older run after the newer one failed.
- Tests covered lock contention, marker replacement, interruption, atomic replacement failure, timestamps, malformed files, private permissions, partial coverage and nonzero unit counts.

## Lessons Learned

The caller must forget the prior expectation before preparing another attempt. A startup failure can leave even a valid historical intent untouched.

## Next Steps

- Review the launch owner, independent expected membership and clock assumptions before a separately approved limited trial. Keep production publication and scheduling gated.

## Notes

No live checks, deployments, credentials or managed inventory were used. Doctor-dependent workflows were excluded.
