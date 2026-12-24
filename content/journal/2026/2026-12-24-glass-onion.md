---
title: "Bringing Glass Onion Online"
description: "A repurposed desktop joins the lab before its first dashboard is built."
date: 2026-12-24
draft: false
tags:
  - Abbey Root
---

# Bringing Glass Onion Online

## Summary

Glass Onion has a permanent spot under the desk. The screen is still waiting
for its wall mount, which made this a good time to find out how well the
computer works without one.

## Accomplishments

Yesterday’s Ubuntu Desktop installation came back online after a reboot
without anyone signing in. Today I added the repurposed HP to the lab
inventory and checked that Ansible could identify it and run a privileged
command. A dry run matched the sleep settings already on the machine.

## Lessons Learned

The first clue was a timeout. Ansible was waiting for a password prompt
it could recognize. Selecting the traditional sudo implementation got past
that point and revealed a separate authentication problem. Keeping both
fixes local to Glass Onion left the rest of the lab alone.

Adding a computer to the health checks used to bring it into routine
configuration runs too. I separated those decisions so I can check on a new
machine while I work out which settings it needs and which machines it should trust.

The display can go dark while the computer stays awake. That distinction
will matter when the screen becomes a household dashboard.

## Next Steps

Confirm network registration and test maintenance with a supported controller.
The wall installation, kiosk and dashboard each get their own turn.
