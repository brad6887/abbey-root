---
title: "Glass Onion — Intelligent Display Management"
description: "Prepared display scheduling and verified that the corrected guard detects kiosk hardware grants."
date: 2026-12-25
status: pending
reviewed: false
session: glass-onion-display
journal: "content/journal/2026/2026-12-25-glass-onion-display.md"
tags:
  - Abbey Root
---

# Glass Onion — Intelligent Display Management

## Objective

Prepare independent monitor control for review while preserving kiosk
operation and administrative recovery.

## Definition of Done

- Document the accepted kiosk separately from proposed hardware changes.
- Exercise policy and orchestration in isolation and identify live gates.

## Summary

The [design](../architecture/GLASS_ONION_DISPLAY.md) and
[operations guide](../runbooks/glass-onion-display.md) cover solar
scheduling, restricted DDC, session power, alert wake and recovery.
No display service, package, ACL or rule was installed or activated.

## Kiosk acceptance

Brad reported two successful supervised reboots, automatic login,
portrait orientation and full-screen Firefox startup. Production returned
HTTP 200, both services were active and there were zero failed systemd
units. Approximately 1.9 GiB RAM was used and 5.2 GiB available.
The 15-minute unattended idle test passed. Browser crash recovery succeeded
without the restore suggestion on the existing profile. This does not
establish fresh-profile behavior. Administrative escape, portrait GDM,
authenticated administrator login and SSH access were verified. These
are kiosk results before display automation.

## Accomplishments

- Added independent display enrollment, local schedule, bounded overrides,
  monitor discovery, Mutter control and a consumer of the shared NWS relay.
- Compared solar times against Astral 3.2 at five seasonal dates within
  five minutes. No new runtime astronomy dependency is needed.

## Impact

Read-only inspection confirmed five active-seat I2C read/write grants.
The original external permission probes incorrectly returned success for
every denial check. See [hardware access](../architecture/GLASS_ONION_DISPLAY.md#hardware-access).
Enablement remains blocked until the seat grants are removed and rechecked. The application and kiosk remain unchanged.

## Validation

- Implementation pass: 11 display and nine portal tests passed. Thirteen
  kiosk tests passed and the optional GNOME schema fixture was skipped.
  Enrollment, syntax, unit and rule validation passed.
- Rocky exercised real Ansible file rendering under temporary paths with
  account, package, hardware, service and permission operations substituted.
  Repeat file convergence does not prove live access checks or service behavior.
- Documentation pass: inspected effective ACLs and compared permission
  checks without opening devices. Only documentation and generated records
  were reconciled. No new regression source was added.

## Lessons Learned

An isolated command substitute cannot prove the target utility recognizes
named ACL entries. A separate verification using the actual identity is
essential before delegating hardware access.

## Permission correction and permanent coverage

The replacement probe checks the real kiosk identity and group set,
compares device nodes with sysfs and preserves denial versus error results
for independent read and write checks. Rocky ran only the probe through
strict inventory authentication. It returned 1 and identified all five
current grants without device I/O. Approval covers the seat rule design
only. No permission changes or service activation occurred.

- Five access tests include real named user and group ACLs on an isolated
  regular file with unchanged mode bits. A separate unprivileged process
  checked denied, read-only, write-only and combined access. Synthetic
  cases cover missing devices, duplicate identity, group mismatch,
  operational errors and churn. The controller sandbox exercised the
  actual output predicate with substituted responses before gate creation.
- Fourteen display tests now include the two previously blocked areas.
  DDC coverage verifies terse reads, fixed brightness arguments, limits,
  sleep and mismatch refusal, malformed responses, timeout and backoff.
  Mock relay checks cover the expected process socket, mismatched peer,
  response marker, age boundary, errors and malformed data. Rejection
  neither initiates a new warning nor clears an existing verified hold.
  These are fixtures, not physical hardware or live warning delivery.

## Next Steps

Review the [helper isolation decision](../architecture/GLASS_ONION_DISPLAY.md#helper-isolation-decision)
and follow the [attended sequence](../runbooks/glass-onion-display.md#first-deployment)
only after authorization. Verify effective denial and administrative
access after clean initialization and seat changes before enabling.

## Notes

The proposed helper receives temporary group access to more than the
selected bus. A dynamic device filter requires separate design and testing.
The successful denial path on real restricted hardware, power transitions,
live relay checks, resource use and recovery remain unverified.
