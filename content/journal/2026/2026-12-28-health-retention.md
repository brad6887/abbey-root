---
title: "Abbey Health — A separate clock for each system"
description: "One failed check can now leave the other systems’ measurements intact."
date: 2026-12-28
session_update: "docs/session-updates/2026-12-28-health-retention.md"
draft: true
tags:
  - Abbey Root
---

# Abbey Health — A separate clock for each system

## Summary

The dashboard already had seven cards. The controller could keep just one verified result. Each system now has a separate place for its failed-unit count and the evidence that supports it.

## Accomplishments

- Tested a fictional report with three current readings, one expired reading and three gaps.
- Interrupted an update and checked that the other systems kept their original counts and times.

## Lessons Learned

A new report can contain an old measurement. The original clock determines when the count disappears. A fresh result for a neighboring system cannot extend that deadline.

## Next Steps

- Review a second system for a separately approved trial. The development tests used fictional measurements throughout.
