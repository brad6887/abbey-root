---
title: "Glass Onion protected appliance commissioning"
description: "Exercise expiring appliance grants and conservative day-level accounting with fictional inputs."
date: 2026-12-26
status: pending
reviewed: false
session: appliance-commissioning
tags:
  - Abbey Root
---

# Glass Onion protected appliance commissioning

## Objective

Centralize future live HERE accounting and supervised address-to-route handoff on the appliance.

## Definition of Done

- Prove bounded consent, expiry, replay denial, ledger continuity, privacy, enrollment and recovery without any real provider or target action.

## Summary

Approved Phase 6B application b43f300 and Abbey Root f117802 were pushed independently and synchronized. The subsequent paired commissioning work is unstaged.

## Accomplishments

- Added receipt-backed import, protected operator staging, application transport identity checks, sanitized diagnostics and explicit separate route confirmations. Documented [the live-use boundaries](../runbooks/glass-onion-commute.md#appliance-accounting).

## Impact

The first import records 37 attempts and 26 provider units on the original investigation date. Existing nonempty ledgers require review. The default snapshot service remains independent.

## Validation

- Before commits, 86 application Python, 146 unit/component, 132 sequential browser and 87 infrastructure tests passed. The second workstream passed 87 application Python and 38 commissioning/deployment cases plus 66 portal, weather, hardware and kiosk cases. Isolated Rocky syntax, enrollment and repeat lifecycle, inert systemd and nginx passed. Replayed test tokens correctly failed. Separate fixtures now use unique tokens. Real service identity and provider metadata are unverified.

## Lessons Learned

An unused location grant cannot authorize routing. A shared lookup reduces spend only during the original lifetime. Count rejected attempts conservatively even when provider totals differ.

## Next Steps

- Review the paired changes, confirm plan rights, visible credits, scheduled demand and reset dates. Obtain separate approval for disabled physical provisioning, then private installation and validation.

## Notes

Only disposable ledgers and fictional transports were used. No live commission, production configuration, account access or publication.
