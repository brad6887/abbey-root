---
title: "Abbey Health Phase 3C — Controlled Controller Commissioning"
description: "Validate the observation callback on Rocky with isolated local fixtures."
date: 2026-12-27
status: complete
reviewed: true
session: health-controller
journal: "content/journal/2026/2026-12-27-health-controller.md"
tags:
  - Abbey Root
---

# Abbey Health Phase 3C — Controlled Controller Commissioning

## Objective

Verify the approved handoff on Rocky with fictional events and distinguish each attempt from a previous result.

## Definition of Done

- Exercise the installed Ansible runtime without managed-host contact, configuration changes or persistent test files.

## Summary

Brad accepted the offline producer implementation on December 27, 2026. Final review confirmed that completion describes coverage for one identified run. A consumer must still verify that the evidence belongs to the intended attempt.

Pushed 101e469 and fast-forwarded Rocky from bdc3e15. The unmodified Phase 3B suite passed on Rocky. Added [run identity and clock checks](../architecture/HEALTH_SNAPSHOT.md#isolated-controller-execution-identity-phase-3c) on Ubuntu Dev and tested a temporary copy on Rocky.

## Accomplishments

- Rocky used ansible-core 2.16.16, Python 3.12.14, Jinja 3.1.6 and PyYAML 6.0.1 with libyaml. The controller reported America/Chicago and synchronized NTP at inspection.
- Ansible selected the system configuration in the checkout root and the repository configuration inside ansible/. No inherited Ansible overrides were observed. The latter selected default stdout, no enabled aggregate callbacks and the standard user and system callback directories.
- Used explicit temporary ANSIBLE_CONFIG and process-local plugin paths. A temporary action returned synthetic command results for two local aliases, with fact gathering and privilege escalation disabled. No systemctl command, real inventory or Vault input was needed.

## Impact

The original callback lacked execution identity. An interruption could leave a previous complete file. A new start marker and matching final result now distinguish these runs. Operators must independently see the new marker and use a single writer. No controller settings or normal lab diagnostics changed.

## Validation

- Rocky passed all 16 baseline cases. All 18 Phase 3C tests passed on Ubuntu Dev and Rocky with fictional events. Closeout repeated all 18 without skips on Ubuntu Dev (Ansible Core 2.18.19) and reviewed the earlier Rocky results without rerunning them. Fictional syntax checks ran without operational tasks.
- Disabled export created no marker or evidence. Enabled export preserved the normal summary and recap and recorded counts of zero and one. A terminated fixture retained the previous bytes with a mismatched marker. The next run published a new matching pair.
- Synthetic callback events covered failed, unreachable, skipped, missing, duplicate, malformed and unexpected results. Fault injection verified replacement failure and recovery. Tests covered owner-only files, bounded input, private field exclusion, delayed generation and fictional v2 projection.

## Lessons Learned

A completed collection can report a problem. A controller receipt cannot certify a target clock. The synthetic action generated UTC timestamps on the controller, so real managed-host clock synchronization remains unproven.

## Next Steps

**Abbey Health Phase 3D — Evidence Consumption and Execution Verification**

Use isolated synthetic evidence to prove an independent consumer can establish
the expected execution identity. Start with a failed launch before marker
creation that leaves a matching historical pair. Reject that pair and test
interruption, overlapping writers and marker changes during reads. Preserve
partial coverage and uncertain clocks without promoting either to verified
evidence. Live checks require separate authorization, validated managed-host
clocks and agreed inventory coverage. Household identity mappings and secure
delivery remain unapproved.

## Notes

No packages installed. No scheduling, live collection, production delivery or dashboard changes. Full Doctor-dependent closeout excluded to avoid probes.
