---
title: "Glass Onion Deployment Automation"
description: "Practicing an offline installation and recovery before going live."
date: 2026-12-25
session_update: "docs/session-updates/2026-12-25-glass-onion-deployment.md"
draft: false
tags:
  - Abbey Root
---

# Glass Onion Deployment Automation

## Summary

Glass Onion can now be packaged as a small, verifiable release. We
rehearsed the handoff and recovery in isolation before installing it
on the household display.

## Accomplishments

- Reproduced the same release after an interruption.
- Tested switching versions and restoring the last working dashboard.
- Checked that the display remains usable when weather services disappear.

## Lessons Learned

- A working dashboard and a verified weather alert feed answer different
  questions. The display needs to say when it cannot check for warnings.
- Rehearsing a failed first installation matters just as much as testing
  an upgrade.

## Next Steps

- Review the release process before a supervised installation.
