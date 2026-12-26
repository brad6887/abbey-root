---
title: "Glass Onion commute deployment automation"
description: "Prepare a private, separately commissioned commute service without live acquisition."
date: 2026-12-26
status: pending
reviewed: false
session: glass-onion-commute
journal: "content/journal/2026/2026-12-26-glass-onion-commute.md"
tags:
  - Abbey Root
---

# Glass Onion commute deployment automation

## Objective

Package the approved application service independently of the frontend and
prove safe default behavior while provider use is reviewed.

## Definition of Done

- Verify the code and recovery workflow in isolation. Preserve production,
  protected state and existing enrollment. Stop before deployment.

## Summary

The [operator runbook](../runbooks/glass-onion-commute.md) separates
installation, private configuration, snapshot serving, commissioning and
routine acquisition. The existing application source stayed unchanged.

## Accomplishments

- Added one opt-in inventory group, immutable verified release selection,
  a locked service identity definition and a loopback-only nginx route.
- Added target-local private input validation and one-shot approval withdrawal.
- Exercised a fictional weekend probe for a future eligible Monday. Two
  reservations returned a single five-minute stop and six minutes of savings.

## Provider follow-up

Brad received guidance from HERE in response to the private household inquiry.
The response allows personal or commercial use within applicable individual
API allowances and mixing sources subject to the stated restrictions.
It requires dedicated identity, visible attribution and compliant temporary
storage. See the [published terms review](../architecture/GLASS_ONION_HOSTING.md#here-use-and-retention-review)
for scope exclusions, supplier notices and open questions. This guidance
does not amend the agreement or authorize a probe. No approval was filled in.

## Impact

The controller checkouts and production host received no deployment.
An idle API can run without credentials or even an accounting database.
The application release under test was 98a3e17. Its public aliases are
limited by the existing browser and service allowlists.

## Validation

- Final review repeated all 131 Python checks, Ansible lifecycle and targeting, isolated browser and sandbox checks. Provider guidance changed documentation only. No approval or authorization artifact was created for live use.
- Rocky isolated local Ansible runs passed syntax, enrollment, explicit
  limits, strict SSH rejection, first and existing check mode, repeat
  provisioning and deployment with zero repeat changes. User creation and
  persistent service changes were simulated. Ledger sentinel survived.
- Portal, display and kiosk controller fixtures passed, including rollback.
  Python suites passed 10 deployment, 55 application commute, 10 portal,
  21 shared weather, 16 display, 5 ACL and 14 kiosk tests. The optional kiosk
  schema check passed after extracting GNOME Shell schemas into scratch space.
- A transient inert service with an unprivileged fixture identity, temporary
  paths and port served two rows. No key, gate or acquisition was used.
  nginx rejected methods and queries, isolated outages and recovered.
  Chromium and Firefox ran sequentially against the retained production
  release with simulated weather. Unit, display sandbox and nginx runtime
  restart checks passed.

## Lessons Learned

A forecast date must never advance the accounting period. The existing
application operator checks today's window, so the separate commissioner
checks travel eligibility while reserving against the actual clock.

## Next Steps

- Verify plan scope, scheduled acquisition and exact text-only marks. Add
  visible operator and dashboard notices, approved private names, location
  provenance controls and provider-aware expiry in a separate implementation.
  Current polling works mechanically but remains ineligible for activation.
- Require separate authorization for physical provisioning, real-key
  commissioning, reboot evidence and routine acquisition.

## Notes

No physical host or provider access. No private household material was
installed. Isolated upgrades cannot establish physical reboot persistence.
