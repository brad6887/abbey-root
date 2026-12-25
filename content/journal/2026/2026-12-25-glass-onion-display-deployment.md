---
title: "Glass Onion — Intelligent Display Management Deployment"
description: "Preparing a household display for automatic brightness control."
date: 2026-12-25
session_update: "docs/session-updates/2026-12-25-glass-onion-display-deployment.md"
draft: false
tags:
  - Abbey Root
---

# Glass Onion — Intelligent Display Management Deployment

## Summary

The controls for following daylight are installed. The schedule is still off.

## Accomplishments

After a supervised restart we verified the new access restrictions.
The first scheduled check could not reach the desktop. We stopped
the schedule and tested a narrower way to reach the display controls.

## Lessons Learned

A new rule on disk and the permissions a running desktop actually has
can differ. We need to check both before trusting the controls.

Ten checks reached the monitor but missed the weather feed. In an
isolated test we separated the decision to wake the screen from the
bulletin shown on it. Both could then use the same weather update.

## Next Steps

Keep the schedule off until a supervised test confirms that both the
dashboard and display receive timely warnings.
