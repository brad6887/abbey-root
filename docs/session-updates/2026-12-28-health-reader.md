---
title: "Abbey Health — Production reader acceptance"
description: "Test the gated production reader with fictional authenticated deliveries."
date: 2026-12-28
status: complete
reviewed: false
session: health-reader
journal: "content/journal/2026/2026-12-28-health-reader.md"
tags:
  - Abbey Root
---

# Abbey Health — Production reader acceptance

## Objective

Resolve the production provider, route, release screening and runtime blockers in isolation.

## Definition of Done

Prove the production build can display a restricted installation, withdraw expired claims and return to disabled operation without changing the appliance.

## Summary

The [production reader](../architecture/HEALTH_SNAPSHOT.md#production-reader-and-activation) uses the existing daily parser and a private socket. One optional nginx include controls discovery and access. The prior rehearsal remains available.

## Accomplishments

- Verified the appliance release still begins with 42e71dd and identified Ubuntu's signed amd64 Node package. Its Node 22.22.1 build lacks native TypeScript support. Compiling the existing parser during release preparation resolved that dependency.
- Rehearsed the production build through nginx 1.28.3, a separate reader identity and the existing restricted OpenSSH receiver. Used disposable loopback ports and fictional data.
- Verified seven cards, original timestamps, incomplete overall coverage and expiry in open Chromium and Firefox sessions. Rejected replay, conflicts and bad credentials. Missing and invalid installations returned 503. Fresh delivery recovered after withdrawal. Disabling returned 404.

## Impact

No live observations, production changes, permanent keys, new listeners on the LAN or schedules. The previous commissioning records remain separate.

## Validation

- Passed 84 health and 11 portal Python tests, 204 application tests, type checking, lint and production build.
- Passed ten health browser regressions and 22 other browser checks covering warnings, weather, Calendar, Traffic, stocks, navigation and failure isolation.
- Verified role syntax and receiver idempotence. Verified unit definitions against a disposable runtime tree. The rehearsal supplied the socket descriptor directly. Actual systemd activation and package installation still require supervised commissioning.

## Lessons Learned

Asset screening exposed fictional labels pulled into production by a shared summary branch. Restricting that branch to development kept the exclusions intact. Each test publication now takes its assembly time when sent while preserving the original item deadlines.

## Next Steps

Review the release and validator bundle together. Commission one restricted delivery, verify the real socket and gate, and test withdrawal before considering any automated publication.

## Notes

No changes to the kiosk, Clyde, DNS or unrelated dashboard services were needed.
