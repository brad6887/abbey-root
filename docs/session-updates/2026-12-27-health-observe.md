---
title: "Abbey Health Phase 3F — Scoped observation command"
description: "Integrate explicit selection, scoped acquisition and evidence verification into Abbey."
date: 2026-12-27
status: complete
reviewed: true
session: health-observe
journal: "content/journal/2026/2026-12-27-health-observe.md"
tags:
  - Abbey Root
---

# Abbey Health Phase 3F — Scoped observation command

## Objective

Turn the manual [Phase 3E trial](2026-12-27-health-trial.md) into one supported controller command.

## Definition of Done

- Prove selection, preflight, evidence verification and failure behavior using synthetic inputs without managed-host access.

## Summary

Brad accepted the synthetic implementation on December 27, 2026. Closeout repeated all 34 Ubuntu Dev health tests without skips, 12 CLI context tests and 34 documentation tests. Prior Rocky results were reviewed without repeating controller execution.

Synchronized approved Phase 3E commit adb93b6 to GitHub. Added the
[operator workflow](../runbooks/health-observe.md) to Abbey's dispatcher and
metadata. Rocky ran only disposable test copies. The permanent checkout and
controller configuration stayed unchanged.

## Accomplishments

- Combined a single enrolled host and allowlisted task with isolated Ansible configuration, local preflight and existing producer and consumer checks.
- Kept verified nonzero observations distinct from unsuccessful attempts. Suppressed raw diagnostic streams and rejected conflicting scopes.

## Impact

No new infrastructure checks, services, schedules or application changes. The scoped command does not change normal lab diagnostics.

## Validation

- All 34 health cases passed on Ubuntu Dev and Rocky. Rocky Core 2.16.16 exercised actual Abbey dispatch through fictional preflight. Workflow tests substituted local inventory and synthetic module responses at the execution boundary while retaining the real Ansible callback and verification chain.
- Covered target and task rejection, missing plugin, disabled export, zero and nonzero counts, inaccessible targets, missing and skipped observations, failed commands, lock contention, interrupted execution, historical evidence rejection, expiry, protected replacement and recovery.
- Existing CLI context and documentation tests passed. Syntax checks used fictional inventory. No credentials or production inventory were needed for the controller tests.

## Lessons Learned

The callback can preserve a valid previous artifact after a failure. Only an independently verified result for the current attempt may reach the summary.

## Next Steps

**Abbey Health Phase 3G — First Live CLI Acceptance**

After separate authorization and synchronization, follow the [runbook](../runbooks/health-observe.md) on Rocky. Require successful local preflight for ubuntu-dev01 and failed-units before one supervised invocation. Stop on failure without retry. Keep this trial separate from the December 28 Glass Onion traffic observation.

## Notes

No live command trial, new host contact or dashboard publication. Doctor-dependent closeout excluded.
