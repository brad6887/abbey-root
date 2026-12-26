---
title: "Glass Onion Phase 7 deployment with acquisition disabled"
description: "Installed and verified the dashboard and unconfigured commute API with acquisition disarmed."
date: 2026-12-26
status: pending
reviewed: false
session: glass-onion-phase-7
tags:
  - Abbey Root
---

# Glass Onion Phase 7 deployment with acquisition disabled

## Objective

Deploy the dashboard and appliance runtime without household data or provider access.

## Definition of Done

- Validate both releases, prove repeat convergence and retain the prior dashboard.
- Leave physical refresh and visual acceptance to Brad.

## Summary

Glass Onion db3ef8792481395d814a78b233d758646028b9bd and Abbey Root 8a7c0b1f86e3d2aeadaf1cfc6c7cf569076288f1 were independently pushed and verified. Rocky fast-forwarded before provisioning. Deployment completed around 16:13 Central.

## Accomplishments

- First-start isolation reproduced a missing-profile exception. Brad approved an explicit unconfigured response. Both configured and first-start sandbox tests passed.
- Dashboard SHA-256 `5fd474b13805d49806cbb726c0150279a8a4cd665ee3659031f5d2300b8c78e2`.
- Commute bundle SHA-256 `e43fd5b80fee37d21f17619ee9cd108d55c77194ede544386f589e8f8159a167` at the same application revision. Both packages reproduced byte for byte and verified on Rocky.
- Strict host checking and a single target were used throughout. The service account is locked with nologin and no supplementary groups. Protected private and state directories remained empty. No authority or provider calls.

## Impact

Dedicated nginx changed PID from 1173 to 58481. NWS 1051, kiosk supervisor 2275, Firefox 2352 and the managed preference hash were preserved. Commute PID 57724 used 14.2 MiB, peaked at 14.5 MiB and consumed 213 ms CPU by the final check. Available memory was 4.9 GiB with 209 GiB disk free.

## Validation

- 87 Python and 146 application tests passed. A Chromium weather selector timed out during editing. Both subsequent complete single-worker runs passed 134 tests across Chromium and Firefox, including unconfigured Settings and Traffic. TypeScript, ESLint, production build and Abbey checks passed.
- 105 infrastructure tests plus isolated nginx, systemd, enrollment and controller lifecycle checks passed.
- Initial Ansible changes were six for commute preparation, two for runtime selection, one for start, three for proxy provisioning and one for dashboard activation. Every repeat returned zero with stable running PIDs. Runtime selection was repeated before start.
- Dashboard and exact commute GET returned 200. The latter returned only unconfigured with no-store. POST and HEAD returned 405 and query parameters 400. The sole additional listener was loopback 18081.
- Wayland remained active. Display timer and path remained active with hardware 65 and verified weather. Both desktop accounts lacked raw access to all eight adapters. No failed units. Fresh SSH and escalation passed before recovery connection closure.

## Lessons Learned

An idle API test with profiles misses the first installation case. Keep both startup paths covered.

## Next Steps

- Brad subsequently confirmed physical visual acceptance of the Phase 7 production dashboard. Individual browser storage migration was not independently inspected.
- Separately authorize profile installation, historical reconciliation, credential delivery and bounded commissioning. Verify actual retention and attribution before any routine scheduling decision.

## Notes

Status validated the new release and retained 0.1.0-dev-094ab6603578bd4f2efb1fb4227065696d0be457 for [rollback](../runbooks/glass-onion.md#rollback-and-interruption). Dashboard rollback is independent of commute disablement.
