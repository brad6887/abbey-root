---
title: "Glass Onion — Kiosk Foundation and Automatic Recovery"
description: "Rehearsing a household display that can recover and still be stopped deliberately."
date: 2026-12-25
session_update: "docs/session-updates/2026-12-25-glass-onion-kiosk.md"
draft: false
tags:
  - Abbey Root
---

# Glass Onion — Kiosk Foundation and Automatic Recovery

## Summary

A room display should come back after a browser crash. It should also
stay out of the way when someone deliberately exits to do maintenance.

## Accomplishments

- Prepared separate startup and recovery controls for the display.
- Rehearsed a failed browser process and an intentional stop in isolation.

## Lessons Learned

- Restarting a process is only part of recovery. The person standing at
  the screen also needs a reliable way back to the login screen.

## Next Steps

- Test the real keyboard shortcut and startup sequence in an attended
  installation. The production desktop remains unchanged for now.
