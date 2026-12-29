---
title: "Abbey Health — Independent host availability"
description: "Verify controller communication separately from failed units with isolated fictional evidence."
date: 2026-12-28
status: complete
reviewed: false
session: health-availability
journal: "content/journal/2026/2026-12-28-health-availability.md"
tags:
  - Abbey Root
---

# Abbey Health — Independent host availability

## Objective

Extend the [seven-system acceptance](2026-12-28-health-seven.md) with a separately timed check for controller communication.

## Definition of Done

Exercise both checks through isolated evidence and the seven-card development report. Leave live acceptance for separate approval.

## Summary

Recorded Brad’s acceptance of the two previous sessions in local documentation commit 4ab0d77. Added one scoped ping play under the existing operator, callback and consumer. No live checks ran.

## Accomplishments

- Kept strict SSH selection and Rocky’s local account boundary. A verified remote reply proves authenticated module execution at controller receipt time. Local success proves only local execution.
- Bound availability to its own expectation and protected slot. Checked independent withdrawal, replay rejection, four-hour expiry and recovery.
- Extended the fictional development report with separate timestamps and outcomes. Both passing checks leave broader health unknown.

## Impact

An unreachable event establishes unsuccessful communication. The connection plugin gives no reliable authentication subtype, so the operator withholds any diagnosis of credentials, network cause or power state. Failed module attempts remain separate from successful observations.

## Validation

- Passed 71 Python health tests and both fictional Ansible syntax checks. Confirmed private handoff validation, cross-check isolation and the [availability contract](../architecture/HEALTH_SNAPSHOT.md#independent-availability).
- Passed 47 Glass Onion health and integration tests, TypeScript, lint and production build with fixture exclusion.
- An existing preview served an expired simulation. A separate loopback port and disposable fixture home isolated the rerun. All ten Chromium and Firefox tests passed across four sizes. Reviewed the portrait capture.

## Lessons Learned

The controller can timestamp a valid reply directly. A failed attempt has a receipt time without a successful measurement. Keeping both concepts separate prevents a diagnostic from becoming a positive result.

## Next Steps

Review the changes before a separately approved single-target trial. Confirm strict host trust, identity, timing, callback coverage and unchanged failed-unit evidence before wider acceptance.

## Notes

See the [operator procedure](../runbooks/health-observe.md). Enrollment, recurring collection and production delivery remain unchanged.
