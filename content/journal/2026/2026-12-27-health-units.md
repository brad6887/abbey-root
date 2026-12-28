---
title: "Export failed-unit observations offline"
description: "Preserve the distinction between a successful check and missing evidence."
date: 2026-12-27
session_update: "docs/session-updates/2026-12-27-health-units.md"
draft: true
tags:
  - Abbey Root
---

# Export failed-unit observations offline

## Summary

Brad accepted the offline export after testing with synthetic results. We still need to verify the origin of live measurement times.

## Accomplishments

- Converted fictional task results into bounded evidence without changing operator diagnostics.

## Lessons Learned

- A blank summary can mean either zero failures or a check that never ran. Keeping original times also prevents delayed reports from making old observations appear current.

## Next Steps

- Review how the controller could supply complete input while keeping administrative details private.
