---
title: "Abbey Health — Reading the installed report"
description: "The production build displayed a fictional report through its private reader."
date: 2026-12-28
draft: true
session_update: "docs/session-updates/2026-12-28-health-reader.md"
tags:
  - Abbey Root
---

# Abbey Health — Reading the installed report

## Summary

The dashboard could display a report in development, but the production build had no way to read it. We tested that final connection away from the household display.

## Accomplishments

Seven familiar cards appeared after a restricted delivery. We watched their current claims expire while the report stayed open. Removing the operator’s permission closed the route again.

## Lessons Learned

The appliance can use its distribution’s runtime when we prepare the shared validation code at build time. The reader and receiver can then apply the same rules.

## Next Steps

Commission one real report under supervision and verify the display and recovery procedures on the appliance.
