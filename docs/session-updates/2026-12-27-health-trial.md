---
title: "Abbey Health Phase 3E — Limited Live Observation"
description: "Compare one authorized failed-unit measurement with independently verified evidence."
date: 2026-12-27
status: complete
reviewed: true
session: health-trial
journal: "content/journal/2026/2026-12-27-health-trial.md"
tags:
  - Abbey Root
---

# Abbey Health Phase 3E — Limited Live Observation

## Objective

Compare a single read-only failed-systemd-unit task on ubuntu-dev01 with the [independent consumer](../architecture/HEALTH_SNAPSHOT.md#independent-execution-verification-phase-3d). No fleet or application health assessment.

## Definition of Done

- Isolate one target and one task, preserve operator diagnostics and compare execution identity, measurement time and count through all stages without repeating collection.

## Summary

Brad accepted the December 27 observation. It established zero failed systemd units on the selected host at that instant only. Overall host and fleet health remain unassessed.

Abbey Root b296233 was synchronized across Ubuntu Dev, GitHub and Rocky. Rocky Ansible Core 2.16.16 ran the existing registered command once. It returned zero failed units at the measurement time. The observer did not publish a household snapshot.

## Accomplishments

- The lab play lacked task selection. Added only the health_failed_units tag. Validated a fictional two-host inventory with a one-host limit, then used a private temporary copy of the tagged play on Rocky. Compared the copy with the synchronized play and verified the four Python sources byte for byte.
- Matched the approved inventory entry to DNS and a trusted SSH key. Used a private one-entry inventory, strict key checking, no escalation or connection retries, an explicit interpreter, --limit ubuntu-dev01, --tags health_failed_units and --skip-tags always. The last option excluded fact gathering. Syntax, host and task listings passed before execution. The other plays selected zero tasks.
- Prepared a fresh independent expectation in the launching process. An earlier preflight intent was superseded before any collection because its process had exited. Exactly one member (h0001) was frozen. Only the actual trial claimed an intent.

## Impact

The tag preserves unfiltered lab behavior. Rocky used a temporary tagged playbook for this trial. Its permanent checkout and normal configuration remained unchanged during the observation. This trial required manual preparation of the isolated launcher and scope. There is no recurring launcher, service change or household delivery.

## Validation

- Execution cb7986d5-5456-471a-824f-7450ac5c8ede. Both systems reported synchronized NTP and America/Chicago. Repeated clock-only samples within one SSH connection placed the target approximately 2–4 ms ahead of Rocky. This bounds the observed offset only approximately, without guaranteeing future synchronization.
- Times on December 27, 2026, Central (UTC−06). Intent 22:38:46.630, collection start 22:38:46.894, target command end 22:38:47.284911, controller receipt 22:38:47.298 and generation 22:38:47.302. The converter truncated target time to 1798432727284 Unix milliseconds. No clock adjustment or substituted timestamp.
- The default verbose diagnostic result matched the approved command with exit zero, empty error stream and zero output lines. The recap recorded one success, zero changes, failures, skips or unreachable targets. No retries. Diagnostic content was processed in memory.
- Reapplying Phase 3A to the same diagnostic data yielded observed, count zero and the same timestamp. The callback marker and complete report matched the expected UUID. Phase 3D verified the same record and returned missing without an expectation. The protected files were 0600 under a private directory. No raw command output or private target identity entered the report.
- The 26-test offline regression suite covered historical pairs, startup failure, interruption, partial coverage, clock uncertainty, publication failure and recovery. No intentional operational failures.
- Closeout repeated all 26 tests offline without skips. Fictional inventory checks confirmed syntax, one selected host and task, and an unchanged default task list compared with b296233. No live observation was repeated.

## Lessons Learned

The real callback preserved the registered result without changing Ansible diagnostics. The receipt followed the normalized measurement by 14 ms. Larger offsets can invalidate that order. Retain strict rejection and distinguish a timing failure from an actual failed unit.

## Next Steps

**Abbey Health Phase 3F — Repeatable Scoped Observation Workflow**

Proposed interface only — `abbey health observe --host ubuntu-dev01 --check failed-units`.
Require one explicit inventory member and an allowlisted check. Reject omitted
targets, patterns and groups. The tag selects a task only. Require a single-entry
inventory, an explicit matching limit and the tested fact-gathering exclusion.
Stop before execution unless the effective host and task lists match exactly.

Reuse independent execution intent, protected capture and consumer verification.
Return a sanitized operator summary with explicit errors for missing or rejected
evidence. Prove isolation and failure handling with synthetic inputs. Complete
this final workflow milestone before evaluating broader live observations.

## Notes

The only managed observation was systemctl --failed --no-legend --plain. No Doctor-dependent closeout, general lab run, inventory edits, dashboard publication or schedule changes.
