---
title: "Clyde calendar source selection"
description: "Testing the calendar source switch without opening the live dashboard."
date: 2027-01-01
session_update: "docs/session-updates/2027-01-01-clyde-calendar-sources.md"
draft: true
tags:
  - Abbey Root
---

# Clyde calendar source selection

## Summary

We tested how Clyde selects a calendar source without contacting a calendar.
Both versions of the kiosk application used fictional inputs in an offline
check.

## Accomplishments

- Built the synthetic and live versions and verified that each selected
  the intended reader.
- Tried mismatched sources and a wrong verification key. Each failed.
  Fresh requests then succeeded on the same services.

## Lessons Learned

Opening the dashboard can start a calendar read before anyone asks a
question. We tested the reader separately and kept the live page closed.

## Next Steps

Review the changes before deciding when to authorize a kiosk trial.
