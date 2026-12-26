---
title: "Glass Onion Phase 8 private configuration preflight"
description: "Read-only preflight passed. Preferred route shaping blocked private installation before any changes."
date: 2026-12-26
status: pending
reviewed: false
session: glass-onion-phase-8
tags:
  - Abbey Root
---

# Glass Onion Phase 8 private configuration preflight

## Objective

Prepare private profiles and reconcile historical usage with acquisition disabled.

## Definition of Done

Validate preferred route support, install approved profiles and audit the one-time import before requesting credential delivery.

## Summary

Brad approved the Phase 7 dashboard visually. The deployment remains unconfigured. No installation or initialization was attempted.

## Accomplishments

Verified synchronized revisions db3ef87 and 8a7c0b1, the selected runtime, sole enrolled target, administrative access and empty configuration, approval and accounting paths.

## Impact

No service changes, provider activity or ledger writes. The historical 37 attempts and 26 provider-recorded transactions are still pending reconciliation.

## Validation

Strict Rocky status check returned zero changes. Dashboard and snapshot API returned HTTP 200. Kiosk, weather, display timer and path remained active with verified weather and zero failed units.

## Lessons Learned

The adapter requires a via beyond mandatory stops for each alternative-enabled profile, including at authorization for resolution. A corridor label does not shape routing. The location validator requires numbered addresses or independently supplied points. The supplied endpoints and stop alone cannot establish preferred paths.

## Next Steps

Obtain approved intermediate address anchors or review an address-first shaping enhancement. Confirm accounting timezone and historical day before initialization. Repeat the empty-state checks before any write.

## Notes

The operator install command creates a fresh generation on each execution. Compare verified digests before replacing unchanged inputs. Keep all private data outside Git.

## Offline compatibility follow-up

Preserved the original preflight findings above. The follow-up application
supports exact intersection nodes for reviewed surface streets. Canonical
install comparison replaces the earlier manual comparison procedure.
Validated fictional commissioning, preserved dwell and accounting, guarded
replacement, repeat install and recovery. UTC usage reporting aligns with
the supplied evidence. Actual junction suitability, timing, account deltas
and retention still need authorized checks. No production operations.

The isolated run passed 108 infrastructure tests, nginx and two sandbox
starts. Rocky passed four playbook syntax checks, enrollment, controller
lifecycle, repeated provisioning and deployment, and portal, display and
kiosk checks. No appliance-side commissioning authority was issued.
