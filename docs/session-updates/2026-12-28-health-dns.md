---
title: "Abbey Health — First verified DNS answer"
description: "Confirm an authoritative Edge response from Rocky and retain it independently."
date: 2026-12-28
status: complete
reviewed: false
session: health-dns
journal: "content/journal/2026/2026-12-28-health-dns.md"
tags:
  - Abbey Root
---

# Abbey Health — First verified DNS answer

## Objective

Verify that the designated Technitium endpoint answers a fixed internal A question correctly from an Abbey client.

## Definition of Done

Collect one approved response, verify and retain it independently, preserve all earlier evidence and exercise the seven-card report without publishing it.

## Summary

Brad accepted the DNS observation and evidence preservation results for delivery rehearsal.

Brad accepted the [first availability trial](2026-12-28-health-availability-live.md) and [remaining six](2026-12-28-health-availability-seven.md) in dc3c315. GitHub and Rocky advanced to Abbey Root 4441236. Glass Onion’s development contract advanced to c828afe. No appliance deployment occurred.

## Accomplishments

- Added one Edge-only controller query under the existing intent, callback, consumer and protected storage workflow. See the [technical contract](../architecture/HEALTH_SNAPSHOT.md#authoritative-edge-dns).
- Confirmed matching inventory and primary IPv4, synchronized controller clock, restricted socket capability, empty protected slot and successful preflight before the only live invocation.
- Received a timely, matching, nontruncated authoritative success with the correct single A answer. The CLI returned Healthy with complete coverage. No retry occurred.
- Execution 91342be7-b84a-426a-bc12-65f6ea0bfb3e was issued at 22:45:00.729 CST on December 28. Controller receipt supplied the measurement at 22:45:00.749. Generation followed at 22:45:00.752 and verification at 22:45:00.759. The evidence expires December 29 at 02:45:00.729 CST.

## Impact

Local schema 3 definition 3 assembly retained the DNS result and deadline separately from availability and failed units. Edge’s overall health remains unknown. No other application results were added.

## Validation

- Passed 80 Python health tests, two fictional Ansible syntax checks, 48 application health and integration tests, ten Chromium and Firefox tests, TypeScript, lint, production build and fixture exclusion.
- Verified synthetic DNS errors, timeout, malformed or mismatched responses, replay, withdrawal, expiry and recovery. Corrected the fixture assertion to compare the original receipt time instead of issuance.
- All 56 earlier files matched their SHA-256 checksums. Assembly preserved all 60 files. The protected reader confirmed the fresh identity and complete publication. No raw packets or inventory addresses entered the report.
- Abbey validation, backlog, documentation generation, privacy and whitespace checks passed. One historical metadata warning remains unrelated.

## Lessons Learned

A correct answer establishes one DNS function at one moment. The designated endpoint is inventory-bound. The DNS exchange cannot establish the server software’s identity or validate external recursion.

## Next Steps

Rehearse delivery with a synthetic sanitized report and a separate staging path. Use pinned Abbey SSH trust, a restricted receiver, bounded schema checks and atomic owner-private replacement. Test replay rejection, expiry, withdrawal and rollback before any production activation.

## Notes

No enrollment, DNS configuration, schedules or production dashboard processes changed.
