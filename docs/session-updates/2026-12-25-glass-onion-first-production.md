---
title: "Glass Onion — First Production Deployment"
description: "Activated the first verified portal release and tested production services."
date: 2026-12-25
status: pending
reviewed: false
session: glass-onion-first-production
journal: "content/journal/2026/2026-12-25-glass-onion-first-production.md"
tags:
  - Abbey Root
---

# Glass Onion — First Production Deployment

## Objective

Serve the approved application on the physical desktop using the
[committed workflow](../runbooks/glass-onion.md) without relying on development
tunnels. Preserve existing preview access and defer kiosk and audio work.

## Definition of Done

- Verify the reviewed release independently on the builder, controller
  and target. Serve the dashboard and alert relay only on loopback.
- Record physical production acceptance separately from automated checks.

## Summary

Abbey Root c8564b940e98896639836099210879ed0e38bf83 deployed
0.1.0-dev-094ab6603578bd4f2efb1fb4227065696d0be457 on December 25.
The release matched the [approved SHA-256](../runbooks/glass-onion.md#retrieve-on-rocky).
The [mounted display](../reference/GLASS_ONION.md#equipment-and-installation)
passed Brad's development preview readability review before deployment.
On December 25, 2026, Brad reviewed the production application on the
mounted 27-inch portrait display and approved physical acceptance.

## Accomplishments

- Verified inventory and Wi-Fi identity, normal SSH and sudo, active
  graphical seat, local keyboard and mouse, available ports and disk.
- Masked vendor nginx before installing nginx and nginx-common
  1.28.3-2ubuntu1.16. No upgrades or removals. Both dedicated units are
  enabled and active. No other enrollment changed.
- Activated the release atomically with root-owned directories and files
  at 0755 and 0644 respectively. Retained the verified ZIP on both builder
  and controller. There is no previous release to roll back to yet.

## Impact

Local serving is independent of the preview. No LAN web listener,
automatic login, audio setup, network policy change or reboot was needed.

## Validation

- One-worker build passed type checks, lint, 88 unit/component tests and
  84 browser tests. Lowest sampled available builder memory was 5534 MiB.
- Rocky verified the manifest and archive before transfer. Provisioning
  reported nine changes, first deployment one, repeat check and repeat
  deployment zero. Status returned health code zero and matching links.
- The dedicated nginx configuration passed validation. Before activation
  the root returned 503. After activation HTML, metadata, configuration
  and fingerprinted assets returned 200 with expected bytes and cache
  headers. Production simulation markers were absent.
- Invalid points and extra parameters returned 400, POST 405 and an
  unknown API route 404. The live configured point returned a valid
  empty collection. An early second check returned 429 and Firefox showed
  unverified status. After the gate reopened Firefox received 200 from
  both providers and displayed a confirmed empty alert list.
- Browsers ran on Ubuntu Dev through temporary controller forwards.
  Open-Meteo used the browser machine's internet path. Chromium rendered
  all five regions with both providers blocked in its test context only.
  The physical host returned 200 after those validation forwards closed.
- Zero failed units or service restarts. The two new sockets were IPv4
  loopback only. No listeners appeared on 80 or 443. nginx and the relay
  used about 2.1 and 12.4 MiB, with 0.066 and 0.409 cumulative CPU seconds
  at sampling. The release tree occupied 328 KiB.

## Lessons Learned

A second client can reach the shared retry gate. Check the last successful
timestamp before interpreting the alert count. The local page remains
available independently of both external providers.

## Next Steps

- Verify service persistence after the next authorized reboot.
- Keep [kiosk and display management](../planning/BACKLOG.md#infrastructure)
  in planning. Automatic startup, power recovery and audio remain unverified.

## Notes

No live rollback was attempted. No application source changes were made.
The display supplements official warnings and is never the sole alert channel.
