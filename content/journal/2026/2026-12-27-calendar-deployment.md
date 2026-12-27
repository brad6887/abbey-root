---
title: "Glass Onion Calendar production installation"
description: "How a startup check protected the dashboard during calendar installation."
date: 2026-12-27
session_update: "docs/session-updates/2026-12-27-calendar-deployment.md"
draft: true
tags:
  - Abbey Root
---

# Glass Onion Calendar production installation

## Summary

The household calendar is live on Glass Onion. A separate reader checks
Google every 15 minutes with read-only access. We kept it switched off
during installation, so the dashboard stayed available while we resolved
a startup problem.

## Accomplishments

- Verified the reader package and repeated provisioning without changes.
- Extended release checks to recognize the calendar assets loaded on demand.
- Activated the reader and verified fresh snapshots while traffic and weather monitoring continued.
- Brad enabled Calendar on the physical display and confirmed the live events and weather.

## Lessons Learned

- A helper called operator can collide with a Python module of the same name. Testing the exact launch command matters as much as testing the helper itself.

## Next Steps

- Review Monday’s traffic observation and check ongoing reader resource use.
