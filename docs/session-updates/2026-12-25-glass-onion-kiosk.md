---
title: "Glass Onion — Kiosk Foundation and Automatic Recovery"
description: "Prepared and tested a dedicated graphical session without changing the production desktop."
date: 2026-12-25
status: pending
reviewed: false
session: glass-onion-kiosk
journal: "content/journal/2026/2026-12-25-glass-onion-kiosk.md"
tags:
  - Abbey Root
---

# Glass Onion — Kiosk Foundation and Automatic Recovery

## Objective

Prepare unattended display startup, Firefox supervision and an authenticated
administrative recovery path without making live changes.

## Definition of Done

- Isolate account, display and browser policy behind explicit enrollment.
- Exercise the safe paths and failure cases with temporary fixtures.
- Hand off the [deployment and recovery checklist](../runbooks/glass-onion-kiosk.md).

## Summary

Reviewed the running GNOME Wayland session, GDM, installed Snap launcher,
monitor layout, user service targets and shortcut inventory through Rocky.
The production application and current administrator session remained active.

## Accomplishments

- Added an explicit play, account guards, a target-local GDM backup and
  restore procedure, user settings and supervised browser startup.
- Separated provisioning, enablement, persistent disablement and recovery.
- Documented the [session design](../architecture/GLASS_ONION_HOSTING.md#graphical-kiosk)
  and future display work without adding hardware access.

## Impact

Only Abbey Root working files changed. No account was created and no
installed policy was modified. The production desktop is still manual.

## Validation

- Twelve isolated tests passed on Ubuntu Dev including readback with
  installed GNOME schemas and a temporary keyfile backend. The optional
  schema case was skipped on Rocky. No live dconf writes were tested.
- A temporary systemd user unit supervised a stand-in child. It restarted
  after failure and remained stopped after an explicit stop. No production
  Firefox process was stopped or launched.
- Rocky validated syntax, the template, five check-mode routes with a stub
  helper, strict checking and limit rejection. Inventory, trust, patch
  order, portal and rollback fixtures passed. Derived infrastructure
  documentation was unchanged on a repeat generation.

## Lessons Learned

Snap can move the browser into a separate scope. Waiting on the child
process keeps supervision independent of that move. A process fixture
cannot establish real graphical behavior.

## Next Steps

- Review the scoped SSH exclusion and GDM transaction before authorizing
  an attended first installation. Verify login, orientation, shortcut,
  browser recovery, administrator access and reboot behavior in person.

## Notes

The previously reported brightness and sleep/wake checks are planning
inputs. This session did not repeat them or implement display scheduling.

## Physical deployment follow-up — Stage 1

The initial provision installed the dedicated SSH exclusion, locked account
and support files. It stopped before desktop configuration or GDM backup.
Traditional sudo 1.9.17p2 explicitly denied the account with exit status 0.
Fresh administrator connections and Ansible escalation succeeded. The
[access check](../architecture/GLASS_ONION_HOSTING.md#session-and-identity)
now recognizes that result. Resume with status and provision check mode
before provisioning the existing identity. Automatic login remains off.

## Stages 1–5 accepted — December 25, 2026

After the sudo correction, provisioning resumed with the same locked account.
Provision and enable both converged with zero changes on repeat. Fresh SSH
and privileged Ansible access worked. GDM's original file was backed up.
Brad physically accepted the following on the mounted display.

- Automatic graphical login as glass-kiosk started full-screen Firefox in
  portrait and rendered the production dashboard. Both production services
  survived reboot. Administrative SSH remained available.
- The display did not blank during 15 minutes unattended.
- Forced termination recovered after 15 seconds with a previous-session
  suggestion. A second forced termination recovered without prompts.
- Ctrl+Alt+Shift+K exited to GDM without immediate re-entry. Normal
  authenticated bcooke graphical login succeeded.
- The greeter initially used landscape. Brad installed the administrator's
  validated layout using the seat directory owner and group and mode 0600.
  After logout he verified portrait at GDM.

Read-only checks confirmed the matching greeter file, masked vendor nginx,
loopback listeners and Firefox counter value 2. The [refinements](../runbooks/glass-onion-kiosk.md#greeter-and-browser-maintenance)
passed isolated tests. Read-only provision check mode on the host reported
“Greeter layout matches” with zero changes. No live refinements were
applied. Fresh-profile suggestion suppression awaits
a separate test. Intelligent display management is the next planned session.
