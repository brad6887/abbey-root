---
title: "Glass Onion — Intelligent Display Management Deployment"
description: "Installed the display runtime and seat policy with scheduling disabled."
date: 2026-12-25
status: pending
reviewed: false
session: glass-onion-display-deployment
journal: "content/journal/2026/2026-12-25-glass-onion-display-deployment.md"
tags:
  - Abbey Root
---

# Glass Onion — Intelligent Display Management Deployment

## Objective

Stage 1 prepares the hardware access policy and controller without activating
the timer, changing display power or brightness, or switching sessions.

## Definition of Done

- Verify the approved revision and baseline, provision only Glass Onion,
  check repeat convergence and preserve administrative recovery.
- Separate installed files from effective denial and later physical tests.

## Summary

Rocky used Abbey Root c93d2293a6bfd5fe64e3a46924537a1d3686bb3f with strict
host keys and an explicit glass-onion limit. The sole enrolled target matched
inventory and the approved LG hardware. Independent SSH remained open.
See the [operations and recovery guide](../runbooks/glass-onion-display.md).

## Accomplishments

- Recognized ddcutil 2.2.5-1 without upgrades. Created locked abbey-ddc
  with nologin, no home created and only its private group.
- Installed root-owned runtime and policy, 72-abbey-display.rules and the
  service and timer definitions. Refreshed systemd definitions only.
- Verified the four modules, both units and rule against repository SHA-256.
  Policy validation passed. The directory is 0755 and files 0644. The
  kiosk cannot write the managed paths or their ancestors.

## Impact

Seat0 session 1 remained active under glass-kiosk on Wayland. The session
leader, browser supervisor, GDM and both production service PIDs were
unchanged. HTTP returned 200, both listeners remained on loopback and
systemd reported zero failed units. About 5.1 GiB memory and 209 GiB disk
were available. No scheduler gate exists. Timer disabled and inactive,
service static and inactive.

## Validation

Status changed zero tasks. First provision check predicted four changes
and skipped absent-parent runtime files. Actual provision changed seven
tasks with no failures.

Before provisioning all eight nodes were root:i2c 0660. Nodes 0–2 had no
desktop grant. Nodes 3–7 granted glass-kiosk read/write with effective rw
mask. The administrator had no unprivileged access on any node. The
corrected probe detected all five grants. The current connector was
card1-HDMI-A-1 and its DDC link resolved to i2c-6. These indices are
observations only. Vendor rule 60 assigns uaccess before seat processing
at 73. The new rule at 72 removes the graphics I2C tag on initialization.

Repeat provision returned 17 OK, zero changed and zero failed. Fresh Rocky
SSH, ping and root escalation passed. Installed udev syntax verified.
Session, adapter mapping, ACLs and both users' access matched baseline.
The probe again returned 1 for the same five grants, as expected. No
enable action was attempted.

### Stage 2 — Post-reboot permission acceptance

Brad initiated the supervised reboot. Boot time was 14:53:34 Central on
December 25. At two minutes uptime, 5,286 MiB was available with zero swap
used. GDM automatically logged glass-kiosk into the active Wayland seat0
session. Firefox and its supervisor were running. Both production services
were active on loopback and the dashboard returned HTTP 200. Fresh Rocky
SSH, Ansible ping and root escalation passed. Zero failed system units.

All eight adapters retained root:i2c 0660. No named ACLs remained. Effective
read and write checks under both desktop identities denied every adapter.
For nodes 3–7, TAGS retained uaccess but CURRENT_TAGS showed only seat,
consistent with rules 60, 72 and 73. The helper remained locked with nologin
and only its private group. LG identity validation passed on card1-HDMI-A-1
linked to i2c-6. Managed read and administrative VCP 10 query both gave 65/100.

Rocky status returned 8 OK, zero changes, solar target 65 and next boundary
16:28. Strict single-host enable check mode returned 12 OK, two predicted
changes (gate and timer), zero failures. Policy, active kiosk and ACL guard
passed. Final gate absent, timer disabled and inactive, service inactive.

### Stage 3 — Activation stopped before physical testing

Rocky used the approved revision with strict host checking and an explicit
glass-onion limit. Independent administrative SSH remained available.
Active Wayland kiosk, production services, dashboard HTTP 200, denial on
all eight adapters for both users and managed LG readback 65 passed.
The relay initially returned 429. After retry, the verified point feed had
zero alerts. The solar target was 65 with the next boundary at 16:28 Central.

Status changed zero tasks. Enable preview and actual enable passed the
guard and predicted/applied two changes. Repeat enable changed zero.
At 15:02:09 and 15:03:09 Central systemd reported success but controller
state showed Mutter unavailable, hardware null and provider unverified.
Runs lasted 267 and 268 ms, using 240 and 243 ms CPU and approximately
13.7 and 13.6 MiB peak memory. ProtectHome=yes hides /run/user including
the kiosk bus required by hardware.py. The administrative read outside
the sandbox succeeded. Neither unverified observation establishes an
all-clear. The precise relay result for those ticks was not logged.

Rocky disable removed the gate and disabled/stopped the timer (two changes).
Service inactive, no failed units, same Firefox process, supervisor and
production services active, HTTP 200, access restrictions intact and fresh
readback 65. No overrides, hardware writes, sleep, wake or transient timer.
No visual acceptance claimed.

### Stage 3 investigation — implementation only

Kept the production gate absent and timer disabled. Original transient
sandbox hid the kiosk bus and reproduced the busctl failure. With tmpfs
home isolation and only the discovered kiosk bus bound read-only, seat0
session 1 returned PowerSaveMode 0, LG discovery on bus 6 and restricted
brightness 65. Home was empty. No writes or persistent unit changes.
Ubuntu Dev also ran the rendered sandbox properties against a real user
socket and checked that no sibling runtime or home contents were visible.

Both physical probes validated the relay peer and received marked HTTP
429 responses with 17 and 16 seconds remaining. A later isolated probe
validated a collection about 64 seconds old with no qualifying warning.
This proves a repeatable failure path, not the exact HTTP results of the
original two ticks. No production relay or application changes. Added
bounded status reasons and hardware health independent of process success.

Isolated tests covered shared cache reuse, expired cache inside the gate,
ACL denial, controller hardware failures, recovery, role rendering and
idempotency, kiosk, portal and enrollment. Optional GNOME schema fixture
was unavailable on the development host. No corrected production files
were deployed. See the operations guide for supervised retry gates.

## Lessons Learned

Installation does not revoke active seat ACLs. The controller must keep
the timer disarmed until effective denial is independently established.

## Next Steps

Review the correction and separately authorize reprovisioning while disabled.
Verify relay freshness across scheduled ticks when activation is authorized. Require verified control
and warning status before supervised tests. Visual confirmation remains
with Brad. Leave automation disabled pending review.

## Notes

No reboot by automation, seat transition, device trigger, ACL edit,
brightness write or power change. Only the disable action was needed.
