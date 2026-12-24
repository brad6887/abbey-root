---
title: "Glass Onion Infrastructure Onboarding"
description: "Registered the headless portal and verified inventory authentication and sleep policy without deployment."
date: 2026-12-24
status: pending
reviewed: false
session: glass-onion
journal: "content/journal/2026/2026-12-24-glass-onion.md"
tags:
  - Abbey Root
---

# Glass Onion Infrastructure Onboarding

## Objective

Bring Glass Onion under inventory management without interrupting Wi-Fi access.

## Definition of Done

- Resolve host credentials through inventory and reproduce the existing sleep policy in check mode.
- Verify explicit enrollment protects new devices without losing existing fleet coverage.

## Summary

The headless desktop joined the portals group. Application and kiosk work remain separate.

## Accomplishments

- Installed the verified encrypted override and selected traditional sudo for one host.
- Added an opt-in sleep playbook and excluded portals from legacy updates.
- Separated baseline, Git configuration and inter-host SSH trust from inventory visibility.
- Kept the six original Linux members and the supplemental Git workstation.
- Exercised both host variable layouts in the network identity regression.

## Impact

Health checks and inventory reports include the portal. The portal remains
outside baseline, monthly patch, Git sync and node trust groups. Existing
controller access is independent of node trust. No live configuration changed.

## Validation

- Rocky resolved inventory, pinged the host, gathered Ubuntu facts and returned root identity.
- The Wi-Fi identity matched. Both sleep tasks reported zero changes in check mode.
- Inventory assertions and playbook syntax checks passed. A second documentation run made no changes.
- Isolated fixtures verified default and limited targets, fail-closed SSH collection,
  preservation of unmanaged entries and rejection of unenrolled destinations.
- Checked wrapper routing and compared platform and patch targets with the original inventory.

## Lessons Learned

Prompt compatibility and password precedence were independent problems.
A working setup probe does not establish support for the full module suite.

## Next Steps

- Verify reservation and DNS, plan a recovery path and test a supported controller before patch enrollment.
- Test Wi-Fi recovery and desktop suitability before enrollment. Resolve legacy update
  targeting and define backup coverage for physical hosts.

## Notes

See [Glass Onion operations](../reference/GLASS_ONION.md). Generated reports also
caught up with earlier patch and contributor changes.
