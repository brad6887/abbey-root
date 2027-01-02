---
title: "Persistent Clyde calendar integration plan"
description: "Reconcile the completed temporary trial and propose persistent calendar text support."
date: 2027-01-01
status: pending
reviewed: false
session: clyde-calendar-persistent-plan
journal: "content/journal/2027/2027-01-01-clyde-calendar-persistent-plan.md"
tags:
  - Abbey Root
---

# Persistent Clyde calendar integration plan

## Objective

Reconcile the temporary rehearsal with committed code and identify the
smallest maintainable route to a permanent text control under Silent Running.

## Definition of Done

Separate historical results from remaining acceptance work. Identify
repository ownership, failure boundaries and a reversible release sequence.

## Summary

The [proposal](../planning/CLYDE_CALENDAR_INTEGRATION.md) recommends trying
the existing managed broker and worker with independent calendar handlers.
Keep per-request signatures, shared dashboard filtering and the existing
reader. Require fault isolation before release.

## Accomplishments

- Matched both GitHub main heads to the local revisions. Read the earlier
  and current project handoffs. The current handoff corroborates the
  [local live report](2027-01-01-clyde-calendar-live.md).
- Recorded the distinction between the temporary browser and installed
  Firefox in [project status](../planning/PROJECT_STATUS.md).
- Identified gaps in the voice-only grant, module allowlists, signing
  lifetime, routing controls and silent release tests.

## Impact

Documentation only. Preserved the live report, its draft journal and the
unrelated diagnostics note. No changes to Glass Onion, managed machines,
credentials, calendar data or external records. No audio or inference.

## Validation

Reviewed the proposed commands against local scripts and roles. Checked
relative documentation links, session and draft metadata, whitespace and
Abbey review. No commissioning or production checks were repeated.

## Lessons Learned

The existing grant file is replaced as a unit. Calendar withdrawal needs
to preserve its voice entry. Changing the release link also leaves an
already loaded browser tab running until it navigates or reloads.

## Next Steps

Seek approval for the Glass Onion application slice and a silent shared
handler test. Then design the Abbey management changes around its tested
contract. Leave activation and installed Firefox acceptance separate.

## Notes

The reviewed revisions were Abbey Root 136004f and Glass Onion 387aab6.
The live evidence and this planning record remain local. No new commit.
