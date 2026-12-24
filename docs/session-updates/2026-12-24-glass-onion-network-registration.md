---
title: "Glass Onion Network Registration"
description: "Verified manual network registration from two clients and documented a repeatable onboarding procedure."
date: 2026-12-24
status: pending
reviewed: false
session: glass-onion-network-registration
journal: "content/journal/2026/2026-12-24-glass-onion-network-registration.md"
tags:
  - Abbey Root
---

# Glass Onion Network Registration

## Objective

Validate the [Glass Onion registration](../reference/GLASS_ONION.md#management)
without changing the portal or its enrollment.

## Definition of Done

- Check authoritative and normal resolution from both Linux hosts.
- Verify hardware identity, controller access and health. Record any access differences.

## Summary

Brad confirmed the fixed allocation on the gateway, added the Technitium
records and reported successful direct Mac lookups. Linux validation confirmed
the mapping independently. The gateway allocation table was not rechecked.

## Accomplishments

- Documented [network identity onboarding](../runbooks/network-identity-onboarding.md).
- Separated completed registration from DNS client and Wi-Fi recovery work.

## Impact

Abbey DNS clients can find the portal. It still uses gateway DNS. The portal
remains outside baseline, node trust, Git sync, monthly and legacy updates.

## Validation

- Ubuntu Dev and Rocky received authoritative A and PTR answers with a
  3600-second TTL. Normal forward, reverse and short-name lookups agreed.
- Rocky SSH confirmed the inventory address and matching active and permanent
  Wi-Fi MACs. Ansible ping returned pong. The scoped lab check reported 10 OK,
  zero changes, failures or unreachable hosts and no failed systemd units.
- Ubuntu Dev lacked a saved host key. A temporary key verified through Rocky
  confirmed server identity, then direct batch authentication was denied.
  The temporary file was removed. No trust or login policy changed.

## Lessons Learned

A successful lookup identifies a destination. Login authorization and the
resolver used by the destination need independent checks.

## Next Steps

- Prepare local recovery equipment and prove automatic rollback before changing
  client DNS. Review inventory-based DNS checks and Technitium reconciliation.

## Notes

This follows [infrastructure onboarding](2026-12-24-glass-onion.md).
No live configuration was applied during validation.
