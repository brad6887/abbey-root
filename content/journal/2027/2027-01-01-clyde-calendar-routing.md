---
title: "Clyde calendar kiosk routing and rollback"
description: "Keeping the ordinary dashboard in place made a failed calendar switch easier to recover from."
date: 2027-01-01
session_update: "docs/session-updates/2027-01-01-clyde-calendar-routing.md"
draft: true
tags:
  - Abbey Root
---

# Clyde calendar kiosk routing and rollback

## Summary

We gave the calendar experiment its own page on the kiosk’s existing
address. That left the normal dashboard available while we tested the
switch in an isolated environment.

## Accomplishments

- Chromium and Firefox each asked about tomorrow twice. Each browser
  received two signed answers from one fictional calendar snapshot.
- We deliberately made the new page unreadable. The routing check failed
  and restored the original voice configuration.
- The kiosk build and broker now come from one reviewed application
  revision. We verified the package locally using disposable public keys.

## Lessons Learned

A successful web response can be misleading. Our dashboard serves its
home page at unfamiliar addresses. We now check which page answered
before declaring the calendar route ready.

## Next Steps

- Rebuild with verified public keys before an approved kiosk trial.
  The household calendar stayed outside this development session.
