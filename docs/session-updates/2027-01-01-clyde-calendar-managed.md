---
title: "Clyde calendar integration ready for deployment"
description: "Complete the signed Tomorrow question, managed packaging, admission and voice-preserving rollback offline."
date: 2027-01-01
status: pending
reviewed: false
session: clyde-calendar-managed
journal: "content/journal/2027/2027-01-01-clyde-calendar-managed.md"
tags:
  - Abbey Root
---

# Clyde calendar integration ready for deployment

## Objective

Complete one offline delivery milestone spanning the ordinary dashboard,
managed Clyde processes, installation, activation and rollback.

## Definition of Done

Keep ordinary voice access intact when withdrawing the calendar. Prove
the deployment controls locally and leave the kiosk untouched.

## Summary

Glass Onion `4cc7e57` added the Tomorrow control. Reviewed and committed
the optional handlers at `81932a4`. Abbey Root pins the latter in the
[release inputs](../../ansible/vars/clyde-calendar.json). Use the
[deployment and recovery runbook](../runbooks/clyde-calendar-managed.md).

## Accomplishments

- Exported only verified modules and packaged a silent test build with a
  disposable public pin. The real release uses the worker's public pin.
- Added endpoint-local key creation, separate restricted SSH commands,
  optional systemd credentials and independent socket checks.
- Enabled managed nginx switching without rehearsal assets. Added voice-only
  restoration, calendar-only grant removal and previous release recovery.

## Impact

No production access, deployment, publication, calendar reads or writes,
audio or inference. No new permanent daemon or provider. The shared
services still have common process lifetimes and maintenance downtime.

## Validation

- The pinned application passed type checking, lint, 265 unit tests and
  eight silent Chromium and Firefox checks at four viewport sizes. The
  offline build used installed dependencies, verified the archive and
  discarded it. The existing 43 transport and handler checks cover local
  socket isolation, signed turns, replay, expiry and worker recovery.
- The disconnected access fixture exercised real Ansible tasks, repeated
  key preparation and installs, digest checks, independent grants, refusal
  of full revoke during combined operation and exact voice grant recovery.
- The disconnected nginx test used local responders and a reload substitute.
  Check mode, digest and socket guards, replaying configuration, withdrawal
  with the calendar socket missing and automatic restoration after injected
  reload failure passed. Eleven portal tests passed, including rollback.
- Checked playbook syntax and systemd unit syntax. Live service manager
  credential delivery, real host routing and installed Firefox remain for
  the authorized deployment.

## Lessons Learned

A rendered newline between SSH grants must survive Ansible templating.
The test now verifies two restricted lines and compares the withdrawn file
byte for byte. The build checks calendar behavior without the audio wrapper.

## Next Steps

After authorization push both repositories, prepare clean checkouts,
deploy the pinned release, and verify repeated answers, withdrawal and
restoration on the physical kiosk. Maintain Silent Running.

## Notes

Earlier [live evidence](2027-01-01-clyde-calendar-live.md) covers a temporary
Firefox session. The [original planning record](2027-01-01-clyde-calendar-persistent-plan.md)
is historical. No completed commissioning exercise was repeated.
