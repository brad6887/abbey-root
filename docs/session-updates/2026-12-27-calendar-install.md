---
title: "Glass Onion calendar installation preparation"
description: "Prepare protected appliance calendar delivery and verify offline boundaries."
date: 2026-12-27
status: pending
reviewed: false
session: calendar-install
journal: "content/journal/2026/2026-12-27-calendar-install.md"
tags:
  - Abbey Root
---

# Glass Onion calendar installation preparation

## Objective

Prepare the accepted application reader for separately authorized installation.

## Definition of Done

- Validate isolated provisioning, release selection, protected delivery and recovery without contacting the appliance.

## Summary

Prepared [operator procedures](../runbooks/glass-onion-calendar.md) for the local application commit 2c7ff16. No production action or calendar access.

## Accomplishments

- Added explicit enrollment, disabled provisioning, digest-pinned release selection, isolated dependencies, protected generations, systemd supervision and passive same-origin snapshot access.

## Impact

Only the Ubuntu Dev infrastructure tree changed. The dashboard remains independent of reader availability.

## Validation

- Ansible syntax and local-only status, provisioning, deployment and rollback checks passed. Missing targeting failed closed. Check mode exposed an unquoted pip argument, corrected before rerun. Systemd verified three units and a temporary user unit passed fictional credential delivery with offline validation. Three operator and proxy checks and ten portal regressions passed. Native nginx was unavailable. No actual package installation, full system service start or live rollback was attempted.

## Lessons Learned

Dynamic task includes require action-specific check mode in addition to syntax validation.

## Repository closeout

On December 27 the accepted application commits 966cf91 and 2c7ff16
fast-forwarded GitHub main. The reviewed infrastructure change is authorized
for a separate ordinary push. Verify both upstream tips with Git and run
Abbey end after synchronization. No appliance delivery is part of closeout.

Rechecked both playbooks, the local-only status, provision, deploy and
rollback predictions, targeting rejection, units, privacy and regression
checks. Three synthetic refreshes of 1,000 occurrences in the reader test
process peaked at 37,736 KiB RSS on Ubuntu Dev. This supports retaining
160 MiB provisionally. Check actual cgroup usage with TLS and the kiosk
under load before physical acceptance. No native nginx binary was available.

## Next Steps

- Review the December 28 traffic observation first. Require separate approval for native nginx validation, protected delivery, deployment, repeat idempotency, rollback rehearsal and private physical acceptance.

## Notes

No credentials, event details or configuration identifiers recorded. Retain existing release and recovery materials.
